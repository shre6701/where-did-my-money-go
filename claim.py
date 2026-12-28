"""Write a letter that asks the bank to pay for returning money late, with Sarvam 105B.

    python claim.py data/owed_practice/statement_01.pdf --language ta

Python writes the first two sentences: what was taken, when, and when it came back. The AI used to write those too, and once it
swapped the two dates in Odia. Now 105B only writes the request that follows. It never sees an amount or the rule's number: it
leaves gaps, and this code fills them. The letter asks the bank to check. It doesn't accuse it of anything. Gemma 4, from Sarvam's Token Factory, then reads the letter as a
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
from owed import LIMIT, find_late_returns, rule
from phrases import PHRASES

log = logging.getLogger("uvicorn.error")
GAPS = ("{owed}", "{rule}")
FAILED = {"cash": "the cash machine (ATM) gave no cash", "payment": "the payment to a shop failed"}
PROMPT = """You are finishing a short, polite letter in {language} from a customer to their bank. The letter already gives the amount and the dates, so do not mention or guess any date or how long it took. Write the rest, in this order:
1. Say that {failed}.
2. Ask the bank to check this transaction.
3. Ask the bank to credit any compensation that is due under RBI circular {{rule}}, and say that it is {{owed}} by the writer's calculation.
4. Ask for a reply in writing.

Rules:
- One sentence for each point, four in all. Say nothing twice.
- Use the exact texts {{rule}} and {{owed}} once each.
- Do not write any digits, names, account numbers, phone numbers or email addresses, and do not leave other gaps.
- Ask, don't accuse. Do not threaten, and do not say the bank broke the law.
- Do not show whether the writer is a man or a woman.
- Write as the customer, in everyday {language}{script}. Every word is in {language}, apart from RBI, ATM, UPI and circular.
- No greeting, no sign-off, no name. Reply with the four sentences only."""


CLUMSY = re.compile(r"calculat\w*[^.]*calculat|ਚਾਹੁੰਦਾ|ਚਾਹੁੰਦੀ|ਕਰਦਾ ਹਾਂ|ਕਰਦੀ ਹਾਂ", re.I)  # said twice, or Punjabi that says whether the writer is a man or a woman
ENGLISH = {"rbi", "atm", "upi", "circular", "payment", "bank"}  # the only English words a letter in another language may hold


def stray_english(text: str, language: str) -> bool:
    for gap in GAPS:
        text = text.replace(gap, "")
    return language != "en" and any(w.lower() not in ENGLISH for w in re.findall(r"[A-Za-z]+", text))


REVIEW = """This is the end of a letter from a customer to their bank. It should be in {language}. The part before it gives the amount and the dates. The words in curly brackets are gaps that a program fills in later, so ignore them.

{letter}

Say NO if any of these is true:
- a sentence is broken, unfinished, repeats itself or makes no sense
- it speaks about the customer as someone else, instead of in the first person
- it threatens the bank or says the bank broke the law
- it gives a date or says how long something took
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


def facts(case: dict, language: str) -> str:
    """What was taken, when it came back, and the limit: the first two sentences of the spoken answer."""
    words = PHRASES[language]
    said = words["owed"].format(amount=rupees(case["amount"]), paid=day(case["paid"], words), back=day(case["back"], words), days=case["days"], limit=LIMIT, owed="")
    return " ".join(re.split(r"(?<=[.।]) ", said)[:2]).replace("your account", "my account")


def fill(text: str, case: dict, transactions: list, language: str) -> str:
    for gap, value in zip(GAPS, (rupees(case["owed"]), rule(case["back"]))):
        text = text.replace(gap, value)
    line = lambda i, sign: f"{transactions[i]['date']}  {transactions[i]['description']}  {sign}{rupees(case['amount'])}"
    return f"{facts(case, language)} {text}\n\n{line(case['row'], '-')}\n{line(case['back_row'], '+')}"  # as printed, so the bank can find them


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
    for case in cases:  # a statement can't say why money came back, so ask first
        what = "the cash machine gave no cash" if case["kind"] == "cash" else "this payment to a shop failed, and it was not a refund"
        if input(f"{rupees(case['amount'])} left on {case['paid']} and came back on {case['back']}. Is it true that {what}? (yes/no) ").strip().lower() not in ("y", "yes"):
            continue
        print(write_claim(case, rows, args.language, client), "\n")


if __name__ == "__main__":
    main()
