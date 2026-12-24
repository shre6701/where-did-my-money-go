import base64
import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import check_voice as cv
import voice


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
    for language in ("en-IN", "hi-IN"):
        for case in cv.CASES:
            assert cv.judge(*case, cv.sentence(*case, language)) == "correct", (case, language)


@pytest.mark.parametrize("text, amounts, date", [
    ("You paid 1,25,866.76 rupees on November 21st.", [125866.76], (21, 11)),
    ("आपने 21 नवम्बर को 1 लाख 25 हज़ार 866 रुपये 76 पैसे दिए।", [125866.76], (21, 11)),
    ("आपने १३ नवंबर को १७ रुपये ७० पैसे दिए।", [17.7], (13, 11)),
    ("आपने 6 सितंबर को 15 हजार 500 रुपये दिए।", [15500], (6, 9)),
    ("You paid 1 lakh rupees on the 1st of November.", [100000], (1, 11)),
    ("You paid Rs. 519.", [519], None),
])
def test_understands_the_ways_an_amount_can_be_written(text, amounts, date):
    assert cv.heard(text) == (amounts, date)


@pytest.mark.parametrize("text, result", [
    ("You paid ₹590 on 14 November.", "wrong amount"),
    ("You paid ₹5 19 on 14 November.", "wrong amount"),
    ("You paid ₹519 on 15 November.", "wrong date"),
    ("You paid ₹519.", "unclear"),
    ("You paid five hundred nineteen rupees on 14 November.", "unclear"),
])
def test_mistakes_are_not_counted_as_correct(text, result):
    assert cv.judge(519, 14, 11, text) == result
