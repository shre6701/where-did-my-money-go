"""Write a letter that asks the bank to pay for returning money late, with Sarvam 105B.

    python claim.py data/owed_practice/statement_01.pdf --language ta

105B writes the wording but never sees an amount, a date or the rule's number. It leaves gaps, and this code fills them. The
letter asks the bank to check. It doesn't accuse it of anything. Gemma 4, from Sarvam's Token Factory, then reads the letter as a
second pair of eyes. If it finds a problem, 105B writes another one. Nothing is sent: the person reads it and sends it.
"""
import argparse
import logging
import re
import sys
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

from answers import day, rupees
from cancel import usable
from languages import LANGUAGES
from owed import RULE, find_late_returns
from phrases import PHRASES

log = logging.getLogger("uvicorn.error")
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


REVIEW = """A customer wants to send this letter to their bank. It should be in {language}. The words in curly brackets are gaps that a program fills in later, so ignore them.

{letter}

Say NO if any of these is true:
- a sentence is broken, unfinished, repeats itself or makes no sense
- it speaks about the customer as someone else, instead of in the first person
- it threatens the bank or says the bank broke the law
- it doesn't ask the bank to check the transaction, to credit the compensation and to reply in writing

Otherwise say OK. Small matters of style are not a reason for NO. Reply with OK, or with NO and the reason in one short sentence."""


def second_reader(letter: str, language: str, client) -> tuple:
    """(fine to show, what the reader said). If the reader can't be reached, the letter still goes to the person, who reads it too."""
    try:
        reply = client.chat.completions_v2(model="gemma4", messages=[{"role": "user", "content": REVIEW.format(language=LANGUAGES[language]["name"], letter=letter)}], max_tokens=200, temperature=0)
        said = (reply.choices[0].message.content or "").strip()
    except Exception as e:
        return True, type(e).__name__
    return not re.match(r"\W*NO\b", said, re.I), said


def one_draft(prompt: str, language: str, client) -> tuple:
    """(letter with its gaps, or None if it broke a rule, whether the second reader liked it)"""
    reply = client.chat.completions_v2(model="sarvam-105b", messages=[{"role": "user", "content": prompt}], reasoning_effort="low", max_tokens=8000)
    text = (reply.choices[0].message.content or "").strip()
    if not usable(text, language, GAPS) or stray_english(text, language) or CLUMSY.search(text):
        return None, False
    fine, said = second_reader(text, language, client)
    log.info("second reader, %s: %s", language, said)
    return text, fine


def draft(prompt: str, language: str, client) -> str:
    """Two drafts at a time, because one can take a minute. The first good one wins. Six drafts at most."""
    spare, error = None, None
    pool = ThreadPoolExecutor(2)
    waiting, started = {pool.submit(one_draft, prompt, language, client) for _ in range(2)}, 2
    try:
        while waiting:
            done, waiting = wait(waiting, return_when=FIRST_COMPLETED)
            for d in done:
                try:
                    text, fine = d.result()
                except Exception as e:
                    text, fine, error = None, False, e
                if fine or (text and spare):  # after two doubtful ones, don't keep the person waiting: both passed every check in this code
                    return text
                spare = spare or text
                if started < 6:
                    waiting.add(pool.submit(one_draft, prompt, language, client))
                    started += 1
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    if spare:
        return spare
    raise RuntimeError("105B didn't write a usable letter in six tries") from error


def fill(text: str, case: dict, transactions: list, language: str) -> str:
    words = PHRASES[language]
    for gap, value in zip(GAPS, (rupees(case["amount"]), day(case["paid"], words), day(case["back"], words), rupees(case["owed"]), RULE)):
        text = text.replace(gap, value)
    line = lambda i, sign: f"{transactions[i]['date']}  {transactions[i]['description']}  {sign}{rupees(case['amount'])}"
    return f"{text}\n\n{line(case['row'], '-')}\n{line(case['back_row'], '+')}"  # as printed, so the bank can find them


def write_claim(case: dict, transactions: list, language: str, client) -> str:
    """case: one item from owed.find_late_returns"""
    prompt = PROMPT.format(language=LANGUAGES[language]["name"], failed=FAILED[case["kind"]], script="" if language == "en" else ", in its own alphabet")
    return fill(draft(prompt, language, client), case, transactions, language)


def main():
    from read_statement import read_statement
    from voice import connect
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("statement")
    ap.add_argument("--language", choices=LANGUAGES, default="en")
    args = ap.parse_args()
    logging.basicConfig(format="(%(message)s)")
    log.setLevel(logging.INFO)  # shows what the second reader said
    client = connect()
    rows = read_statement(args.statement, client)["transactions"]
    cases = find_late_returns(rows)
    if not cases:
        raise SystemExit("No failed payment came back late on this statement.")
    for case in cases:
        print(write_claim(case, rows, args.language, client), "\n")


if __name__ == "__main__":
    main()
