"""Use the web page with your own bank statement, on your own computer.

    python mine.py        then open http://localhost:8000

This opens the same page with one more button. The public demo doesn't load this file, so it has no upload at all.

Only this computer can open the page. Nothing from your statement is saved here: it is forgotten when you stop the program.
But the file does go to Sarvam, because Document AI reads it, and Sarvam keeps files for up to 45 days. Your answers go to
Sarvam too, because Bulbul speaks them. Statements in rupees only.
"""
import hashlib
import io
import logging
import secrets
from datetime import date
from urllib.parse import urlparse

import pypdfium2
import uvicorn
from fastapi import File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, Response
from PIL import Image, ImageOps

import app as web
from read_statement import read_own

MAX_FILE, MAX_PAGES = 20_000_000, 40  # a year at most banks. Each page costs credits
PICTURES = {b"\x89PNG": "image/png", b"\xff\xd8\xff": "image/jpeg"}
LOCAL = {"localhost", "127.0.0.1"}
log = logging.getLogger("uvicorn.error")
opened = {}  # the file on the page: id -> (content, type, picture of the first page)
known = {}  # what Sarvam read, by the SHA-256 of the file, so the same file is not paid for twice


def small_picture(image: Image.Image) -> bytes:
    image = image.convert("RGB")
    image.thumbnail((900, 1300))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=80)
    return out.getvalue()


def open_file(content: bytes, password: str) -> tuple:
    """(content without its password, type, picture of the first page)"""
    unreadable = HTTPException(422, "This file couldn't be opened. Use a PDF, JPG or PNG.")
    for start, kind in PICTURES.items():
        if content.startswith(start):
            try:
                image = Image.open(io.BytesIO(content))
                if kind == "image/jpeg" and image.getexif():  # turn it the right way up, and drop the place and time it was taken
                    image, out = ImageOps.exif_transpose(image).convert("RGB"), io.BytesIO()
                    image.save(out, "JPEG", quality=92)
                    content = out.getvalue()
                return content, kind, small_picture(image)
            except Exception:
                raise unreadable from None
    try:
        pdf = pypdfium2.PdfDocument(content, password=password or None)
        first = small_picture(pdf[0].render(scale=1.5).to_pil())
    except pypdfium2.PdfiumError as e:
        if "password" in str(e).lower():  # 423 makes the page show the password box
            raise HTTPException(423, "That password didn't open the file. Please check it." if password else "This PDF is locked. Type its password.") from None
        raise unreadable from None
    if len(pdf) > MAX_PAGES:
        raise HTTPException(422, f"This PDF has {len(pdf)} pages. The limit is {MAX_PAGES}, because each page costs credits.")
    if pypdfium2.raw.FPDF_GetSecurityHandlerRevision(pdf) != -1:  # locked, or only protected from changes
        out = io.BytesIO()
        pdf.save(out, flags=pypdfium2.raw.FPDF_REMOVE_SECURITY)
        content = out.getvalue()
    return content, "application/pdf", first


def doubtful(rows: list) -> int:
    """How many rows don't follow from the row before. The opening balance isn't needed. Newest first is fine too."""
    def bad(rows):
        return sum(abs(a["balance"] - b["debit"] + b["credit"] - b["balance"]) > 0.01 for a, b in zip(rows, rows[1:]))
    return min(bad(rows), bad(rows[::-1]))


def has_date(row: dict) -> bool:
    try:
        return bool(date.fromisoformat(row["date"]))
    except ValueError:
        return False


@web.app.middleware("http")
async def only_this_computer(request: Request, call_next):
    """Another website open in the same browser must not be able to use this page."""
    origin = request.headers.get("origin")
    if request.url.hostname not in LOCAL or (origin and urlparse(origin).netloc != request.headers.get("host")):
        return JSONResponse({"detail": "This page only works on this computer."}, 403)
    return await call_next(request)


@web.app.post("/api/mine")
def add(file: UploadFile = File(), password: str = Form("", max_length=100)):
    """Step 1: open the file here. Nothing is sent to Sarvam yet."""
    content = file.file.read(MAX_FILE + 1)
    if len(content) > MAX_FILE:
        raise HTTPException(413, "This file is too big. The limit is 20 MB.")
    found = open_file(content, password)
    number = "mine-" + secrets.token_urlsafe(8)
    for store in (opened, web.OWN, web.messages):  # one statement at a time
        store.clear()
    opened[number] = found
    return {"id": number}


def the_file(number: str) -> tuple:
    if number not in opened:
        raise HTTPException(404, "This statement has been forgotten. Please choose the file again.")
    return opened[number]


@web.app.post("/api/mine/{number}/read")
def read(number: str):
    """Step 2: Sarvam reads it. This can be tried again without choosing the file again."""
    content, kind, _ = the_file(number)
    key = hashlib.sha256(content).hexdigest()
    if key not in known:
        try:
            known[key] = read_own(content, kind, web.client())
        except (Exception, SystemExit) as e:
            status = getattr(e, "status_code", None)
            log.error("reading your statement: %s %s", type(e).__name__, status or "")  # not the details, which could hold your data
            why = {401: "Sarvam didn't accept the key in .env.", 403: "Sarvam didn't accept the key in .env.", 402: "Your Sarvam credits have run out.",
                   429: "Sarvam is busy. Wait a minute, then try again."}.get(status, "Sarvam couldn't read this statement just now. Your file is still here, so you can try again.")
            raise HTTPException(502, why) from None
    found = known[key]
    if found["currency"] not in ("", "INR"):
        raise HTTPException(422, f"This statement is in {found['currency']}. Only statements in rupees work.")
    dated = [r for r in found["transactions"] if has_date(r)]
    if not dated:
        raise HTTPException(422, "No payments were found in this file. Is it a bank statement?")
    if number in opened:
        web.OWN[number] = dated
    return {"read": len(found["transactions"]), "doubtful": doubtful(found["transactions"]), "undated": len(found["transactions"]) - len(dated)}


@web.app.get("/mine/{number}/{what}")
def show(number: str, what: str):
    content, kind, picture = the_file(number)
    if what == "page.jpg":
        content, kind = picture, "image/jpeg"
    return Response(content, media_type=kind, headers={"Cache-Control": "no-store", "Content-Disposition": "inline"})


web.OWN_ALLOWED = True

if __name__ == "__main__":
    print("Open http://localhost:8000 in your browser. Press Ctrl+C here to stop and forget the statement.")
    uvicorn.run(web.app, host="127.0.0.1", port=8000, log_level="warning")
