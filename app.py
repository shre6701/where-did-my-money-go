"""The web page.

    uvicorn app:app --port 8000        then open http://localhost:8000

It only offers invented practice statements: clean PDFs, scans and phone photos. There is no upload, so nobody can send a real bank statement to a
public demo. A limit on questions protects the credits behind the key.
"""
import base64
import json
import logging
import secrets
import tempfile
import threading
import time
from collections import OrderedDict, deque
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

import lyrics
from answers import answer, spoken_name
from ask import SURE_ENOUGH, choose_topic
from cancel import write_message
from money import find_fees, find_subscriptions, is_charge, merchant
from phrases import PHRASES
from read_statement import read_statement
from translate import to_english
from voice import connect, dictate, listen, listen_words, speak

HERE = Path(__file__).parent
# 01 to 10 are the easy ones, m01 to m09 the messy ones. The test sets are not here.
STATEMENTS = {prefix + p.stem[-2:]: p for prefix, folder in (("", "practice"), ("m", "messy_practice")) for p in sorted((HERE / "data" / folder).glob("*.pdf"))}
PER_MINUTE, PER_DAY = 15, 200
MAX_AUDIO = 2_000_000  # bytes. 30 seconds of the page's recording is about 1 MB
log = logging.getLogger("uvicorn.error")

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
client = lru_cache(maxsize=1)(connect)
reading, counting, asked = threading.Lock(), threading.Lock(), deque()
clips = OrderedDict()  # answers waiting for their word times: id -> (wav, text, language)
said = OrderedDict()  # answers that can be shown in English: id -> [text, language, English once asked for]
messages = {}  # cancellation messages already written: (statement, company, language) -> text


def allow_question():
    now = time.time()
    with counting:
        while asked and now - asked[0] > 86400:
            asked.popleft()
        if len(asked) >= PER_DAY:
            raise HTTPException(429, "This demo has reached its limit for today. Please try again tomorrow.")
        if sum(now - t < 60 for t in asked) >= PER_MINUTE:
            raise HTTPException(429, "Many people are asking right now. Please try again in a minute.")
        asked.append(now)


def rows_of(number: str) -> list:
    if number not in STATEMENTS:
        raise HTTPException(404, "There is no such statement.")
    try:
        with reading:  # two people opening the same statement must not pay for it twice
            return read_statement(STATEMENTS[number], client())["transactions"]
    except (Exception, SystemExit):
        log.exception("reading statement %s", number)
        raise HTTPException(502, "Sarvam couldn't read this statement just now. Please try again.") from None


def mark(rows: list) -> list:
    """Each row with the topics it belongs to, so the page can highlight the rows behind an answer."""
    topics = {}
    for s in find_subscriptions(rows):
        found = ["subscriptions"] if s["still_active"] else ["stopped"]
        if s["still_active"] and s["price_rise"]:
            found.append("price_rises")
        topics.update({p["row"]: found for p in s["payments"]})
    return [{**r, "topics": ["charges"] if is_charge(r) else topics.get(i, []), "name": spoken_name(merchant(r["description"]))}
            for i, r in enumerate(rows)]


def summary(rows: list) -> dict:
    """What the page shows before anyone asks. Added up here, not in the browser, so there is one place to test."""
    subs = [{"name": spoken_name(s["merchant"]), "amounts": [p["amount"] for p in s["payments"]], "active": s["still_active"],
             "price_rise": s["price_rise"], "last": s["payments"][-1]["date"]} for s in find_subscriptions(rows)]
    subs.sort(key=lambda s: (not s["active"], -s["amounts"][-1]))
    fees = find_fees(rows)
    return {"subscriptions": subs, "monthly": round(sum(s["amounts"][-1] for s in subs if s["active"]), 2),
            "charges": {"count": len(fees), "total": round(sum(f["amount"] for f in fees), 2)}}


@app.get("/")
def page():
    return FileResponse(HERE / "web" / "index.html")


@app.get("/words.json")
def page_words():
    """The page's text in nine more languages, with the same month names the voice uses."""
    words = json.loads((HERE / "web" / "words.json").read_text(encoding="utf-8"))
    return {code: {**w, "months": PHRASES[code]["months"].split()} for code, w in words.items()}


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/statement/{number}.pdf")
def pdf(number: str):
    if number not in STATEMENTS:
        raise HTTPException(404, "There is no such statement.")
    return FileResponse(STATEMENTS[number], media_type="application/pdf", content_disposition_type="inline")


@app.get("/preview/{number}.jpg")
def preview(number: str):
    picture = HERE / "web" / "previews" / f"{number}.jpg"
    if number not in STATEMENTS or not picture.exists():
        raise HTTPException(404, "There is no such picture.")
    return FileResponse(picture, headers={"Cache-Control": "max-age=86400"})


@app.get("/api/statement/{number}")
def statement(number: str):
    rows = rows_of(number)
    return {"rows": mark(rows), "summary": summary(rows)}


@app.post("/api/ask")
def ask(statement: str = Form(), language: str = Form("en"), question: str = Form("", max_length=300), audio: UploadFile | None = File(None)):
    if language not in PHRASES:
        raise HTTPException(422, "That language isn't available.")
    if not question.strip() and audio is None:
        raise HTTPException(422, "Type or record a question first.")
    if statement not in STATEMENTS:
        raise HTTPException(404, "There is no such statement.")
    recording = audio.file.read(MAX_AUDIO + 1) if audio else b""
    if len(recording) > MAX_AUDIO:
        raise HTTPException(413, "That recording is too long. Keep it under 30 seconds.")
    allow_question()
    rows = rows_of(statement)
    try:
        with tempfile.TemporaryDirectory() as folder:
            if audio:
                clip = Path(folder) / "question.wav"
                clip.write_bytes(recording)
                question = listen(clip, client(), language)
                if not question.strip():
                    raise HTTPException(422, "I couldn't hear a question. Please try again.")
            topic, sure = choose_topic(question, client(), language)
            if audio and sure < SURE_ENOUGH:  # people start again halfway. Dictate keeps only what they meant
                try:
                    meant = dictate(clip, client(), language)
                    again = choose_topic(meant, client(), language) if meant.strip() else ("other", 0)
                    if again[1] >= SURE_ENOUGH:
                        question, (topic, sure) = meant, again
                except Exception:
                    log.exception("asking Dictate")
            if sure < SURE_ENOUGH:
                topic = "other"
            text = answer(topic, rows, language)
            sound, times, clip_id, text_id = None, [], None, secrets.token_urlsafe(12)
            said[text_id] = [text, language, None]
            while len(said) > 200:
                said.popitem(last=False)
            try:
                wav = speak(text, Path(folder) / "answer.wav", client(), language).read_bytes()
                sound, times, clip_id = base64.b64encode(wav).decode(), lyrics.guess(text, lyrics.clip_length(wav)), secrets.token_urlsafe(12)
                clips[clip_id] = (wav, text, language)
                while len(clips) > 30:
                    clips.popitem(last=False)
            except Exception:  # the written answer is still useful without the voice
                log.exception("speaking the answer")
    except HTTPException:
        raise
    except Exception:
        log.exception("answering")
        raise HTTPException(502, "Sarvam didn't answer just now. Please try again.") from None
    return {"question": question, "topic": topic, "sure": round(sure, 2), "answer": text, "audio": sound, "times": times, "clip": clip_id, "id": text_id}


@app.get("/api/times/{clip_id}")
def times(clip_id: str):
    """The real word times. Each clip can be asked for once, so this can't be used to spend credits."""
    clip = clips.pop(clip_id, None)
    if clip is None:
        raise HTTPException(404, "These word times are gone.")
    wav, text, language = clip
    try:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "answer.wav"
            path.write_bytes(wav)
            return {"times": lyrics.match(text, listen_words(path, client(), language), lyrics.clip_length(wav))}
    except Exception:  # the page keeps its guess
        log.exception("timing the words")
        return {"times": None}


@app.get("/api/english/{text_id}")
def english(text_id: str):
    """What an answer means in English. Only for answers this app gave, so it can't be used to translate anything else."""
    entry = said.get(text_id)
    if entry is None:
        raise HTTPException(404, "That answer is gone. Please ask again.")
    if entry[2] is None:
        try:
            entry[2] = to_english(entry[0], entry[1], client())
        except Exception:
            log.exception("translating")
            raise HTTPException(502, "Sarvam couldn't translate this just now. Please try again.") from None
    return {"english": entry[2][0], "numbers_match": entry[2][1]}


@app.post("/api/cancel")
def cancel(statement: str = Form(), company: str = Form(max_length=80), language: str = Form("en")):
    """A cancellation message to copy. Nothing is sent."""
    if language not in PHRASES:
        raise HTTPException(422, "That language isn't available.")
    subscription = next((s for s in find_subscriptions(rows_of(statement)) if s["still_active"] and spoken_name(s["merchant"]) == company), None)
    if subscription is None:
        raise HTTPException(404, "That isn't an active subscription on this statement.")
    key = (statement, company, language)
    if key not in messages:
        allow_question()
        try:
            messages[key] = write_message(subscription, language, client())
        except Exception:
            log.exception("writing a cancellation message")
            raise HTTPException(502, "Sarvam couldn't write this just now. Please try again.") from None
    return {"message": messages[key]}
