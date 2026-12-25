"""Say an answer in English with Sarvam Translate, so people who can't read a language can check what the app said."""
import re
import unicodedata


def numbers(text: str) -> list:
    text = "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in text)
    return sorted(float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text))


def to_english(text: str, language: str, client) -> tuple:
    """(English, True if every number survived)"""
    english = client.text.translate(input=text, source_language_code=f"{language}-IN", target_language_code="en-IN",
                                    model="sarvam-translate:v1", numerals_format="international").translated_text
    return english, numbers(english) == numbers(text)
