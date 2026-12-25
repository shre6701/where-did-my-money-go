import base64
import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import check_voice as cv
import voice
from languages import LANGUAGES


def fake_client(seen, transcript="You paid ₹519 on 14 November."):
    from sarvamai import SarvamAI

    def answer(request):
        body = request.read()
        seen.append((request.url.path, body))
        if request.url.path == "/text-to-speech":
            return httpx.Response(200, json={"request_id": "r", "audios": [base64.b64encode(b"RIFFclip").decode()]})
        return httpx.Response(200, json={"request_id": "r", "transcript": transcript, "language_code": "en-IN"})
    return SarvamAI(api_subscription_key="test", httpx_client=httpx.Client(transport=httpx.MockTransport(answer)))


def test_speaks_and_listens(tmp_path, monkeypatch):
    monkeypatch.delenv("VOICE_MODEL", raising=False)
    seen = []
    client = fake_client(seen)
    clip = voice.speak("You paid ₹519.", tmp_path / "audio" / "a.wav", client)
    assert clip.read_bytes() == b"RIFFclip"
    assert voice.listen(clip, client) == "You paid ₹519 on 14 November."
    sent = json.loads(seen[0][1])
    assert (sent["model"], sent["speaker"], sent["language_code"]) == ("bulbul:v4-flash", "simran_en_customer", "en-IN")
    assert b"saaras:v4" in seen[1][1] and b"RIFFclip" in seen[1][1]


def test_the_voice_model_comes_from_env(tmp_path, monkeypatch):
    monkeypatch.setenv("VOICE_MODEL", " some-other-model ")
    seen = []
    voice.speak("Hello", tmp_path / "a.wav", fake_client(seen))
    assert json.loads(seen[0][1])["model"] == "some-other-model"


def test_long_text_is_refused_before_it_costs_anything(tmp_path):
    with pytest.raises(ValueError, match="501"):
        voice.speak("a" * 501, tmp_path / "a.wav", None)


def test_every_sentence_is_read_back_as_itself():
    for language in LANGUAGES:
        for case in cv.CASES:
            assert cv.judge(*case, cv.sentence(*case, language), language) == "correct", (case, language)


def test_malayalam_and_odia_change_voice_on_another_model(tmp_path, monkeypatch):
    seen = []
    monkeypatch.delenv("VOICE_MODEL", raising=False)
    voice.speak("a", tmp_path / "a.wav", fake_client(seen), "ml")
    monkeypatch.setenv("VOICE_MODEL", "some-other-model")
    voice.speak("a", tmp_path / "a.wav", fake_client(seen), "ml")
    assert [json.loads(b)["speaker"] for _, b in seen] == ["sreejith_ml_customer", "aparna_hi_customer"]


@pytest.mark.parametrize("case, language, text", [
    # The first four are what Saaras really wrote on 24 December.
    ((1499, 5, 11), "en", "You paid one thousand four hundred and ninety nine rupees on 5th November."),
    ((17.7, 13, 11), "en", "You paid seventeen point seven rupees on thirteenth November."),
    ((1499, 5, 11), "hi", "आपने 5 नवंबर को ₹1499 दिए।"),
    ((17.7, 13, 11), "hi", "आपने 13 नवंबर को 17.7 रुपये दिए।"),
    ((125866.76, 21, 11), "en", "You paid one lakh twenty-five thousand eight hundred and sixty-six rupees and seventy-six paise on twenty-first November."),
    ((125866.76, 21, 11), "en", "You paid 1,25,866 rupees and 76 paise on November 21st."),
    ((100000, 1, 11), "en", "You paid one lakh rupees on the first of November."),
    ((15500, 6, 9), "en", "You paid fifteen thousand five hundred rupees on sixth September."),
    ((99, 29, 9), "en", "You paid ninety nine rupees on twenty ninth September."),
    ((1199, 30, 10), "en", "You paid one thousand one hundred ninety nine rupees on thirtieth October."),
    ((125866.76, 21, 11), "hi", "आपने 21 नवम्बर को 1 लाख 25 हज़ार 866 रुपये 76 पैसे दिए।"),
    ((17.7, 13, 11), "hi", "आपने १३ नवंबर को १७ रुपये ७० पैसे दिए।"),
    ((15500, 6, 9), "ta", "நீங்கள் செப்டம்பர் 6 அன்று 15 ஆயிரத்து 500 ரூபாய் செலுத்தினீர்கள்."),
    ((100000, 1, 11), "bn", "আপনি ১ নভেম্বর ১ লাখ টাকা দিয়েছেন।"),
])
def test_reads_the_ways_saaras_can_write_it(case, language, text):
    assert cv.judge(*case, text, language) == "correct", cv.heard(text, language)


@pytest.mark.parametrize("text, result", [
    ("You paid ₹590 on 14 November.", "wrong amount"),
    ("You paid ₹5 19 on 14 November.", "wrong amount"),
    ("You paid five nineteen rupees on 14 November.", "wrong amount"),
    ("You paid five hundred ninety rupees on 14 November.", "wrong amount"),
    ("You paid ₹519 on 15 November.", "wrong date"),
    ("You paid five hundred nineteen rupees on fourteenth October.", "wrong date"),
    ("You paid ₹519.", "unclear"),
    ("You paid some money on 14 November.", "unclear"),
])
def test_mistakes_are_not_counted_as_correct(text, result):
    assert cv.judge(519, 14, 11, text, "en") == result


@pytest.fixture
def folders(tmp_path, monkeypatch):
    monkeypatch.setattr(cv, "AUDIO", tmp_path / "audio")
    monkeypatch.setattr(cv, "SAVED", tmp_path / "cache")
    monkeypatch.delenv("VOICE_MODEL", raising=False)
    return tmp_path


def test_a_clip_that_passes_is_deleted_and_the_next_run_is_free(folders):
    seen = []
    client = fake_client(seen)
    for _ in range(2):
        assert cv.check((519, 14, 11), "en", "english_01", client)[0] == "correct"
    assert len(seen) == 2 and list(cv.AUDIO.iterdir()) == []


def test_a_clip_that_fails_is_kept_and_not_paid_for_twice(folders):
    seen = []
    client = fake_client(seen, "You paid ₹590 on 14 November.")
    for _ in range(2):
        result, _, _, clip = cv.check((519, 14, 11), "en", "english_01", client)
        assert result == "wrong amount" and clip.exists()
    assert len(seen) == 2


def test_keep_again_and_another_model_make_new_clips(folders, monkeypatch):
    seen = []
    client = fake_client(seen)
    case = ((519, 14, 11), "en", "english_01", client)
    cv.check(*case)
    assert cv.check(*case, keep=True)[3].exists() and len(seen) == 4
    cv.check(*case, keep=True)
    assert len(seen) == 4
    cv.check(*case, again=True)
    assert len(seen) == 6
    monkeypatch.setenv("VOICE_MODEL", "some-other-model")
    cv.check(*case)
    assert len(seen) == 8


def test_word_times_from_saaras(tmp_path):
    from sarvamai import SarvamAI
    seen = []

    def server(request):
        seen.append(request.read())
        return httpx.Response(200, json={"request_id": "r", "transcript": "Hello there", "language_code": "en-IN",
                                         "words": [{"text": "Hello", "start": 0.1, "end": 0.4}, {"text": "there", "start": 0.4, "end": 0.9}]})
    client = SarvamAI(api_subscription_key="test", httpx_client=httpx.Client(transport=httpx.MockTransport(server)))
    (tmp_path / "a.wav").write_bytes(b"clip")
    assert voice.listen_words(tmp_path / "a.wav", client) == [("Hello", 0.1, 0.4), ("there", 0.4, 0.9)]
    assert b"timestamp_granularity" in seen[0]
