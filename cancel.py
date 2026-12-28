"""Write a message that cancels a subscription, with Sarvam 105B.

    python cancel.py data/messy_practice/statement_08.pdf "Khelzone Spo" --language ta

105B writes the wording but never sees the amount or the date. It leaves gaps called {company}, {price} and {date}, and
this code fills them from the statement. A message with a missing gap, a number of its own or the wrong alphabet is
thrown away. Nothing is sent: the person reads it, changes it and sends it.
"""
import argparse
import re
import sys

from answers import day, rupees, spoken_name
from languages import LANGUAGES, SCRIPTS
from money import find_subscriptions
from phrases import PHRASES

GAPS = ("{company}", "{price}", "{date}")
PROMPT = """Write a short, polite message in {language} from a customer to a company. The customer wants to:
1. cancel their subscription
2. stop all future automatic payments
3. get a written confirmation

Rules:
- Use the exact text {{company}} for the company, {{price}} for the last payment and {{date}} for the day of that payment. Use each one at least once.
- Do not write any digits, names, order numbers, email addresses, phone numbers or reasons. The customer has not given you any.
- Say when the last payment was in a sentence of its own, as something that already happened. Do not ask for a refund or to close an account.
- Write requests such as "please cancel", never "I want to". Do not show whether the customer is a man or a woman.
- Three to five sentences, in everyday {language}{script}. Common English words such as subscription and autopay may stay in English.
- End with a full sentence. No sign-off and no name.
- Reply with the message only."""


GENDERED = re.compile(r"[ाी] हूँ|ूँग[ाी]|(?:कर|इच्छि|माग|शक|कळव)(?:तो|ते)(?=[\s.,]|$)|[ਾੀ] ਹਾਂ|ਾਂਗ[ਾੀ]|(?:તો|તી|્યો|હી) છું|હું [^.]*(?:તો|તી) (?:હતો|હતી|નથી)")  # verbs that say whether the writer is a man or a woman


def usable(text: str, language: str, gaps: tuple = GAPS) -> bool:
    without_gaps = text
    for gap in gaps:
        without_gaps = without_gaps.replace(gap, "")
    letters = [c for c in without_gaps if c.isalpha()]
    native = sum(bool(re.match(f"[{SCRIPTS[language]}]", c)) for c in letters) if language != "en" else len(letters)
    return (all(gap in text for gap in gaps) and not re.search(r"[{}\[\]\d@]", without_gaps)
            and not re.search("चाहत[ाी]|करत[ाी] ह", text) and not GENDERED.search(text)
            and 60 <= len(text) <= 2500 and text.rstrip("\"'”’*) ")[-1:] in ".!?।"  # a reply that ran out of room stops in the middle of a sentence
             and native >= 0.5 * max(1, len(letters)))


def write_message(subscription: dict, language: str, client) -> str:
    """subscription: one item from money.find_subscriptions"""
    prompt = PROMPT.format(language=LANGUAGES[language]["name"], script="" if language == "en" else ", in its own alphabet")
    for _ in range(3):
        reply = client.chat.completions_v2(model="sarvam-105b", messages=[{"role": "user", "content": prompt}], reasoning_effort="low", max_tokens=6000)
        text = (reply.choices[0].message.content or "").strip()
        if usable(text, language):
            last = subscription["payments"][-1]
            for gap, value in zip(GAPS, (spoken_name(subscription["merchant"]), rupees(last["amount"]), day(last["date"], PHRASES[language]))):
                text = text.replace(gap, value)
            return text
    raise RuntimeError("105B didn't write a usable message in three tries")


def main():
    from read_statement import read_statement
    from voice import connect
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("statement")
    ap.add_argument("company")
    ap.add_argument("--language", choices=LANGUAGES, default="en")
    args = ap.parse_args()
    client = connect()
    active = {spoken_name(s["merchant"]).lower(): s for s in find_subscriptions(read_statement(args.statement, client)["transactions"]) if s["still_active"]}
    if args.company.lower() not in active:
        raise SystemExit("Choose one of: " + ", ".join(active))
    print(write_message(active[args.company.lower()], args.language, client))


if __name__ == "__main__":
    main()
