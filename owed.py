"""Find failed payments that the bank returned late. No AI here: every date and amount comes from this code.

The rule is RBI's Digital Payments - Customer Protection Directions, 2026 (RBI/DPSS/2026-27/484) of 24 December 2026:
https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13807
It replaced circular DPSS.CO.PD No.629/02.01.014/2019-20 of 20 September 2019 with the same limits and amounts.
When a cash machine takes the money but gives no cash, or a UPI or card payment to a shop fails, the money must come back
within 5 days of the payment. After that it is 100 rupees for each day of delay, without the customer having to ask.

What this can't know, so the page asks the person before it shows an amount:
- A statement shows that money came back, not why.
- UPI payments to a person have a shorter limit, 1 day. A statement often doesn't say which kind it was, so this uses 5 days.
  The amount can be too low because of that, and one that came back after 2 to 5 days is missed.
- For cash machines, RBI's own questions and answers say calendar days. For UPI and cards it says only that the day of the
  payment is a calendar date. This counts calendar days for all of them.
- IMPS, NACH and wallets have other rules and are left out. So is money that never came back.
"""
import re
from datetime import date

LIMIT, PER_DAY = 5, 100
NEW_RULE_FROM = "2026-12-24"
RULE_LINK = "https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13807"

RETURNED = re.compile(r"\b(REV|REVERSAL|REVERSED|RVSL|REVRSL|RVRSL|AUTOREV|UPIREV|RTN|RET|RETURNED|FAILED|UNSUCCESSFUL)\b", re.I)
WEAK = re.compile(r"\b(RTN|RET|RETURNED|FAILED|UNSUCCESSFUL)\b", re.I)  # people type these in a note too: "item returned"
# Money that came back for another reason. A shop's refund is not a failed payment.
OTHER_REASON = re.compile(r"\b(REFUND|RFND|CASHBACK|CANCEL\w*|CHARGEBACK|ITEMS?|GOODS|INTEREST|CHR?GE?S?|CHARGES?|FEES?|GST|DECLINED?|DEPOSIT\w*|MANDATE|IPO|P2A|NACH|ACH|IMPS|NEFT|RTGS)\b", re.I)
COMPENSATION = re.compile(r"\b(COMPENSATION|COMPN|COMP|PENALTY|TAT)\b", re.I)
KINDS = (("cash", re.compile(r"\b(ATM|ATW|NWD|EAW|NFS|ATL|CWDR|CWDL|CASH WDL|CASH WITHDRAWAL)\b", re.I)), ("payment", re.compile(r"\b(UPI|UPIREV|POS|ECOM)\b", re.I)))


def rule(back: str) -> str:
    """The rule's number for a letter. The new Directions count from the day they were issued."""
    old, new = "DPSS.CO.PD No.629/02.01.014/2019-20", "RBI/DPSS/2026-27/484"
    return new if back >= NEW_RULE_FROM else f"{old} ({new})"


def _plain(text: str) -> str:
    return text.replace("_", " ")  # UPI_REV_652990417716


def _references(text: str) -> set:
    """Numbers with six or more digits, without the zeros in front. A card number with X in it is on every row of the card, so it doesn't count."""
    return {n.lstrip("0") for n in re.findall(r"(?<![\dA-Za-z])\d{6,}(?![\dA-Za-z])", text)} - {""}


def _bare(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", re.sub(r"^\s*(TO|BY) TRANSFER", "", RETURNED.sub("", text), flags=re.I).upper())


def _kind(text: str):
    return next((kind for kind, words in KINDS if words.search(text)), None)


def _failed(text: str) -> bool:
    """Whether the row says that a payment was undone. UPI/CR/.../returned is a friend or a shop sending money back."""
    said = RETURNED.search(text) and not OTHER_REASON.search(text)
    return bool(said) and not (WEAK.search(text) and re.search(r"\bCR\b", text, re.I) and not RETURNED.search(WEAK.sub("", text)))


def find_late_returns(transactions: list) -> list:
    """Payments that came back more than 5 days later: the same amount, and the same reference number or the same text."""
    rows = sorted(((i, {**t, "description": _plain(t["description"])}) for i, t in enumerate(transactions)), key=lambda x: x[1]["date"])
    paid_out = [(i, t) for i, t in rows if t["credit"] > 0 and COMPENSATION.search(t["description"])]
    found, used = [], set()
    for i, back in rows:
        text = back["description"]
        if back["credit"] <= 0 or not _failed(text):
            continue
        shared = lambda t: _references(t["description"]) & _references(text)
        same = [(j, t) for j, t in rows if j not in used and t["debit"] == back["credit"] and t["date"] <= back["date"]
                and _kind(t["description"]) and not OTHER_REASON.search(t["description"])
                # A return that doesn't say what kind it was, such as CASH REV 630412, needs the same number.
                and (shared(t) if _kind(text) is None else _kind(t["description"]) == _kind(text) and (shared(t) or _bare(t["description"]) == _bare(text)))]
        if not same:
            continue
        j, paid = same[-1]  # the latest one, so a doubt makes the amount smaller
        used.add(j)
        days = (date.fromisoformat(back["date"]) - date.fromisoformat(paid["date"])).days
        if days <= LIMIT:
            continue
        owed = (days - LIMIT) * PER_DAY
        already = _compensation(paid_out, paid, text, owed)
        if already:  # the bank paid something by itself
            paid_out.remove(already)
            owed = max(0, owed - already[1]["credit"])
        if owed:
            found.append({"kind": _kind(paid["description"]), "amount": paid["debit"], "paid": paid["date"], "back": back["date"], "days": days,
                          "late": days - LIMIT, "owed": owed, "row": j, "back_row": i})
    return found


def _compensation(credits: list, paid: dict, back: str, owed: int):
    """The bank's own payment for this delay: the same number, or no number and a whole number of days' money. An insurer's compensation is neither."""
    ours, after = _references(paid["description"]) | _references(back), [c for c in credits if c[1]["date"] >= paid["date"]]
    return (next((c for c in after if _references(c[1]["description"]) & ours), None)
            or next((c for c in after if not _references(c[1]["description"]) and c[1]["credit"] % PER_DAY == 0 and c[1]["credit"] <= owed), None))
