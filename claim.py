"""Write a letter that asks the bank to pay for returning money late, with Sarvam 105B.

    python claim.py data/owed_practice/statement_01.pdf --language ta

105B writes the wording but never sees an amount, a date or the rule's number. It leaves gaps, and this code fills them. The
letter asks the bank to check. It doesn't accuse it of anything. Nothing is sent: the person reads it and sends it.
"""
import argparse
import re
import sys

from answers import day, rupees
from cancel import usable
from languages import LANGUAGES
from owed import RULE, find_late_returns
from phrases import PHRASES

GAPS = ("{amount}", "{paid}", "{back}", "{owed}", "{rule}")
FAILED = {"cash": "a cash machine took money from the customer's account but gave no cash", "payment": "a UPI or card payment failed, but the money left the customer's account"}
PROMPT = """Write a short, polite letter in {language} from a customer to their bank. What happened: {failed}. The bank returned the money later than the Reserve Bank of India (RBI) allows. The customer asks the bank to:
1. check this transaction
2. credit any compensation that is due under the RBI rule on failed transactions
3. reply in writing

Rules:
- Use each of these exact texts at least once: {{amount}} for the money that was taken, {{paid}} for the day it was taken, {{back}} for the day it came back, {{owed}} for the compensation, {{rule}} for the RBI circular's number.
- Write "RBI circular" just before {{rule}}, in {language} if it has a common word for circular. One sentence of its own says that {{owed}} is what the writer calculated.
- Write in the first person, as the customer, all the way through. Every word is in {language}, apart from RBI, ATM, UPI and circular. Give each of the three requests its own sentence.
- Do not write any digits, names, account numbers, phone numbers or email addresses, and do not leave other gaps. The customer has not given you any.
- Ask, don't accuse. Do not threaten, and do not say the bank broke the law.
- Do not show whether the customer is a man or a woman. Write requests such as "please check", never "I want".
- Four to six sentences, in everyday {language}{script}. 
- End with a full sentence. No sign-off and no name.
- Reply with the letter only."""


CLUMSY = re.compile(r"calculat\w*[^.]*calculat|ਚਾਹੁੰਦਾ|ਚਾਹੁੰਦੀ|ਕਰਦਾ ਹਾਂ|ਕਰਦੀ ਹਾਂ", re.I)  # said twice, or Punjabi that says whether the writer is a man or a woman
ENGLISH = {"rbi", "atm", "upi", "circular", "payment", "bank"}  # the only English words a letter in another language may hold


def stray_english(text: str, language: str) -> bool:
    for gap in GAPS:
        text = text.replace(gap, "")
    return language != "en" and any(w.lower() not in ENGLISH for w in re.findall(r"[A-Za-z]+", text))


def write_claim(case: dict, transactions: list, language: str, client) -> str:
    """case: one item from owed.find_late_returns"""
    words = PHRASES[language]
    prompt = PROMPT.format(language=LANGUAGES[language]["name"], failed=FAILED[case["kind"]], script="" if language == "en" else ", in its own alphabet")
    for _ in range(4):
        reply = client.chat.completions_v2(model="sarvam-105b", messages=[{"role": "user", "content": prompt}], reasoning_effort="low", max_tokens=8000)
        text = (reply.choices[0].message.content or "").strip()
        if usable(text, language, GAPS) and not stray_english(text, language) and not CLUMSY.search(text):
            for gap, value in zip(GAPS, (rupees(case["amount"]), day(case["paid"], words), day(case["back"], words), rupees(case["owed"]), RULE)):
                text = text.replace(gap, value)
            line = lambda i, sign: f"{transactions[i]['date']}  {transactions[i]['description']}  {sign}{rupees(case['amount'])}"
            return f"{text}\n\n{line(case['row'], '-')}\n{line(case['back_row'], '+')}"  # as printed, so the bank can find them
    raise RuntimeError("105B didn't write a usable letter in four tries")


def main():
    from read_statement import read_statement
    from voice import connect
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("statement")
    ap.add_argument("--language", choices=LANGUAGES, default="en")
    args = ap.parse_args()
    client = connect()
    rows = read_statement(args.statement, client)["transactions"]
    cases = find_late_returns(rows)
    if not cases:
        raise SystemExit("No failed payment came back late on this statement.")
    for case in cases:
        print(write_claim(case, rows, args.language, client), "\n")


if __name__ == "__main__":
    main()
