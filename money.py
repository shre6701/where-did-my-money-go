"""Find subscriptions and bank charges in a list of transactions. No AI here: every number comes from this code.

A transaction looks like this:
    {"date": "2026-09-05", "description": "UPI/AUTOPAY/STREAMKARO/123456789", "debit": 499.0, "credit": 0.0, "balance": 21000.0}
"""
import re
from collections import defaultdict
from datetime import date

# Months have 28 to 31 days, and a weekend or holiday can move a payment by a few days either way.
MONTH_MIN, MONTH_MAX = 25, 35

NOT_SUBSCRIPTIONS = re.compile(r"\b(RENT|SALARY|SIP|MUTUAL FUND|EMI|LOAN)\b", re.I)
CHARGE = re.compile(r"\b(CHG|CHGS|CHARGE|CHARGES|PENALTY)\b", re.I)
PAID_TO_SOMEONE = re.compile(r"^(UPI|CARD|NEFT|IMPS|RTGS)\b", re.I)


def merchant(description: str) -> str:
    """The same shop gives the same text every month: the long reference number is removed.

    Short numbers stay, because they can be part of a name, like PETROL PUMP 7."""
    text = re.sub(r"\d{6,}", " ", description)
    return re.sub(r"\s+", " ", text).strip(" /-").upper()


def is_charge(transaction: dict) -> bool:
    text = transaction["description"]
    return transaction["debit"] > 0 and bool(CHARGE.search(text)) and not PAID_TO_SOMEONE.search(text)


def find_subscriptions(transactions: list) -> list:
    """Payments that repeat about once a month to the same company, at a steady price.

    A price may change once, and one price must be seen twice. Shopping changes every time, so it fails this.
    A subscription is still active if its next payment isn't overdue on the last day of the statement."""
    if not transactions:
        return []
    last_day = max(date.fromisoformat(t["date"]) for t in transactions)
    by_merchant = defaultdict(list)
    for t in transactions:
        if t["debit"] > 0 and not is_charge(t) and not NOT_SUBSCRIPTIONS.search(t["description"]):
            by_merchant[merchant(t["description"])].append(t)

    found = []
    for name, payments in by_merchant.items():
        payments.sort(key=lambda t: t["date"])
        days = [date.fromisoformat(t["date"]) for t in payments]
        prices = [t["debit"] for t in payments]
        monthly = all(MONTH_MIN <= (b - a).days <= MONTH_MAX for a, b in zip(days, days[1:]))
        price_changes = sum(a != b for a, b in zip(prices, prices[1:]))
        if len(payments) < 2 or not monthly or price_changes > 1 or len(set(prices)) == len(prices):
            continue
        found.append({"merchant": name,
                      "payments": [{"date": t["date"], "amount": t["debit"]} for t in payments],
                      "price_rise": prices[-1] > prices[0],
                      "still_active": (last_day - days[-1]).days <= MONTH_MAX})
    return found


def find_fees(transactions: list) -> list:
    """Money the bank took for itself, such as a charge for a failed autopay."""
    return [{"date": t["date"], "amount": t["debit"], "description": t["description"]} for t in transactions if is_charge(t)]
