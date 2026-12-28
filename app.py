"""The web page.

    uvicorn app:app --port 8000        then open http://localhost:8000

It only offers invented practice statements: clean PDFs, scans and phone photos. There is no upload, so nobody can send a real bank statement to a
public demo. mine.py adds one, for use on your own computer only. A limit on questions protects the credits behind the key.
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
from ask import SURE_ENOUGH, TOPICS, choose_topic
from cancel import write_message
from claim import write_claim
from money import find_fees, find_subscriptions, is_charge, merchant
from owed import find_late_returns
from phrases import PHRASES
from read_statement import read_statement
from voice import FINAL_QUESTION, connect, dictate, listen, listen_words, speak

HERE = Path(__file__).parent
# 01 to 10 are the easy ones, m01 to m09 the messy ones, o01 to o03 have money that came back. The test sets are not here.
STATEMENTS = {prefix + p.stem[-2:]: p for prefix, folder in (("", "practice"), ("m", "messy_practice"), ("o", "owed_practice")) for p in sorted((HERE / "data" / folder).glob("*.pdf"))}
PER_MINUTE, PER_DAY = 15, 200
MAX_AUDIO = 2_000_000  # bytes. 30 seconds of the page's recording is about 1 MB
log = logging.getLogger("uvicorn.error")

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
client = lru_cache(maxsize=1)(connect)
reading, counting, asked = threading.Lock(), threading.Lock(), deque()
clips = OrderedDict()  # answers waiting for their word times: id -> (wav, text, language)
OWN, OWN_ALLOWED = {}, False  # only mine.py changes these
messages = {}  # letters already written: (statement, company or row, language) -> text
HELLO = {"en": "Your bank may owe you {m}.", "hi": "बैंक को आपको {m} देने पड़ सकते हैं।"}  # the other nine are in web/words.json
hellos, greeting = tempfile.TemporaryDirectory(), threading.Lock()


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
    if number in OWN:
        return OWN[number]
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
    late = {row for c in find_late_returns(rows) for row in (c["row"], c["back_row"])}
    topics.update({row: ["owed"] for row in late})
    return [{**r, "topics": ["charges"] if is_charge(r) else topics.get(i, []), "name": spoken_name(merchant(r["description"]))}
            for i, r in enumerate(rows)]


def summary(rows: list) -> dict:
    """What the page shows before anyone asks. Added up here, not in the browser, so there is one place to test."""
    subs = [{"name": spoken_name(s["merchant"]), "amounts": [p["amount"] for p in s["payments"]], "active": s["still_active"],
             "price_rise": s["price_rise"], "last": s["payments"][-1]["date"]} for s in find_subscriptions(rows)]
    subs.sort(key=lambda s: (not s["active"], -s["amounts"][-1]))
    fees = find_fees(rows)
    return {"owed": find_late_returns(rows), "subscriptions": subs, "monthly": round(sum(s["amounts"][-1] for s in subs if s["active"]), 2),
            "charges": {"count": len(fees), "total": round(sum(f["amount"] for f in fees), 2)}}


@app.get("/")
def page():
    return FileResponse(HERE / "web" / "index.html", headers={"Cache-Control": "no-cache"})  # browsers check for a newer page every time


@app.get("/words.json")
def page_words():
    """The page's text in nine more languages, with the same month names the voice uses."""
    words = json.loads((HERE / "web" / "words.json").read_text(encoding="utf-8"))
    return {code: {**w, "months": PHRASES[code]["months"].split()} for code, w in words.items()}


@app.get("/hello/{language}.wav")
def hello(language: str):
    """The first page's example, spoken. The words are fixed and each language is made once, so tapping can't spend credits."""
    if language not in PHRASES:
        raise HTTPException(404, "That language isn't available.")
    clip = Path(hellos.name) / f"{language}.wav"
    with greeting:
        if not clip.exists():
            allow_question()
            text = HELLO.get(language) or json.loads((HERE / "web" / "words.json").read_text(encoding="utf-8"))[language]["mayowe"]
            try:
                speak(text.replace("{m}", "₹1,300"), clip.with_suffix(".part"), client(), language).rename(clip)
            except (Exception, SystemExit):
                log.exception("saying hello in %s", language)
                raise HTTPException(502, "The voice isn't available right now.") from None
    return FileResponse(clip, media_type="audio/wav", headers={"Cache-Control": "max-age=3600"})  # a file, because iPhones ask for part of a clip first


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/setup.json")
def setup():
    return {"own": OWN_ALLOWED}  # not in /health, which some ad blockers block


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
def ask(statement: str = Form(), language: str = Form("en"), question: str = Form("", max_length=300), known: str = Form(""), row: int | None = Form(None), said_no: str = Form("", max_length=200), audio: UploadFile | None = File(None)):
    if language not in PHRASES:
        raise HTTPException(422, "That language isn't available.")
    if not question.strip() and audio is None:
        raise HTTPException(422, "Type or record a question first.")
    if statement not in STATEMENTS and statement not in OWN:
        raise HTTPException(404, "There is no such statement.")
    recording = audio.file.read(MAX_AUDIO + 1) if audio else b""
    if len(recording) > MAX_AUDIO:
        raise HTTPException(413, "That recording is too long. Keep it under 30 seconds.")
    declined = {int(n) for n in said_no.split(",") if n.strip().isdigit()}  # payments the person said did not fail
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
            topic, sure = (known, 1) if known in TOPICS and not audio else choose_topic(question, client(), language)  # a button knows its topic
            if audio and sure < SURE_ENOUGH:  # people start again halfway. Dictate is told to keep only the question they ended with
                try:
                    meant = dictate(clip, client(), language, FINAL_QUESTION)
                    again = choose_topic(meant, client(), language) if meant.strip() else ("other", 0)
                    if again[1] >= SURE_ENOUGH:
                        question, (topic, sure) = meant, again
                except Exception:
                    log.exception("asking Dictate")
            if sure < SURE_ENOUGH:
                topic = "other"
            text = answer(topic, rows, language, row, declined)
            sound, times, clip_id = None, [], None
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
    return {"question": question, "topic": topic, "sure": round(sure, 2), "answer": text, "audio": sound, "times": times, "clip": clip_id,
            "english": answer(topic, rows, "en", row, declined)}  # from the same numbers, not a translation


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


@app.post("/api/cancel")
def cancel(statement: str = Form(), company: str = Form(max_length=80), language: str = Form("en")):
    """A cancellation message to copy. Nothing is sent."""
    if language not in PHRASES:
        raise HTTPException(422, "That language isn't available.")
    subscription = next((s for s in find_subscriptions(rows_of(statement)) if s["still_active"] and spoken_name(s["merchant"]) == company), None)
    if subscription is None:
        raise HTTPException(404, "That isn't an active subscription on this statement.")
    return {"message": letter((statement, company, language), lambda: write_message(subscription, language, client()))}


@app.post("/api/claim")
def claim(statement: str = Form(), row: int = Form(), language: str = Form("en")):
    """A letter to the bank to copy. The page only offers it after the person says the payment failed. Nothing is sent."""
    if language not in PHRASES:
        raise HTTPException(422, "That language isn't available.")
    rows = rows_of(statement)
    case = next((c for c in find_late_returns(rows) if c["row"] == row), None)
    if case is None:
        raise HTTPException(404, "That payment didn't come back late on this statement.")
    return {"message": letter((statement, row, language), lambda: write_claim(case, rows, language, client()))}


def letter(key: tuple, write) -> str:
    if key not in messages:
        allow_question()
        try:
            messages[key] = write()
        except Exception:
            log.exception("writing a letter")
            raise HTTPException(502, "Sarvam couldn't write this just now. Please try again.") from None
    return messages[key]
