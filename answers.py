"""Turn the results of money.py into a short answer. No AI: every amount is copied from the results.

The wording for each language is in phrases.py."""
from datetime import date

from check_voice import indian
from money import find_fees, find_subscriptions
from owed import LIMIT, find_late_returns
from phrases import PHRASES

KINDS = {"RTN": 0, "RETURN": 0, "MIN BAL": 1, "AMB": 1, "DEBIT CARD": 2, "SMS": 3, "ALERT": 3}  # how a charge is written -> its place in "kinds"
MOST_SPOKEN = 4  # longer lists are hard to follow by ear


def rupees(amount: float) -> str:
    return "₹" + indian(amount)


def day(iso: str, words: dict) -> str:
    d = date.fromisoformat(iso)
    return words["day"].format(d=d.day, m=words["months"].split()[d.month - 1])


def spoken_name(merchant: str) -> str:
    return merchant.title()


def join(parts: list, words: dict) -> str:
    extra = len(parts) - MOST_SPOKEN
    if extra > 0:
        parts = parts[:MOST_SPOKEN] + [words["more"].format(n=extra)]
    return ", ".join(parts[:-1]) + words["and_"] + parts[-1] if len(parts) > 1 else "".join(parts)


def answer(topic: str, transactions: list, language: str = "en", only: int = None, said_no=()) -> str:
    """only: the row of the one failed payment to speak about. said_no: rows of payments the person said did not fail."""
    words, subs = PHRASES[language], find_subscriptions(transactions)
    first, last = (lambda s: s["payments"][0]["amount"]), (lambda s: s["payments"][-1]["amount"])
    active = sorted((s for s in subs if s["still_active"]), key=last, reverse=True)

    if topic == "subscriptions":
        items = join([f"{spoken_name(s['merchant'])} {rupees(last(s))}" for s in active], words)
        return words["subs"].format(n=len(active), s="s" * (len(active) > 1), total=rupees(sum(map(last, active))), items=items) if active else words["no_subs"]
    if topic == "price_rises":
        rises = [words["rise"].format(name=spoken_name(s["merchant"]), a=rupees(first(s)), b=rupees(last(s))) for s in active if s["price_rise"]]
        return " ".join(rises[:MOST_SPOKEN]) or words["no_rise"]
    if topic == "stopped":
        gone = [words["gone"].format(name=spoken_name(s["merchant"]), day=day(s["payments"][-1]["date"], words)) for s in subs if not s["still_active"]]
        return " ".join(gone[:MOST_SPOKEN]) or words["no_gone"]
    if topic == "charges":
        fees = find_fees(transactions)
        kind = lambda f: words["kinds"][next((n for code, n in KINDS.items() if code in f["description"].upper()), 4)]
        items = join([words["fee"].format(amount=rupees(f["amount"]), kind=kind(f), day=day(f["date"], words)) for f in fees], words)
        return words["fees"].format(total=rupees(sum(f["amount"] for f in fees)), items=items) if fees else words["no_fees"]
    if topic == "owed":
        cases = [c for c in find_late_returns(transactions) if c["row"] not in said_no and only in (None, c["row"])]
        late = [words["owed"].format(amount=rupees(c["amount"]), paid=day(c["paid"], words), back=day(c["back"], words), days=c["days"], limit=LIMIT, owed=rupees(c["owed"]))
                for c in cases[:2]]
        if len(cases) > 2:
            late.append(words["more"].format(n=len(cases) - 2) + ("।" if late[0].endswith("।") else "."))
        return " ".join(late) or words["no_owed"]
    return words["other"]
