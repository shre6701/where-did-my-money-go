"""Find failed payments that the bank returned late. No AI here: every date and amount comes from this code.

The rule is RBI circular DPSS.CO.PD No.629/02.01.014/2019-20 of 20 September 2019:
https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=11693&Mode=0
When a cash machine takes the money but gives no cash, or a UPI or card payment to a shop fails, the bank must return the
money within 5 days of the payment. After that it must pay 100 rupees for each day of delay, without being asked.

What this can't know, so the page asks the person before it shows an amount:
- A statement shows that money came back, not why.
- UPI payments to a person have a shorter limit, 1 day. A statement doesn't say which kind it was, so this uses 5 days for
  all of them. The amount can be too low because of that.
- The rule doesn't say whether the 5 days are calendar days or working days. This counts calendar days, so a bank that
  counts working days would come to a smaller amount.
- IMPS, NACH and wallets have other rules and are left out. So is money that never came back.
"""
import re
from datetime import date

LIMIT, PER_DAY = 5, 100
RULE = "DPSS.CO.PD No.629/02.01.014/2019-20"
RULE_LINK = "https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=11693&Mode=0"

RETURNED = re.compile(r"\b(REV|REVERSAL|REVERSED|RVSL|REVRSL|AUTOREV|RETURNED|FAILED|UNSUCCESSFUL)\b", re.I)
# Money that came back for another reason. A shop's refund is not a failed payment.
OTHER_REASON = re.compile(r"\b(REFUND|RFND|CASHBACK|CANCEL\w*|INTEREST|CHR?GE?S?|CHARGES?|NACH|ACH|IMPS|NEFT|RTGS)\b", re.I)
COMPENSATION = re.compile(r"\b(COMPENSATION|COMPN|TAT COMP)\b", re.I)
KINDS = (("cash", re.compile(r"\b(ATM|ATW|NWD|EAW|CASH WDL)\b", re.I)), ("payment", re.compile(r"\b(UPI|POS|ECOM)\b", re.I)))


def _references(text: str) -> set:
    """Numbers with six or more digits. A card number with X in it is on every row of the card, so it doesn't count."""
    return set(re.findall(r"(?<![\dA-Za-z])\d{6,}(?![\dA-Za-z])", text))


def _bare(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", re.sub(r"^\s*(TO|BY) TRANSFER", "", RETURNED.sub("", text), flags=re.I).upper())


def _kind(text: str):
    return next((kind for kind, words in KINDS if words.search(text)), None)


def find_late_returns(transactions: list) -> list:
    """Payments that came back more than 5 days later: the same amount, and the same reference number or the same text."""
    rows = sorted(enumerate(transactions), key=lambda x: x[1]["date"])
    paid_out = [(i, t) for i, t in rows if t["credit"] > 0 and COMPENSATION.search(t["description"])]
    found, used = [], set()
    for i, back in rows:
        text = back["description"]
        if back["credit"] <= 0 or not RETURNED.search(text) or OTHER_REASON.search(text) or COMPENSATION.search(text) or not _kind(text):
            continue
        same = [(j, t) for j, t in rows if j not in used and t["debit"] == back["credit"] and t["date"] <= back["date"]
                and _kind(t["description"]) == _kind(text)
                and (_references(t["description"]) & _references(text) or _bare(t["description"]) == _bare(text))]
        if not same:
            continue
        j, paid = same[-1]  # the latest one, so a doubt makes the amount smaller
        used.add(j)
        days = (date.fromisoformat(back["date"]) - date.fromisoformat(paid["date"])).days
        if days <= LIMIT:
            continue
        owed = (days - LIMIT) * PER_DAY
        already = next(((k, t) for k, t in paid_out if t["date"] >= back["date"]), None)
        if already:  # the bank paid something by itself
            paid_out.remove(already)
            owed = max(0, owed - already[1]["credit"])
        if owed:
            found.append({"kind": _kind(text), "amount": paid["debit"], "paid": paid["date"], "back": back["date"], "days": days,
                          "late": days - LIMIT, "owed": owed, "row": j, "back_row": i})
    return found
