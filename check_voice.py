"""Does the voice say the amount and the date correctly?

    python check_voice.py          24 clips, 12 in English and 12 in Hindi
    python check_voice.py --few    4 clips, to try it first

Bulbul speaks a sentence, Saaras writes down what it heard, and this script compares the two.
A mismatch can be Bulbul's mistake or Saaras's, so listen to those clips before blaming either.
"""
import argparse
import re
import sys

from voice import AUDIO, connect, listen, speak

MONTHS = {9: ("September", "सितंबर"), 10: ("October", "अक्टूबर"), 11: ("November", "नवंबर")}
HEARD_AS = {"september": 9, "सितंबर": 9, "सितम्बर": 9, "october": 10, "अक्टूबर": 10, "अक्तूबर": 10,
            "november": 11, "नवंबर": 11, "नवम्बर": 11}
CASES = [(1499, 5, 11), (17.70, 13, 11), (295, 14, 11), (519, 14, 11), (99, 29, 9), (549, 19, 10),
         (2050, 2, 10), (15500, 6, 9), (100000, 1, 11), (125866.76, 21, 11), (1199, 30, 10), (79, 28, 9)]

NUMBER = r"\d[\d,]*(?:\.\d+)?"
MONTH = "|".join(HEARD_AS)
SCALE = {"lakh": 1e5, "lakhs": 1e5, "लाख": 1e5, "thousand": 1e3, "हजार": 1e3, "हज़ार": 1e3, "hundred": 100, "सौ": 100}


def indian(amount: float) -> str:
    """125866.76 -> 1,25,866.76"""
    whole, _, paise = f"{amount:.2f}".partition(".")
    head, tail = whole[:-3], whole[-3:]
    head = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head)
    return (head + "," if head else "") + tail + ("" if paise == "00" else "." + paise)


def sentence(amount, day, month, language):
    if language == "hi-IN":
        return f"आपने {day} {MONTHS[month][1]} को ₹{indian(amount)} दिए।"
    return f"You paid ₹{indian(amount)} on {day} {MONTHS[month][0]}."


def heard(text: str):
    """(amounts, date) in the text. Handles 1,25,866.76 as well as "1 लाख 25 हज़ार 866 रुपये 76 पैसे"."""
    text = text.lower().translate(str.maketrans("०१२३४५६७८९", "0123456789")).replace("हज\u093cार", "हज़ार")
    date = None
    for pattern, day_first in ((rf"(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({MONTH})", True),
                               (rf"({MONTH})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b", False)):
        m = re.search(pattern, text)
        if m:
            day, month = m.groups() if day_first else reversed(m.groups())
            date = (int(day), HEARD_AS[month])
            text = text[:m.start()] + " | " + text[m.end():]
            break
    amounts, open_sum = [], False
    words = "|".join(sorted(SCALE, key=len, reverse=True))
    for m in re.finditer(rf"({NUMBER})\s*({words})?|(paise|paisa|पैसे|पैसा)|(\|)", text):
        number, scale, paise, end = m.groups()
        if end:
            open_sum = False
        elif paise:
            if len(amounts) > 1:  # "17 रुपये 70 पैसे" was read as 17 and 70
                last = amounts.pop()
                amounts[-1] += last / 100
        else:
            value = float(number.replace(",", "")) * SCALE.get(scale, 1)
            if open_sum:
                amounts[-1] += value
            else:
                amounts.append(value)
            open_sum = scale is not None
    return [round(a, 2) for a in amounts], date


def judge(amount, day, month, text) -> str:
    amounts, date = heard(text)
    if not amounts:
        return "unclear"  # written in words, or missing: a person has to listen
    if amounts != [round(amount, 2)]:
        return "wrong amount"
    return "correct" if date == (day, month) else ("unclear" if date is None else "wrong date")


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # some Windows terminals cannot print Hindi otherwise
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--few", action="store_true")
    cases = CASES[:2] if ap.parse_args().few else CASES
    client, table = connect(), []
    for language, name in (("en-IN", "English"), ("hi-IN", "Hindi")):
        results = []
        for i, (amount, day, month) in enumerate(cases, 1):
            said = sentence(amount, day, month, language)
            clip = speak(said, AUDIO / f"{name.lower()}_{i:02d}.wav", client, language)
            text = listen(clip, client, language)
            results.append(judge(amount, day, month, text))
            print(f"{clip.name}  {results[-1]:<13} said: {said}  heard: {text}")
        table.append(f"| {name} | {results.count('correct')} of {len(results)} | {results.count('wrong amount')} "
                     f"| {results.count('wrong date')} | {results.count('unclear')} |")
    print("\n| Language | Correct | Wrong amount | Wrong date | Unclear |\n|---|---|---|---|---|")
    print("\n".join(table))
    print("\nListen to every clip that isn't correct, in the audio folder.")


if __name__ == "__main__":
    main()
