import array
import json
import sys
import wave
from pathlib import Path
from types import SimpleNamespace as N

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import cancel
import compare_listening as cl
import dub_video
import voice
from languages import LANGUAGES, SCRIPTS
from money import find_subscriptions
from translate import numbers, to_english

ROWS = json.loads((Path(__file__).parents[1] / "data" / "practice" / "statement_01.json").read_text(encoding="utf-8"))["transactions"]
GOOD = "Hello {company} team, please cancel my subscription. My last payment was {price} on {date}. Please confirm this in writing."


def writer(*replies):
    left, seen = list(replies), []

    def reply(**kw):
        seen.append(kw)
        return N(choices=[N(message=N(content=left.pop(0)))])
    return N(chat=N(completions_v2=reply)), seen


def test_numbers_are_compared_in_any_script():
    assert numbers("₹1,499.50 on 13") == [13, 1499.5] == numbers("१३ को ₹१,४९९.५०")


@pytest.mark.parametrize("english, same", [("You paid ₹519 on 13 November.", True), ("You paid ₹591 on 13 November.", False), ("You paid $519 on 13 November.", False)])
def test_a_changed_number_is_noticed(english, same):
    client = N(text=N(translate=lambda **kw: N(translated_text=english)))
    assert to_english("आपने 13 नवंबर को ₹519 दिए।", "hi", client) == (english, same)


def test_the_message_is_filled_in_by_python():
    client, seen = writer(GOOD)
    subscription = next(s for s in find_subscriptions(ROWS) if "STREAMKARO" in s["merchant"].upper())
    text = cancel.write_message(subscription, "en", client)
    assert "Streamkaro Media" in text and "₹519" in text and "{" not in text
    assert "519" not in str(seen) and "treamkaro" not in str(seen)  # the model never sees them


def test_bad_messages_are_thrown_away():
    bad = [GOOD.replace("{price}", "₹500"), GOOD + " Order 123.", GOOD + " [Your name]", GOOD.replace("{date}", "")]
    assert not any(cancel.usable(t, "en") for t in bad) and cancel.usable(GOOD, "en") and not cancel.usable(GOOD, "ta")
    subscription = find_subscriptions(ROWS)[0]
    client, seen = writer(bad[0], bad[1], GOOD)
    assert cancel.write_message(subscription, "en", client) and len(seen) == 3
    with pytest.raises(RuntimeError):
        cancel.write_message(subscription, "en", writer(None, *bad[:2])[0])


def test_every_language_has_its_letters():
    assert {"en", *SCRIPTS} == set(LANGUAGES) == set(cl.CLEAN)


def make_clip(path):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(8000)
        w.writeframes(array.array("h", [1000, -1000] * 400).tobytes())
    return path


def test_hiss_changes_the_sound_but_not_its_length(tmp_path):
    clean = make_clip(tmp_path / "a.wav")
    noisy = cl.add_hiss(clean, tmp_path / "b.wav", 1)
    with wave.open(str(clean)) as a, wave.open(str(noisy)) as b:
        assert a.getnframes() == b.getnframes() and a.readframes(800) != b.readframes(800)


def test_every_listener_gets_the_same_clips(monkeypatch, tmp_path):
    spoken, heard, by_text = {}, [], dict(zip(cl.CLEAN["en"] + cl.CHANGED["en"], cl.ORDER * 3))
    key = lambda path: path.name.replace("loud_", "").replace("hiss", "clean")

    def speak(text, path, client, language):
        spoken[key(path)] = text
        return make_clip(path)
    monkeypatch.setattr(cl, "speak", speak)
    monkeypatch.setattr(cl, "listen", lambda p, c, l: heard.append(("s", p.name)) or "wrong")
    monkeypatch.setattr(cl, "dictate", lambda p, c, l, rules=None: heard.append((bool(rules), p.name)) or spoken[key(p)])
    monkeypatch.setattr(cl, "choose_topic", lambda t, c, language: (by_text.get(t, "other"), 0.9))
    rows = cl.compare(["en"], None, tmp_path, show=lambda *a: None)
    assert [(r[0], r[1], *r[2].values()) for r in rows] == [("clean", 4, 0, 4, 4), ("hiss", 4, 0, 4, 4), ("loud hiss", 4, 0, 4, 4), ("changed", 8, 0, 8, 8)]
    clips = [{name for who, name in heard if who == w} for w in ("s", True, False)]
    assert clips[0] == clips[1] == clips[2] and len(clips[0]) == 20 and "| hiss | 4 | 0 right, 0.0 s | 4 right" in cl.table(rows)


def test_dictate_can_be_told_what_to_write(tmp_path):
    clip, sent = make_clip(tmp_path / "a.wav"), []
    client = lambda output: N(dictate=N(transcribe=lambda **kw: sent.append(kw) or N(text="all of it", output=output)))
    assert voice.dictate(clip, client(None)) == "all of it" and "output_rules" not in sent[0]
    assert voice.dictate(clip, client(N(text="the end")), "hi", voice.FINAL_QUESTION) == "the end" and sent[1]["output_rules"]
    assert voice.dictate(clip, client(N(text=None)), "hi", voice.FINAL_QUESTION) == "all of it"


def test_dubbing_saves_what_finished_and_names_what_did_not(tmp_path):
    video, said = tmp_path / "demo.mp4", []
    video.write_bytes(b"v")
    states = iter(["queued", "in_progress", "partial_failure"])
    items = [N(target_language="hi-IN", status="completed", download_url="https://x/hi"), N(target_language="ta-IN", status="failed", download_url=None)]
    client = N(dubbing=N(create=lambda **kw: N(data=N(job_id="j1", upload_url="https://x/up")), upload=lambda *a: None, start=lambda **kw: None,
                         get_live_status=lambda j: N(data=N(status=next(states), progress=1, error_message=None)),
                         get_export_status=lambda j, limit: N(data=N(exports=items))))
    fetch = lambda url, **kw: N(raise_for_status=lambda: N(content=b"dubbed"))
    saved = dub_video.dub(video, ["hi", "ta"], client, tmp_path / "videos", wait=0, show=said.append, fetch=fetch)
    assert [p.name for p in saved] == ["demo_hi.mp4"] and saved[0].read_bytes() == b"dubbed" and "Tamil" in said[-1]


def test_questions_are_translated_only_when_needed():
    import ask
    client = N(text=N(translate=lambda **kw: N(translated_text="Which subscription costs more?")))
    assert ask.in_english("எந்த subscription விலை உயர்ந்தது?", client, "ta") == "Which subscription costs more?"
    assert ask.in_english("What did the bank charge me?", None, "ta") == "What did the bank charge me?"
    assert ask.in_english("बैंक ने कितना charge लिया?", None, "hi") == "बैंक ने कितना charge लिया?"
    assert ask.in_english("எந்த?", None, "ta") == "எந்த?"  # the translator failed


def test_dubbing_spells_odia_its_own_way():
    assert [dub_video.short_code(x) for x in ("or-IN", "Odia", "hi-IN", "Tamil")] == ["od", "od", "hi", "ta"]
