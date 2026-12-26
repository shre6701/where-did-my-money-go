import base64
import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import ask
import make_statements
import voice
from answers import MOST_SPOKEN, answer
from money import find_subscriptions
from phrases import PHRASES


def pay(date, text, debit):
    return {"date": date, "description": text, "debit": debit, "credit": 0.0, "balance": 0.0}


def monthly(name, *amounts):
    return [pay(d, f"UPI/AUTOPAY/{name}/{100000000 + i}", a) for i, (d, a) in enumerate(zip(["2026-09-05", "2026-10-06", "2026-11-05"], amounts))]


END = [pay("2026-11-28", "UPI/CHAI POINT 24/555555555", 40.0)]
ROWS = monthly("GAANABOX", 119.0, 119.0, 119.0) + monthly("STREAMKARO", 499.0, 499.0, 519.0) + monthly("PADHOAPP", 349.0, 349.0) + END + [
    pay("2026-11-14", "NACH RTN CHG 588232158 INCL GST", 295.0), pay("2026-11-13", "SMS ALERT CHG 796002456", 17.7)]


def test_answers_in_english():
    assert answer("subscriptions", ROWS) == "You pay for 2 subscriptions, ₹638 a month: Streamkaro ₹519 and Gaanabox ₹119."
    assert answer("price_rises", ROWS) == "Streamkaro went up from ₹499 to ₹519."
    assert answer("stopped", ROWS) == "Padhoapp last charged you on 6 October, so it looks cancelled."
    assert answer("charges", ROWS) == "The bank took ₹312.70 in charges: ₹295 for a failed autopay on 14 November and ₹17.70 for SMS alerts on 13 November."


def test_answers_in_hindi():
    assert answer("subscriptions", ROWS, "hi") == "आप 2 subscription के लिए हर महीने ₹638 देते हैं: Streamkaro ₹519 और Gaanabox ₹119।"
    assert answer("price_rises", ROWS, "hi") == "Streamkaro ₹499 से बढ़कर ₹519 हो गया।"
    assert "6 अक्टूबर" in answer("stopped", ROWS, "hi") and "₹312.70" in answer("charges", ROWS, "hi")


@pytest.mark.parametrize("language", PHRASES)
def test_every_answer_is_short_enough_to_speak(language):
    many = [t for i in range(12) for t in monthly(f"A RATHER LONG COMPANY NAME {i}", 1111.0, 1111.0, 2222.0)] + END
    for rows in [many, [], *(make_statements.build(s)["transactions"] for s in range(1, 11))]:
        for topic in ask.TOPICS:
            assert 0 < len(answer(topic, rows, language)) <= voice.MAX_CHARS
    assert len(find_subscriptions(many)) == 12 > MOST_SPOKEN and "8" in answer("subscriptions", many, language).split("₹2,222")[-1]


def run(monkeypatch, tmp_path, capsys, choice, probability, *arguments):
    """Runs ask.py with the real Sarvam library and a stand-in server."""
    from sarvamai import SarvamAI
    seen = []

    def server(request):
        body = request.read()
        seen.append((request.url.path, body))
        if request.url.path == "/v2/systemone":
            others = {t: (1 - probability) / (len(ask.TOPICS) - 1) for t in ask.TOPICS if t != choice}
            return httpx.Response(200, json={"model": "sarvam-prism", "usage": {"input_tokens": 9, "output_tokens": 0}, "answers": {
                "topic": {"type": "choice", "choice": choice, "confidence": probability, "probabilities": {choice: probability, **others}}}})
        if request.url.path == "/speech-to-text":
            return httpx.Response(200, json={"request_id": "r", "transcript": "What did the bank take?", "language_code": "en-IN"})
        return httpx.Response(200, json={"request_id": "r", "audios": [base64.b64encode(b"clip").decode()]})
    client = SarvamAI(api_subscription_key="test", httpx_client=httpx.Client(transport=httpx.MockTransport(server)))
    monkeypatch.setattr(ask, "connect", lambda: client)
    monkeypatch.setattr(ask, "read_statement", lambda path, c: {"transactions": ROWS})
    monkeypatch.setattr(ask, "AUDIO", tmp_path)
    monkeypatch.setattr(sys, "argv", ["ask.py", "a.pdf", *arguments])
    ask.main()
    return seen, capsys.readouterr().out


def test_a_typed_question_gets_a_spoken_answer(monkeypatch, tmp_path, capsys):
    seen, out = run(monkeypatch, tmp_path, capsys, "price_rises", 0.93, "What got more expensive?")
    assert [path for path, _ in seen] == ["/v2/systemone", "/text-to-speech"]
    assert json.loads(seen[1][1])["text"] == "Streamkaro went up from ₹499 to ₹519." and (tmp_path / "answer.wav").exists()
    assert json.loads(seen[0][1])["state"] == "What got more expensive?" and b"STREAMKARO" not in seen[0][1]


def test_a_spoken_question_is_written_down_first(monkeypatch, tmp_path, capsys):
    (tmp_path / "q.wav").write_bytes(b"clip")
    seen, out = run(monkeypatch, tmp_path, capsys, "charges", 0.9, "--audio", str(tmp_path / "q.wav"))
    assert [path for path, _ in seen] == ["/speech-to-text", "/v2/systemone", "/text-to-speech"] and "₹312.70" in out


def test_an_unsure_topic_asks_again_instead_of_guessing(monkeypatch, tmp_path, capsys):
    _, out = run(monkeypatch, tmp_path, capsys, "charges", 0.4, "hmm")
    assert "Which one?" in out and "₹312.70" not in out


@pytest.mark.parametrize("language", PHRASES)
def test_every_language_says_the_same_amounts_and_days(language):
    import re
    from languages import LANGUAGES
    numbers = lambda text: sorted(re.findall(r"\d[\d,]*(?:\.\d+)?", text))
    assert set(PHRASES) == set(LANGUAGES) and PHRASES[language].keys() == PHRASES["en"].keys()
    assert len(PHRASES[language]["months"].split()) == 12 and len(PHRASES[language]["kinds"]) == 5
    for topic in ask.TOPICS:
        assert numbers(answer(topic, ROWS, language)) == numbers(answer(topic, ROWS, "en")), answer(topic, ROWS, language)
    # the right alphabet, and nothing left unfilled
    if language != "en":
        script = {"hi": "ऀ-ॿ", "mr": "ऀ-ॿ", "bn": "ঀ-৿", "pa": "਀-੿", "gu": "઀-૿", "od": "଀-୿", "ta": "஀-௿", "te": "ఀ-౿", "kn": "ಀ-೿", "ml": "ഀ-ൿ"}[language]
        for value in PHRASES[language].values():
            text = value if isinstance(value, str) else " ".join(value)
            assert re.fullmatch(rf"[ -~\u0964{script}\u200c\u200d]*", text), text
