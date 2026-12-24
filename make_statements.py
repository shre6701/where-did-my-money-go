"""Make fake bank statements (PDF) and the correct answers for each one (JSON).

    python make_statements.py

10 practice statements to build and tune on, and 20 test statements that are only for the final score.
The bank, the shops and the people are invented. Every page says SAMPLE.
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

HERE = Path(__file__).parent
MONTHS = [(2026, 9), (2026, 10), (2026, 11)]
HOLDERS = ["Asha Verma", "Rohan Pillai", "Meena Joshi", "Imran Shaikh", "Kavya Nair", "Dev Patil"]

# name on the answer key, how it can appear on a statement, usual price
SUBSCRIPTIONS = [
    ("StreamKaro", ["UPI/AUTOPAY/STREAMKARO/{ref}", "ACH D-STREAMKARO MEDIA-{ref}"], 499),
    ("GaanaBox", ["UPI/AUTOPAY/GAANABOX/{ref}", "SI-GAANABOX MUSIC {ref}"], 119),
    ("FitGhar Gym", ["ACH D-FITGHAR GYM-{ref}", "NACH/FITGHAR GYM/{ref}"], 1499),
    ("CloudDabba", ["SI-CLOUDDABBA STORAGE {ref}", "CARD/CLOUDDABBA/{ref}"], 130),
    ("Khabar Plus", ["UPI/AUTOPAY/KHABARPLUS/{ref}", "SI-KHABAR PLUS NEWS {ref}"], 199),
    ("TezNet Broadband", ["ACH D-TEZNET BROADBAND-{ref}", "UPI/AUTOPAY/TEZNET/{ref}"], 799),
    ("PadhoApp", ["UPI/AUTOPAY/PADHOAPP/{ref}", "CARD/PADHOAPP LEARNING/{ref}"], 349),
]
FEES = [("Failed autopay charge", "NACH RTN CHG {ref} INCL GST", 295.0),
        ("Low balance charge", "MIN BAL CHARGES {ref}", 177.0),
        ("SMS charge", "SMS ALERT CHG {ref}", 17.7)]
SHOPS = ["SABZI MANDI", "CHAI POINT 24", "KIRANA KING", "METRO CARD TOPUP", "DAWAI SHOP", "BIRYANI HUB", "PETROL PUMP 7", "KAPDA BAZAAR"]


def build(seed: int) -> dict:
    rng = random.Random(seed)
    ref = lambda: str(rng.randint(10**8, 10**9 - 1))
    rows, subs, fees = [], [], []
    add = lambda d, text, debit=0.0, credit=0.0: rows.append(
        {"date": d.isoformat(), "description": text, "debit": round(debit, 2), "credit": round(credit, 2)})

    # Real subscriptions. Some go up in price, some are cancelled after two months.
    for name, forms, price in rng.sample(SUBSCRIPTIONS, rng.randint(2, 5)):
        day, form = rng.randint(2, 24), rng.choice(forms)
        kind = rng.choices(["same", "price_rise", "cancelled"], [5, 3, 2])[0]
        months = MONTHS[:2] if kind == "cancelled" else MONTHS
        new_price = price + rng.choice([20, 50, 100])
        payments = []
        for i, (y, m) in enumerate(months):
            amount = float(new_price if kind == "price_rise" and i == len(months) - 1 else price)
            d = date(y, m, day) + timedelta(days=rng.randint(0, 2))  # weekends and holidays move it a little
            add(d, form.format(ref=ref()), debit=amount)
            payments.append({"date": d.isoformat(), "amount": amount})
        subs.append({"name": name, "payments": payments, "price_rise": kind == "price_rise",
                     "still_active": kind != "cancelled"})

    # Things that repeat but are NOT subscriptions.
    landlord, salary = rng.choice(["R KULKARNI", "S BANERJEE", "P REDDY"]), rng.choice([48000, 62500, 85000])
    rent, sip = float(rng.choice([12000, 15500, 18000])), float(rng.choice([1000, 2000, 5000]))
    has_sip = rng.random() < 0.6
    for y, m in MONTHS:
        add(date(y, m, 1), f"NEFT CR-NAMUNA SOFTWARE PVT LTD-SALARY {ref()}", credit=float(salary))
        add(date(y, m, rng.randint(3, 6)), f"UPI/{landlord}/HOUSE RENT/{ref()}", debit=rent)
        if has_sip:
            add(date(y, m, 10), f"ACH D-DHAN MUTUAL FUND SIP-{ref()}", debit=sip)

    for _ in range(rng.randint(18, 26)):
        y, m = rng.choice(MONTHS)
        add(date(y, m, rng.randint(1, 28)), f"UPI/{rng.choice(SHOPS)}/{ref()}", debit=float(rng.randint(20, 2400)))
    for name, text, amount in rng.sample(FEES, rng.randint(0, 3)):
        y, m = rng.choice(MONTHS)
        d = date(y, m, rng.randint(5, 28))
        add(d, text.format(ref=ref()), debit=amount)
        fees.append({"name": name, "date": d.isoformat(), "amount": amount})
    if rng.random() < 0.4:  # a refund, so not every line from a shop is spending
        add(date(2026, 11, rng.randint(12, 28)), f"UPI/REFUND/{rng.choice(SHOPS)}/{ref()}", credit=float(rng.randint(100, 900)))

    rows.sort(key=lambda r: r["date"])
    opening = balance = round(rng.uniform(22000, 60000), 2)
    for r in rows:
        balance = round(balance - r["debit"] + r["credit"], 2)
        r["balance"] = balance
    subs.sort(key=lambda s: s["name"])
    fees.sort(key=lambda f: (f["date"], f["name"]))
    return {"holder": rng.choice(HOLDERS), "account": "XXXXXX" + str(rng.randint(1000, 9999)), "opening_balance": opening,
            "transactions": rows, "subscriptions": subs, "fees": fees}


def write_pdf(s: dict, path: Path) -> None:
    styles = getSampleStyleSheet()
    money = lambda v: f"{v:,.2f}" if v else ""
    data = [["Date", "Description", "Withdrawal", "Deposit", "Balance"]]
    data += [[date.fromisoformat(r["date"]).strftime("%d/%m/%Y"), r["description"], money(r["debit"]), money(r["credit"]), f"{r['balance']:,.2f}"]
             for r in s["transactions"]]
    table = Table(data, colWidths=[22 * mm, 88 * mm, 24 * mm, 24 * mm, 26 * mm], repeatRows=1)
    table.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 8), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E6E9EF")), ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                               ("GRID", (0, 0), (-1, -1), 0.3, colors.grey)]))

    def sample_mark(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica-Bold", 9)
        canvas.setFillColor(colors.red)
        canvas.drawCentredString(A4[0] / 2, A4[1] - 9 * mm, "SAMPLE - INVENTED DATA - NOT A REAL BANK STATEMENT")
        canvas.restoreState()

    doc = SimpleDocTemplate(str(path), pagesize=A4, topMargin=16 * mm, bottomMargin=12 * mm, leftMargin=12 * mm, rightMargin=12 * mm,
                            title="Sample statement", invariant=1)
    doc.build([Paragraph("Namuna Bank (sample)", styles["Title"]),
               Paragraph(f"Account holder: {s['holder']} &nbsp;&nbsp; Account: {s['account']}", styles["Normal"]),
               Paragraph(f"Period: 01/09/2026 to 30/11/2026 &nbsp;&nbsp; Opening balance: {s['opening_balance']:,.2f} &nbsp;&nbsp; All amounts in INR", styles["Normal"]),
               Spacer(1, 5 * mm), table], onFirstPage=sample_mark, onLaterPages=sample_mark)


def main():
    for folder, seeds in (("practice", range(1, 11)), ("test", range(101, 121))):
        out = HERE / "data" / folder
        out.mkdir(parents=True, exist_ok=True)
        for n, seed in enumerate(seeds, 1):
            s = build(seed)
            write_pdf(s, out / f"statement_{n:02d}.pdf")
            (out / f"statement_{n:02d}.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
        print(f"{folder}: {len(seeds)} statements")


if __name__ == "__main__":
    main()
