import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parents[1]))
import app as web


@pytest.fixture
def site(monkeypatch):
    key = json.loads((web.HERE / "data" / "practice" / "statement_01.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(web, "client", lambda: None)
    monkeypatch.setattr(web, "read_statement", lambda path, c: key)
    monkeypatch.setattr(web, "choose_topic", lambda q, c, language: ("price_rises", 0.95))
    monkeypatch.setattr(web, "listen", lambda path, c, language: "What went up?")

    def fake_speak(text, path, c, language):
        path.write_bytes(b"clip")
        return path
    monkeypatch.setattr(web, "speak", fake_speak)
    monkeypatch.setattr(web, "listen_words", lambda path, c, language: [])
    web.asked.clear()
    web.clips.clear()
    web.messages.clear()
    return TestClient(web.app)


def test_the_page_and_the_pdf_open(site):
    assert "Bakaya" in site.get("/").text
    assert site.get("/").headers["cache-control"] == "no-cache"
    assert site.get("/statement/01.pdf").content[:4] == b"%PDF"
    assert site.get("/statement/99.pdf").status_code == 404 and site.get("/api/statement/..%2f..%2f.env").status_code == 404


def test_rows_are_marked_with_their_topics(site):
    rows = site.get("/api/statement/01").json()["rows"]
    assert len(rows) == 44
    count = lambda topic: sum(topic in r["topics"] for r in rows)
    assert (count("subscriptions"), count("price_rises"), count("charges"), count("stopped")) == (9, 6, 2, 0)


def test_a_typed_and_a_spoken_question(site):
    typed = site.post("/api/ask", data={"statement": "01", "question": "What went up?"}).json()
    spoken = site.post("/api/ask", data={"statement": "01"}, files={"audio": ("q.wav", b"clip", "audio/wav")}).json()
    typed.pop("clip"), spoken.pop("clip")  # a new one every time
    assert typed == spoken and "₹499 to ₹519" in typed["answer"] and typed["audio"]


def test_an_unsure_topic_asks_again(site, monkeypatch):
    monkeypatch.setattr(web, "choose_topic", lambda q, c, language: ("charges", 0.3))
    assert site.post("/api/ask", data={"statement": "01", "question": "hm"}).json()["topic"] == "other"


def test_bad_requests_are_refused(site):
    ask = lambda **d: site.post("/api/ask", data={"statement": "01", "question": "a", **d}).status_code
    assert (ask(question=" "), ask(language="xx"), ask(statement="99"), ask(question="a" * 301)) == (422, 422, 404, 422)
    assert site.post("/api/ask", data={"statement": "01"}, files={"audio": ("q.wav", b"0" * (web.MAX_AUDIO + 1))}).status_code == 413
    assert len(web.asked) == 0


def test_the_answer_is_shown_even_if_the_voice_fails(site, monkeypatch):
    monkeypatch.setattr(web, "speak", lambda *a: 1 / 0)
    got = site.post("/api/ask", data={"statement": "01", "question": "a"})
    assert got.status_code == 200 and got.json()["audio"] is None and got.json()["answer"]


def test_errors_do_not_show_details(site, monkeypatch):
    def broken(q, c, language):
        raise RuntimeError("secret-key-123")
    monkeypatch.setattr(web, "choose_topic", broken)
    got = site.post("/api/ask", data={"statement": "01", "question": "a"})
    assert got.status_code == 502 and "secret" not in got.text


def test_the_limit_on_questions(site):
    codes = [site.post("/api/ask", data={"statement": "01", "question": "a"}).status_code for _ in range(web.PER_MINUTE + 1)]
    assert codes == [200] * web.PER_MINUTE + [429]


def test_the_summary_on_the_page(site):
    got = site.get("/api/statement/01").json()["summary"]
    assert [(s["name"], s["amounts"], s["price_rise"], s["active"]) for s in got["subscriptions"]] == [
        ("Fitghar Gym", [1499.0, 1499.0, 1499.0], False, True), ("Streamkaro Media", [499.0, 499.0, 519.0], True, True),
        ("Khabar Plus News", [199.0, 199.0, 249.0], True, True)]
    assert got["monthly"] == 2267.0 and got["charges"] == {"count": 2, "total": 312.7}


def test_word_times_can_be_asked_for_once(site, monkeypatch):
    got = site.post("/api/ask", data={"statement": "01", "question": "a"}).json()
    words = got["answer"].split()
    assert len(got["times"]) == len(words)
    monkeypatch.setattr(web, "listen_words", lambda path, c, language: [(w, i / 1e6, (i + 1) / 1e6) for i, w in enumerate(words)])
    first, second = site.get(f"/api/times/{got['clip']}"), site.get(f"/api/times/{got['clip']}")
    assert len(first.json()["times"]) == len(words) and second.status_code == 404


def test_the_page_keeps_its_guess_if_timing_fails(site, monkeypatch):
    clip = site.post("/api/ask", data={"statement": "01", "question": "a"}).json()["clip"]
    monkeypatch.setattr(web, "listen_words", lambda *a: 1 / 0)
    assert site.get(f"/api/times/{clip}").json() == {"times": None}


def test_every_statement_on_the_page_has_a_pdf_and_a_picture_and_none_is_from_a_test_set(site):
    import re
    ids = re.findall(r'"([mo]?\d\d)"', re.search(r"const KINDS = .*", site.get("/").text).group())
    assert len(ids) == 16
    for i in ids:
        assert site.get(f"/statement/{i}.pdf").status_code == 200 and site.get(f"/preview/{i}.jpg").status_code == 200
    assert all("test" not in str(p) for p in web.STATEMENTS.values()) and site.get("/preview/99.jpg").status_code == 404


def test_the_page_words_are_complete(site):
    from phrases import PHRASES
    more = site.get("/words.json").json()
    assert {"en", "hi", *more} == set(PHRASES)
    for w in more.values():
        assert len(w["months"]) == 12 and len(w["tries"]) == 5 and "{m}" in w["late"] and "{d}" in w["late"] and "{m}" in w["mayowe"] and "{n}" in w["allowed"] and "{n}" in w["latedays"] and "{m}" in w["open"] and "{n}" in w["open"] and "{a}" in w["went"] and "{b}" in w["went"] and "{d}" in w["off"]
        assert w.keys() == more["bn"].keys()


def test_every_language_can_be_asked_for(site):
    from phrases import PHRASES
    for language in PHRASES:
        assert site.post("/api/ask", data={"statement": "01", "question": "a", "language": language}).status_code == 200
        web.asked.clear()


def test_dictate_is_tried_when_a_recording_is_unclear(site, monkeypatch):
    monkeypatch.setattr(web, "choose_topic", lambda q, c, language: ("charges", 0.9) if q == "What did the bank charge?" else ("price_rises", 0.4))
    monkeypatch.setattr(web, "dictate", lambda path, c, language, rules: "What did the bank charge?")
    record = lambda: site.post("/api/ask", data={"statement": "01"}, files={"audio": ("q.wav", b"clip", "audio/wav")}).json()
    got = record()
    assert (got["topic"], got["question"]) == ("charges", "What did the bank charge?")
    monkeypatch.setattr(web, "dictate", lambda *a: 1 / 0)
    assert record()["topic"] == "other"


def test_every_answer_comes_with_its_english(site):
    ask = lambda language: site.post("/api/ask", data={"statement": "01", "question": "a", "language": language}).json()
    assert ask("ta")["english"] == ask("en")["answer"] == ask("en")["english"] != ask("ta")["answer"]


def test_a_cancellation_message(site, monkeypatch):
    calls = []
    monkeypatch.setattr(web, "write_message", lambda s, language, c: calls.append(s["merchant"]) or "Please cancel.")
    ask = lambda company, language="en": site.post("/api/cancel", data={"statement": "01", "company": company, "language": language})
    assert ask("Streamkaro Media").json() == ask("Streamkaro Media").json() == {"message": "Please cancel."} and len(calls) == 1
    assert ask("My Bank").status_code == 404 and ask("Streamkaro Media", "xx").status_code == 422
    monkeypatch.setattr(web, "write_message", lambda *a: 1 / 0)
    assert ask("Khabar Plus News").status_code == 502


def test_a_claim_letter(site, monkeypatch):
    calls = []
    monkeypatch.setattr(web, "write_claim", lambda c, rows, language, k: calls.append(c["owed"]) or "Please check.")
    monkeypatch.setattr(web, "read_statement", lambda path, c: json.loads(path.with_suffix(".json").read_text(encoding="utf-8")))
    case = site.get("/api/statement/o01").json()
    assert case["summary"]["owed"][0]["owed"] == 1300 and sum("owed" in r["topics"] for r in case["rows"]) == 2
    ask = lambda row, language="en", statement="o01": site.post("/api/claim", data={"statement": statement, "row": row, "language": language})
    row = case["summary"]["owed"][0]["row"]
    assert ask(row).json() == ask(row).json() == {"message": "Please check."} and calls == [1300]
    assert ask(0).status_code == ask(row, statement="o03").status_code == 404 and ask(row, "xx").status_code == 422


def test_a_button_that_knows_its_topic_does_not_ask_prism(site, monkeypatch):
    monkeypatch.setattr(web, "choose_topic", lambda *a: 1 / 0)
    ask = lambda known: site.post("/api/ask", data={"statement": "01", "question": "a", "known": known})
    assert ask("charges").json()["topic"] == "charges" and ask("made up").status_code == 502


def test_a_new_visitor_sees_what_it_is_first(site):
    page = site.get("/").text
    assert page.index('id="home"') < page.index('id="stage"') and 'href="#try"' in page
    for w in site.get("/words.json").json().values():
        assert all(w[k] for k in ("hero", "why", "start", "s1", "s2", "s3", "sample", "proof")) and "{n}" in w["all"] and "{n}" in w["fee"] and "{p}" in w["sure"] and "₹100" in w["why"] and "5" in w["why"]


def test_the_first_page_can_be_heard_in_every_language(site, monkeypatch, tmp_path):
    said = []

    def speak(text, path, c, language):
        said.append(text)
        path.write_bytes(b"clip")
        return path
    monkeypatch.setattr(web, "speak", speak)
    monkeypatch.setattr(web, "hellos", type("Folder", (), {"name": str(tmp_path)}))
    monkeypatch.setattr(web, "PER_MINUTE", 99)
    for _ in range(2):
        assert all(site.get(f"/hello/{code}.wav").content == b"clip" for code in web.PHRASES)
    assert len(said) == 11 and all("₹1,300" in s and "{" not in s for s in said)  # made once each
    assert all(s in site.get("/").text for s in web.HELLO.values())  # the page shows the same words
    assert site.get("/hello/xx.wav").status_code == 404
    assert site.get("/hello/en.wav", headers={"Range": "bytes=0-1"}).status_code == 206


def test_a_failed_hello_is_not_kept(site, monkeypatch, tmp_path):
    monkeypatch.setattr(web, "hellos", type("Folder", (), {"name": str(tmp_path)}))
    good = web.speak
    monkeypatch.setattr(web, "speak", lambda *a: 1 / 0)
    assert site.get("/hello/en.wav").status_code == 502
    monkeypatch.setattr(web, "speak", good)
    assert site.get("/hello/en.wav").content == b"clip"


def test_the_payments_come_right_after_the_answer(site):
    page = site.get("/").text
    assert page.index('id="stage"') < page.index('id="proof"') < page.index('id="form"')
    assert "#your-own-statement" in page and "\n## Your own statement\n" in (web.HERE / "README.md").read_text(encoding="utf-8")


def test_a_link_to_the_sample_opens_at_the_top(site):
    page = site.get("/").text
    assert '"#try"' in page and 'id="try"' not in page  # an element with that id would make the browser jump past the answer


def test_every_headline_has_a_question_and_a_line_that_can_turn(site):
    heads = [w["hero"] for w in site.get("/words.json").json().values()]
    assert len(heads) == 9 and all(len(h.split("? ")) == 2 for h in heads)


def test_no_is_remembered_and_only_the_confirmed_payment_is_spoken(site, monkeypatch):
    rows = json.loads((web.HERE / "data" / "owed_practice" / "statement_01.json").read_text(encoding="utf-8"))["transactions"]
    monkeypatch.setattr(web, "read_statement", lambda path, c: {"transactions": rows})
    monkeypatch.setattr(web, "choose_topic", lambda q, c, language: ("owed", 0.95))
    row = web.find_late_returns(rows)[0]["row"]
    ask = lambda **d: site.post("/api/ask", data={"statement": "o01", "question": "What does my bank owe me?", **d}).json()
    assert "₹1,300" in ask()["answer"] and "₹1,300" in ask(row=row)["answer"]
    said = ask(said_no=str(row))
    assert "₹" not in said["answer"] and "₹" not in said["english"]


def test_every_language_tells_people_what_to_do_next(site):
    more = site.get("/words.json").json()
    for w in more.values():
        assert all(x in w["after"] for x in ("cms.rbi.org.in", "14448", "30", "4")) and w["nocash"] != w["gotcash"] and "{no}" in w["askpay"] and len(w["head"]) == 3
    assert "Id=13807" in site.get("/").text and "11693" not in site.get("/").text
