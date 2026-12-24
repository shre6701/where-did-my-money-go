"""Does the voice say the amount and the date correctly?

    python check_voice.py                        English and Hindi, 12 clips each
    python check_voice.py --language ta mr       choose the languages
    python check_voice.py --language all --few   2 clips in every language, to try it first

Languages: en hi bn gu kn ml mr od pa ta te

Bulbul speaks a sentence, Saaras writes down what it heard, and this script compares the two.
What Saaras heard is saved in cache/, so running it again costs nothing. A clip is deleted once it passes, so
audio/ only holds the clips you need to listen to. --keep keeps them all, --again ignores what was saved.
A mismatch can be Bulbul's mistake or Saaras's, so listen to those clips before blaming either.
"""
import argparse
import hashlib
import re
import sys
import unicodedata

from languages import LANGUAGES
from voice import AUDIO, HERE, connect, listen, settings, speak

SAVED = HERE / "cache" / "voice"

# amount, day, month
CASES = [(1499, 5, 11), (17.70, 13, 11), (295, 14, 11), (519, 14, 11), (99, 29, 9), (549, 19, 10),
         (2050, 2, 10), (15500, 6, 9), (100000, 1, 11), (125866.76, 21, 11), (1199, 30, 10), (79, 28, 9)]

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
WORDS = {w: i for i, w in enumerate(ONES)} | {w: 20 + 10 * i for i, w in enumerate(TENS)}
ORDINALS = {"first": 1, "second": 2, "third": 3, "fifth": 5, "eighth": 8, "ninth": 9, "twelfth": 12, "twentieth": 20, "thirtieth": 30}
ORDINALS |= {w + "th": n for w, n in WORDS.items() if 4 <= n < 20 and n not in ORDINALS.values()}


def indian(amount: float) -> str:
    """125866.76 -> 1,25,866.76"""
    whole, _, paise = f"{amount:.2f}".partition(".")
    head, tail = whole[:-3], whole[-3:]
    head = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head)
    return (head + "," if head else "") + tail + ("" if paise == "00" else "." + paise)


def sentence(amount, day, month, language):
    words = LANGUAGES[language]
    return words["sentence"].format(amount=indian(amount), day=day, month=words["months"][month - 9])


def english_digits(text: str) -> str:
    """"one thousand four hundred and ninety nine" -> "1499", "seventeen point seven" -> "17.7", "twenty first" -> "21" """
    out, total, part, active, decimals = [], 0, 0, False, None

    def finish():
        nonlocal total, part, active, decimals
        if active:
            out.append(str(total + part) + ("." + decimals if decimals else ""))
        total, part, active, decimals = 0, 0, False, None

    tokens = re.findall(r"[a-z]+|\d[\d,]*(?:\.\d+)?(?:st|nd|rd|th)?|[^\sa-z\d]", re.sub(r"(?<=[a-z])-(?=[a-z])", " ", text))
    for i, t in enumerate(tokens):
        following = tokens[i + 1] if i + 1 < len(tokens) else ""
        if decimals is not None and t in WORDS and WORDS[t] < 10:
            decimals += str(WORDS[t])
        elif t in WORDS and decimals is None:
            last = part % 100
            fits = not active or (last == 0 and (part or total)) or (last >= 20 and last % 10 == 0 and 0 < WORDS[t] < 10)
            if not fits:  # "five nineteen" is two numbers, not 24
                finish()
            part, active = part + WORDS[t], True
        elif t in ORDINALS:
            if active and not (part % 100 >= 20 and part % 10 == 0 and ORDINALS[t] < 10):
                finish()
            part, active = part + ORDINALS[t], True
            finish()
        elif active and t == "hundred":
            part *= 100
        elif active and t in ("thousand", "lakh", "lakhs"):
            total, part = total + part * (1000 if t == "thousand" else 100000), 0
        elif active and t == "point":
            decimals = ""
        elif active and t == "and" and (following in WORDS or following in ORDINALS):
            pass
        else:
            finish()
            out.append(t)
    finish()
    return " ".join(out)


def heard(text: str, language: str):
    """(amounts, date) in the text. Handles ₹1,25,866.76 as well as "1 lakh 25 thousand 866 rupees and 76 paise"."""
    words = LANGUAGES[language]
    tidy = lambda s: unicodedata.normalize("NFC", s).lower()
    text = "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in tidy(text))
    if language == "en":
        text = english_digits(text)
    month = "|".join(f"(?P<m{i}>{tidy(s)})" for i, s in enumerate(words["starts"], 9))
    rest = r"[^\s\d,.|]*"
    date = None
    for pattern in (rf"(?<![\d.,])(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?(?:{month}){rest}",
                    rf"(?<!\S)(?:{month}){rest}\s+(?P<day>\d{{1,2}})(?![\d.,]*\d)"):
        m = re.search(pattern, text)
        if m:
            date = (int(m["day"]), next(i for i in (9, 10, 11) if m[f"m{i}"]))
            text = text[:m.start()] + " | " + text[m.end():]
            break
    scale = {tidy(w): 100000 for w in words["lakh"]} | {tidy(w): 1000 for w in words["thousand"]}
    longest_first = lambda ws: "|".join(sorted(map(re.escape, ws), key=len, reverse=True))
    paise_words = longest_first(tidy(w) for w in words["paise"])
    amounts, open_sum = [], False
    for m in re.finditer(rf"(\d[\d,]*(?:\.\d+)?)\s*({longest_first(scale)})?|({paise_words})|(\|)", text):
        number, unit, paise, end = m.groups()
        if end:
            open_sum = False
        elif paise:
            if len(amounts) > 1:  # "17 rupees 70 paise" was read as 17 and 70
                last = amounts.pop()
                amounts[-1] += last / 100
        else:
            value = float(number.replace(",", "")) * scale.get(unit, 1)
            if open_sum:
                amounts[-1] += value
            else:
                amounts.append(value)
            open_sum = unit is not None
    return [round(a, 2) for a in amounts], date


def judge(amount, day, month, text, language) -> str:
    amounts, date = heard(text, language)
    if not amounts:
        return "unclear"  # written in words this script can't read, or missing: a person has to listen
    if amounts != [round(amount, 2)]:
        return "wrong amount"
    return "correct" if date == (day, month) else ("unclear" if date is None else "wrong date")


def check(case, language, name, client, keep=False, again=False):
    """(result, what was said, what was heard, clip). Only calls Sarvam for what isn't saved already."""
    said = sentence(*case, language)
    # A different sentence, voice or model gets a new name, so an old result is never reused by mistake.
    key = hashlib.sha256("|".join([said, *settings(language)]).encode()).hexdigest()[:8]
    clip, saved = AUDIO / f"{name}_{key}.wav", SAVED / f"{name}_{key}.txt"
    text = saved.read_text(encoding="utf-8") if saved.exists() and not again else None
    result = text and judge(*case, text, language)
    if again or (not clip.exists() and (text is None or keep or result != "correct")):
        speak(said, clip, client, language)
        text = None  # a new clip needs a new check
    if text is None:
        text = listen(clip, client, language)
        SAVED.mkdir(parents=True, exist_ok=True)
        saved.write_text(text, encoding="utf-8")
    result = judge(*case, text, language)
    if result == "correct" and not keep:
        clip.unlink(missing_ok=True)
    return result, said, text, clip


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # some Windows terminals can't print Indian scripts otherwise
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--language", nargs="+", choices=[*LANGUAGES, "all"], default=["en", "hi"], metavar="LANGUAGE")
    ap.add_argument("--few", action="store_true", help="2 clips per language")
    ap.add_argument("--keep", action="store_true", help="keep the clips that pass too")
    ap.add_argument("--again", action="store_true", help="make new clips even if there are saved results")
    args = ap.parse_args()
    chosen = list(LANGUAGES) if "all" in args.language else list(dict.fromkeys(args.language))
    client, table, to_hear = connect(), [], []
    for language in chosen:
        name, results = LANGUAGES[language]["name"], []
        for i, case in enumerate(CASES[:2] if args.few else CASES, 1):
            result, said, text, clip = check(case, language, f"{name.lower()}_{i:02d}", client, args.keep, args.again)
            results.append(result)
            to_hear += [clip.name] if result != "correct" else []
            print(f"{name} {i:02d}  {result:<13} said: {said}  heard: {text}")
        table.append(f"| {name} | {results.count('correct')} of {len(results)} | {results.count('wrong amount')} "
                     f"| {results.count('wrong date')} | {results.count('unclear')} |")
    print("\n| Language | Correct | Wrong amount | Wrong date | Unclear |\n|---|---|---|---|---|")
    print("\n".join(table))
    print("\nEvery clip passed." if not to_hear else "\nListen to these in the audio folder: " + ", ".join(to_hear))


if __name__ == "__main__":
    main()
