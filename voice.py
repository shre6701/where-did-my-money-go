"""Speak an answer with Bulbul and turn speech into text with Saaras.

    python voice.py "You paid ₹519 to StreamKaro on 14 November."

The clip is saved in audio/. Set VOICE_MODEL in .env to try another Bulbul model.
"""
import base64
import os
import sys
from pathlib import Path

HERE = Path(__file__).parent
AUDIO = HERE / "audio"
VOICES = {"en-IN": "simran_en_customer", "hi-IN": "aparna_hi_customer"}
MAX_CHARS = 500  # some models take more, but a spoken answer should be short anyway


def connect():
    from dotenv import load_dotenv
    from sarvamai import SarvamAI
    load_dotenv(HERE / ".env")
    if not os.environ.get("SARVAM_API_KEY"):
        raise SystemExit("Add SARVAM_API_KEY to .env first.")
    return SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"].strip(), timeout=90)


def speak(text: str, path, client, language: str = "en-IN") -> Path:
    """Save the text as a WAV clip."""
    if len(text) > MAX_CHARS:
        raise ValueError(f"The text has {len(text)} characters. Keep it under {MAX_CHARS}.")
    reply = client.text_to_speech.convert(
        text=text, language_code=language, speaker=VOICES[language],
        model=os.environ.get("VOICE_MODEL", "").strip() or "bulbul:v4-flash",
        enable_preprocessing=True,  # reads ₹1,499 as an amount, not as digits
    )
    path = Path(path)
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(base64.b64decode(reply.audios[0]))
    return path


def listen(path, client, language: str = "en-IN") -> str:
    """Clips must be under 30 seconds."""
    with open(path, "rb") as f:
        return client.speech_to_text.transcribe(file=(Path(path).name, f, "audio/wav"), model="saaras:v4",
                                                mode="transcribe", language_code=language).transcript


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    hindi = any("\u0900" <= c <= "\u097f" for c in sys.argv[1])
    print("Saved", speak(sys.argv[1], AUDIO / "answer.wav", connect(), "hi-IN" if hindi else "en-IN"))
