"""Speak an answer with Bulbul and turn speech into text with Saaras.

    python voice.py "You paid ₹519 to StreamKaro on 14 November."
    python voice.py --language ta "நீங்கள் நவம்பர் 14 அன்று ₹519 செலுத்தினீர்கள்."

Languages: en hi bn gu kn ml mr od pa ta te. Write each language in its own script.
The clip is saved as audio/answer.wav and replaced each time. Set VOICE_MODEL in .env to try another Bulbul model.
"""
import argparse
import base64
import os
from pathlib import Path

from languages import DEFAULT_MODEL_ONLY, FALLBACK_VOICE, LANGUAGES

HERE = Path(__file__).parent
AUDIO = HERE / "audio"
MAX_CHARS = 500  # some models take more, but a spoken answer should be short anyway


def connect():
    from dotenv import load_dotenv
    from sarvamai import SarvamAI
    load_dotenv(HERE / ".env")
    if not os.environ.get("SARVAM_API_KEY"):
        raise SystemExit("Add SARVAM_API_KEY to .env first.")
    return SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"].strip(), timeout=90)


def settings(language: str) -> tuple:
    """(model, voice)"""
    other = os.environ.get("VOICE_MODEL", "").strip()
    voice = FALLBACK_VOICE if other and language in DEFAULT_MODEL_ONLY else LANGUAGES[language]["voice"]
    return other or "bulbul:v4-flash", voice


def speak(text: str, path, client, language: str = "en") -> Path:
    """Save the text as a WAV clip."""
    if len(text) > MAX_CHARS:
        raise ValueError(f"The text has {len(text)} characters. Keep it under {MAX_CHARS}.")
    model, voice = settings(language)
    reply = client.text_to_speech.convert(
        text=text, language_code=f"{language}-IN", speaker=voice, model=model,
        enable_preprocessing=True,  # reads ₹1,499 as an amount, not as digits
    )
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(base64.b64decode(reply.audios[0]))
    return path


def listen(path, client, language: str = "en") -> str:
    """Clips must be under 30 seconds."""
    with open(path, "rb") as f:
        return client.speech_to_text.transcribe(file=(Path(path).name, f, "audio/wav"), model="saaras:v4",
                                                mode="transcribe", language_code=f"{language}-IN").transcript


FINAL_QUESTION = ("The speaker asks one question about their bank statement. They may change their mind halfway. Write only the question "
                  "they ended with, in the language they spoke. Leave out anything they took back. Do not answer it.")


def dictate(path, client, language: str = "en", rules: str = None) -> str:
    """What the person meant, without "um" and false starts. Clips must be under 30 seconds. rules: what to write instead."""
    with open(path, "rb") as f:
        reply = client.dictate.transcribe(file=(Path(path).name, f, "audio/wav"), language_code=f"{language}-IN", **({"output_rules": rules} if rules else {}))
    return (reply.output.text if rules and reply.output else None) or reply.text


def listen_words(path, client, language: str = "en") -> list:
    """[(word, start, end)] in seconds. Clips must be under 30 seconds."""
    with open(path, "rb") as f:
        reply = client.speech_to_text.transcribe(file=(Path(path).name, f, "audio/wav"), model="saaras:v4", mode="transcribe",
                                                 language_code=f"{language}-IN", timestamp_granularity="word")
    return [(w.text, w.start, w.end) for w in reply.words or []]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text")
    ap.add_argument("--language", choices=LANGUAGES, default="en")
    args = ap.parse_args()
    print("Saved", speak(args.text, AUDIO / "answer.wav", connect(), args.language))
