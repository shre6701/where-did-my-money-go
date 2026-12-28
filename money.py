"""Find subscriptions and bank charges in a list of transactions. No AI here: every number comes from this code.

A transaction looks like this:
    {"date": "2026-09-05", "description": "UPI/AUTOPAY/STREAMKARO/123456789", "debit": 499.0, "credit": 0.0, "balance": 21000.0}

The main rule: a subscription is something you gave permission to charge you automatically. Rent to a landlord and money
sent home are the same amount every month too, but you send those yourself, and the bank writes them differently.
"""
import re
from collections import Counter
from datetime import date
from difflib import SequenceMatcher

# A month is 28 to 31 days, a weekend moves a payment by a day or two, and a failed payment is tried again days later.
MONTH_MIN, MONTH_MAX = 20, 40
OVERDUE = 35  # days since the last payment before a subscription counts as stopped

# How banks write a payment that the company takes by itself. SI is a standing instruction on a card.
AUTOMATIC = re.compile(r"AUTOPAY|MANDATE|^(ACH|ACHDR|NACH|ECS|SI|CARD)\b", re.I)
# Also automatic, but saving, borrowing or insurance. Stopping one of those can cost a lot, so they never get a cancel button. Mutual fund payments go through a clearing corporation.
NOT_SUBSCRIPTIONS = re.compile(r"\b(RENT|SALARY|SIP|MUTUAL FUND|MF|CLEARING CORP\w*|EMI|LOANS?|FINANCE|FINANCIAL|FINSERV|HOUSING|CREDIT CARD|BROKING|SECURITIES|BSE|NSE|NPS|APY|RD|CHITS?|CRED|LIC|INSURANCE|ASSURANCE|PREMIUM RECEIPT)\b", re.I)
CHARGE = re.compile(r"\b(CHR?GE?S?|CHARGES?|FEES?|PENALTY|MARKUP|AMC)\b", re.I)
PAID_TO_SOMEONE = re.compile(r"^(UPI|CARD|POS|NEFT|IMPS|RTGS|SI|ACH D(?!EBIT)|ACHDR|NACH/|BBPS|EMI|BIL/|IB BILLPAY|INB|INF/|MMT|CHQ PAID)|\b(SCHOOL|TUITION|COLLEGE|UNIVERSITY|EXAM|HOSTEL|DOCTOR|CLINIC)\b", re.I)

# Words some banks put before the payment method: TO TRANSFER-UPI/DR/..., DEBIT-ACHDr ..., ME DC SI ...
BEFORE = re.compile(r"^(TO TRANSFER|BY TRANSFER|DEBIT|ME DC)[\s-]+(?=UPI|ACH|NACH|SI\b|DEBIT CARD)", re.I)
METHOD = re.compile(r"^(UPI|ACH D|ACHDR|ACH|NACH|ECS|SI|CARD|POS)\b[\s/-]*(AUTOPAY\b[\s/-]*)?", re.I)
CITIES = {"MUMBAI", "DELHI", "GURGAON", "GURUGRAM", "NOIDA", "BANGALORE", "BENGALURU", "CHENNAI", "HYDERABAD", "PUNE", "KOLKATA"}


def _plain(description: str) -> str:
    return BEFORE.sub("", re.sub(r"\s+", " ", description).strip())


def merchant(description: str) -> str:
    """The company's name without the payment method, card number, reference and city.

    "SI 4387XXXXXXXX5072 AKHARPRO SOFTW MUMBAI" -> "AKHARPRO SOFTW". Short numbers stay, as in PETROL PUMP 7."""
    text = _plain(description).upper()
    if found := re.match(r"UPI ?/ ?[DC]R ?/ ?\d+ ?/([^/]+)", text):  # UPI/DR/reference/name/bank/address/note
        text = "UPI-" + found[1].replace("-", " ")
    if text.startswith("UPI-"):  # UPI-name-address-bank code-reference-note
        text = "UPI-" + text.split("-")[1]
    words = [w for w in re.split(r"[\s/-]+", METHOD.sub("", text)) if w and sum(c.isdigit() for c in w) < 3 and "XXXX" not in w]
    if len(words) > 1 and words[:2] == ["TP", "ACH"]:
        words = words[2:] or words
    while len(words) > 1 and words[-1] in CITIES | {"SI"}:
        words.pop()
    return " ".join(words)


def is_charge(transaction: dict) -> bool:
    text = _plain(transaction["description"])
    return transaction["debit"] > 0 and bool(CHARGE.search(text)) and not PAID_TO_SOMEONE.search(text)


def _alike(a: str, b: str) -> bool:
    """NETRATV PREMIUM and NETRA TV: the first seven letters match, or all but one do."""
    a, b = a.replace(" ", ""), b.replace(" ", "")
    n = min(len(a), len(b), 7)
    return n >= 4 and SequenceMatcher(None, a[:n], b[:n], autojunk=False).ratio() >= 0.8


def is_automatic(description: str) -> bool:
    text = _plain(description)  # spaces are ignored inside words, because a narrow column can break one: MAN DATE
    return bool(AUTOMATIC.search(text) or AUTOMATIC.search(text.replace(" ", ""))) and not NOT_SUBSCRIPTIONS.search(text)


def _follow(transactions: list) -> list:
    """Follow each company from month to month. A payment joins the company with a matching name whose last payment was
    about a month earlier, even if the bank spelled the name differently. Otherwise it starts a new one."""
    known = {(merchant(t["description"]), t["debit"]) for t in transactions if t["debit"] > 0 and is_automatic(t["description"])}
    companies = []
    for i, t in sorted(enumerate(transactions), key=lambda x: x[1]["date"]):
        name, amount = merchant(t["description"]), t["debit"]
        if amount <= 0 or is_charge(t) or NOT_SUBSCRIPTIONS.search(t["description"]):
            continue
        # A misread word can hide that a payment is automatic. The same amount to the same company settles it.
        if not is_automatic(t["description"]) and not any(amount == a and _alike(name, n) for n, a in known):
            continue
        payment = {"date": t["date"], "amount": amount, "row": i, "name": name}
        gap = lambda c: (date.fromisoformat(t["date"]) - date.fromisoformat(c[-1]["date"])).days
        fits = [c for c in companies if MONTH_MIN <= gap(c) <= MONTH_MAX and any(_alike(name, p["name"]) for p in c)]
        if fits:
            max(fits, key=lambda c: (any(p["name"] == name for p in c), c[-1]["amount"] == amount, -abs(gap(c) - 30))).append(payment)
        else:
            companies.append([payment])
    # Someone charged every week leaves several of these. That is not a monthly subscription.
    crowd = Counter(c[0]["name"] for c in companies)
    return [c for c in companies if crowd[c[0]["name"]] <= 2]


def find_subscriptions(transactions: list) -> list:
    """Automatic payments that repeat about once a month at a steady price.

    A price may change once, and one price must be seen twice."""
    if not transactions:
        return []
    last_day = max(date.fromisoformat(t["date"]) for t in transactions)
    found = []
    for payments in _follow(transactions):
        prices = [p["amount"] for p in payments]
        price_changes = sum(a != b for a, b in zip(prices, prices[1:]))
        if len(payments) < 2 or price_changes > 1 or len(set(prices)) == len(prices):
            continue
        names = Counter(p["name"] for p in payments)
        found.append({"merchant": max(names, key=lambda n: (names[n], len(n))),
                      "payments": [{k: p[k] for k in ("date", "amount", "row")} for p in payments],
                      "price_rise": prices[-1] > prices[0],
                      "still_active": (last_day - date.fromisoformat(payments[-1]["date"])).days <= OVERDUE})
    return found


def find_fees(transactions: list) -> list:
    """Money the bank took for itself, such as a charge for a failed autopay."""
    return [{"date": t["date"], "amount": t["debit"], "description": t["description"]} for t in transactions if is_charge(t)]
