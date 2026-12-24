"""Turn the results of money.py into a short answer in English or Hindi. No AI: every amount is copied from the results."""
import re
from datetime import date

from check_voice import indian
from money import find_fees, find_subscriptions

MONTHS = {
    "en": "January February March April May June July August September October November December".split(),
    "hi": "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split(),
}
CHARGES = [("RTN", "a failed autopay", "autopay फेल होने"), ("MIN BAL", "a low balance", "कम balance"), ("SMS", "SMS alerts", "SMS alerts")]
MOST_SPOKEN = 4  # longer lists are hard to follow by ear


def rupees(amount: float) -> str:
    return "₹" + indian(amount)


def day(iso: str, language: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[language][d.month - 1]}"


def spoken_name(merchant: str) -> str:
    """ACH D-FITGHAR GYM -> Fitghar Gym"""
    return re.sub(r"^(UPI/AUTOPAY/|UPI/|ACH D-|ACH/|NACH/|SI-|CARD/)", "", merchant).title()


def spoken_charge(description: str, language: str) -> str:
    for code, english, hindi in CHARGES:
        if code in description.upper():
            return english if language == "en" else hindi
    return "another charge" if language == "en" else "दूसरे charge"


def join(parts: list, language: str) -> str:
    extra = len(parts) - MOST_SPOKEN
    if extra > 0:
        parts = parts[:MOST_SPOKEN] + [f"{extra} more" if language == "en" else f"{extra} और"]
    if len(parts) < 2:
        return "".join(parts)
    return ", ".join(parts[:-1]) + (" and " if language == "en" else " और ") + parts[-1]


def answer(topic: str, transactions: list, language: str = "en") -> str:
    en = language == "en"
    subs = find_subscriptions(transactions)
    price = lambda s: s["payments"][-1]["amount"]
    active = sorted((s for s in subs if s["still_active"]), key=price, reverse=True)

    if topic == "subscriptions":
        if not active:
            return "I found no active subscriptions." if en else "मुझे कोई चालू subscription नहीं मिला।"
        items = join([f"{spoken_name(s['merchant'])} {rupees(price(s))}" for s in active], language)
        total = rupees(sum(price(s) for s in active))
        if en:
            return f"You pay for {len(active)} subscription{'s' * (len(active) > 1)}, {total} a month: {items}."
        return f"आप {len(active)} subscription के लिए हर महीने {total} देते हैं: {items}।"

    if topic == "price_rises":
        rises = [s for s in active if s["price_rise"]]
        if not rises:
            return "None of your subscriptions got more expensive." if en else "आपका कोई subscription महंगा नहीं हुआ।"
        if en:
            return " ".join(f"{spoken_name(s['merchant'])} went up from {rupees(s['payments'][0]['amount'])} to {rupees(price(s))}." for s in rises[:MOST_SPOKEN])
        return " ".join(f"{spoken_name(s['merchant'])} {rupees(s['payments'][0]['amount'])} से बढ़कर {rupees(price(s))} हो गया।" for s in rises[:MOST_SPOKEN])

    if topic == "stopped":
        gone = [s for s in subs if not s["still_active"]]
        if not gone:
            return "No subscription has stopped charging you." if en else "कोई subscription बंद नहीं हुआ है।"
        if en:
            return " ".join(f"{spoken_name(s['merchant'])} last charged you on {day(s['payments'][-1]['date'], 'en')}, so it looks cancelled." for s in gone[:MOST_SPOKEN])
        return " ".join(f"{spoken_name(s['merchant'])} ने आख़िरी बार {day(s['payments'][-1]['date'], 'hi')} को पैसे लिए थे, इसलिए यह बंद लगता है।" for s in gone[:MOST_SPOKEN])

    if topic == "charges":
        fees = find_fees(transactions)
        if not fees:
            return "The bank took no charges." if en else "बैंक ने कोई charge नहीं लिया।"
        total = rupees(sum(f["amount"] for f in fees))
        if en:
            items = join([f"{rupees(f['amount'])} for {spoken_charge(f['description'], 'en')} on {day(f['date'], 'en')}" for f in fees], "en")
            return f"The bank took {total} in charges: {items}."
        items = join([f"{day(f['date'], 'hi')} को {spoken_charge(f['description'], 'hi')} के {rupees(f['amount'])}" for f in fees], "hi")
        return f"बैंक ने कुल {total} के charge लिए: {items}।"

    return ("I can tell you about your subscriptions, price rises, cancelled subscriptions and bank charges. Which one?" if en
            else "मैं आपके subscription, बढ़ी हुई कीमत, बंद subscription और बैंक charge के बारे में बता सकती हूँ। आप क्या जानना चाहेंगे?")
