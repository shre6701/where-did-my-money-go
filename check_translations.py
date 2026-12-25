"""Do the answers in ten Indian languages say what they should?

    python check_translations.py                  all ten languages
    python check_translations.py --language ta    one language

The wording in phrases.py was written by AI. Sarvam Translate, which had no part in writing it, turns every answer back into
English. The script checks the numbers and the ₹ signs. The meaning needs a person: compare the two English lines. The full list is saved
in cache/translations.txt. This finds sentences that say the wrong thing, not ones that are correct but sound odd.
"""
import argparse
import json
import sys

from answers import answer
from ask import TOPICS
from languages import LANGUAGES
from translate import to_english
from voice import HERE, connect

EXAMPLE = HERE / "data" / "messy_practice" / "statement_08.json"  # has subscriptions, a price rise, a cancelled one and a charge


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    others = [code for code in LANGUAGES if code != "en"]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--language", nargs="+", choices=others, default=others, metavar="LANGUAGE")
    chosen, client, lines, kept, total = ap.parse_args().language, connect(), [], 0, 0
    rows = json.loads(EXAMPLE.read_text(encoding="utf-8"))["transactions"]
    for language in chosen:
        lines.append(f"\n{LANGUAGES[language]['name']}")
        for topic in TOPICS:
            for transactions in ([rows, []] if topic != "other" else [rows]):  # with something to say, and with nothing
                text = answer(topic, transactions, language)
                english, same = to_english(text, language, client)
                kept, total = kept + same, total + 1
                lines += [f"  {'ok     ' if same else 'AMOUNTS'}  should say: {answer(topic, transactions, 'en')}", f"           says:       {english}", f"           original:   {text}"]
        print("\n".join(lines[-3 * 9 - 1:]))
    out = HERE / "cache" / "translations.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nAmounts kept in {kept} of {total} answers. Now read the pairs: do they mean the same? Saved in {out}")


if __name__ == "__main__":
    main()
