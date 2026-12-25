"""Make the messy statements: other bank layouts, scans, phone photos, shortened names and look-alike payments.

    pip install pypdfium2 pillow numpy
    python make_messy.py

9 to practise on and 9 kept back for the final score. Each set has every layout as a clean PDF, a scan and a photo.
They were written to break the app, before it was changed to cope with them. Everything in them is invented.
"""
import io
import json
import random
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pypdfium2
from PIL import Image, ImageFilter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

HERE = Path(__file__).parent
MONTHS = [(2026, 8), (2026, 9), (2026, 10), (2026, 11)]
LAYOUTS, LOOKS = ("seven_columns", "one_amount", "newest_first"), ("clean", "scan", "photo")

# full name, the ways a bank cuts it, UPI address, usual price
SUBSCRIPTIONS = [
    ("NetraTV Premium", ["NETRATV PREMIUM", "NETRATV PREM", "NETRA TV"], "netratv.pay@namuna", 299),
    ("SangeetGo", ["SANGEETGO", "SANGEETGO MUSIC", "SANGEET GO"], "sangeetgo@namuna", 99),
    ("YogaNest Studio", ["YOGANEST STUDIO", "YOGANEST ST", "YOGA NEST"], "yoganest@namuna", 1250),
    ("AkharPro", ["AKHARPRO SOFTWARE", "AKHARPRO SOFTW", "AKHARPRO"], "akharpro@namuna", 420),
    ("KhelZone", ["KHELZONE SPORTS", "KHELZONE SPO", "KHELZONE"], "khelzone@namuna", 649),
    ("BoxDabba Storage", ["BOXDABBA STORAGE", "BOXDABBA STOR", "BOXDABBA"], "boxdabba@namuna", 75),
    ("PocketVakil", ["POCKETVAKIL LEGAL", "POCKETVAKIL LE", "POCKETVAKIL"], "pocketvakil@namuna", 199),
    ("TezNet Broadband", ["TEZNET BROADBAND", "TEZNET BROADB", "TEZNET"], "teznet@namuna", 899),
]
SHOPS = ["SHREE GENERAL STORES", "ANNAPURNA MESS", "CITY MEDICOS", "RAILWAY TICKETS", "FRESH BASKET", "AUTO 4 U", "HOTEL SAGAR 21", "BOOK CORNER"]
FEES = [("Failed autopay charge", "ECS RTN CHRGS {ref} INCL GST", 590.0), ("Low balance charge", "AMB CHRG INCL GST {mon}", 354.0),
        ("Debit card fee", "DEBIT CARD ANNUAL FEE {ref}", 295.0), ("SMS charge", "SMS CHGS {mon}", 17.7), ("Failed autopay charge", "NACH RTN CHG {ref}", 295.0)]


def build(seed: int) -> dict:
    rng = random.Random(seed)
    digits = lambda n: "".join(rng.choice("0123456789") for _ in range(n))
    code = lambda: "".join(rng.choice("ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(3)) + digits(1) + rng.choice("ABCDEFGHJK") + digits(9)
    rows, subs, fees = [], [], []
    add = lambda d, text, debit=0.0, credit=0.0: rows.append({"date": d.isoformat(), "description": text, "debit": round(debit, 2), "credit": round(credit, 2)})
    upi = lambda name, address, note: f"UPI-{name}-{address}-NMNA0{digits(6)}-{digits(12)}-{note}"

    for name, short, address, price in rng.sample(SUBSCRIPTIONS, rng.randint(2, 5)):
        way, day = rng.choice(["upi", "ach", "card"]), rng.randint(3, 22)
        renamed, late = rng.random() < 0.35, rng.random() < 0.2
        kind = rng.choices(["same", "price_rise", "cancelled"], [5, 3, 2])[0]
        months, usual = (MONTHS[:2] if kind == "cancelled" else MONTHS), short[rng.randint(0, 1)]
        rise_at, new_price = rng.randint(1, 3), price + rng.choice([20, 30, 50, 100])
        payments = []
        for i, (y, m) in enumerate(months):
            amount = float(new_price if kind == "price_rise" and i >= rise_at else price)
            d = date(y, m, day) + timedelta(days=rng.randint(0, 2) + (5 if late and i == 1 else 0))
            shown = short[(i + 1) % 3] if renamed and i else usual
            text = {"upi": upi(shown, address, "MANDATE EXECUTE"), "ach": f"ACH D- {shown}-{code()}", "card": f"SI 4387XXXXXXXX{digits(4)} {shown} MUMBAI"}[way]
            add(d, text, debit=amount)
            payments.append({"date": d.isoformat(), "amount": amount})
        subs.append({"name": name, "payments": payments, "price_rise": kind == "price_rise", "still_active": kind != "cancelled"})

    # Look-alikes: the same amount every month, but nobody would call them subscriptions.
    landlord, relative = rng.choice(["R KULKARNI", "FARHAN QURESHI", "P REDDY"]), rng.choice(["SUNITA JOSHI", "ASHOK KUMAR"])
    rent, home, fund, loan = (float(rng.choice(x)) for x in ([9000, 14500, 21000], [3000, 5000], [1500, 2500], [4120, 7385]))
    has = {k: rng.random() < p for k, p in (("relative", .6), ("fund", .6), ("loan", .5), ("power", .7))}
    first = lambda name: name.split()[0].lower() + digits(2) + "@namuna"
    landlord_upi, relative_upi, loan_no, salary = first(landlord), first(relative), digits(8), float(rng.choice([54000, 71000, 93500]))
    for y, m in MONTHS:
        add(date(y, m, 1), f"NEFT CR-NMNA0000001-NAMUNA TECH SOLUTIONS-SAL {date(y, m, 1):%b%y}-{code()}".upper(), credit=salary)
        add(date(y, m, rng.randint(2, 5)), upi(landlord, landlord_upi, "UPI"), debit=rent)
        if has["relative"]:
            add(date(y, m, rng.randint(6, 8)), upi(relative, relative_upi, "HOME"), debit=home)
        if has["fund"]:
            add(date(y, m, 10), f"ACH D- NAMUNA CLEARING CORP-{code()}", debit=fund)
        if has["loan"]:
            add(date(y, m, 5), f"EMI {loan_no} CHQ S{loan_no} {date(y, m, 5):%m%y}{digits(6)}", debit=loan)
        if has["power"]:
            add(date(y, m, rng.randint(12, 16)), f"BBPS-BIJLI BOARD-{digits(10)}", debit=float(rng.randint(600, 2900)))
    if rng.random() < .5:  # paid once a year, so it is not monthly spending
        add(date(2026, rng.randint(9, 11), rng.randint(3, 27)), f"SI 4387XXXXXXXX{digits(4)} PATRIKA ANNUAL PLAN DELHI", debit=1499.0)

    for _ in range(rng.randint(20, 30)):
        y, m = rng.choice(MONTHS)
        shop = rng.choice(SHOPS)
        add(date(y, m, rng.randint(1, 28)), rng.choice([upi(shop, shop.split()[0].lower() + "@namuna", "UPI"), f"POS 4387XXXXXXXX{digits(4)} {shop}"]), debit=float(rng.randint(15, 3200)))
    for name, text, amount in rng.sample(FEES, rng.randint(1, 3)):
        y, m = rng.choice(MONTHS)
        d = date(y, m, rng.randint(5, 28))
        add(d, text.format(ref=digits(10), mon=f"{d:%b-%y}".upper()), debit=amount)
        fees.append({"name": name, "date": d.isoformat(), "amount": amount})

    rows.sort(key=lambda r: r["date"])
    opening = balance = round(rng.uniform(60000, 120000), 2)
    for r in rows:
        balance = round(balance - r["debit"] + r["credit"], 2)
        r["balance"] = balance
    return {"holder": rng.choice(["Nisha Rao", "Arjun Mehta", "Fatima Khan", "Vikram Das"]), "account": "XXXXXXXX" + digits(4), "opening_balance": opening,
            "transactions": rows, "subscriptions": sorted(subs, key=lambda s: s["name"]), "fees": sorted(fees, key=lambda f: (f["date"], f["name"]))}


def clean_pdf(s: dict, layout: str) -> bytes:
    styles, money = getSampleStyleSheet(), lambda v: f"{v:,.2f}" if v else ""
    small = ParagraphStyle("small", fontName="Helvetica", fontSize=7, leading=8.4, wordWrap="CJK")
    d = lambda r, form: date.fromisoformat(r["date"]).strftime(form)
    rows, text = s["transactions"], lambda r: Paragraph(r["description"], small)
    lines = [("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.black)]
    if layout == "seven_columns":
        bank, head, widths = "Namuna Sahakari Bank (sample)", ["Txn Dt", "Narration", "Value Dt", "Withdrawal Amt.", "Deposit Amt.", "Closing Balance"], [17, 78, 17, 25, 25, 27]
        body = [[d(r, "%d/%m/%y"), text(r), d(r, "%d/%m/%y"), money(r["debit"]), money(r["credit"]), money(r["balance"])] for r in rows]
        lines += [("LINEAFTER", (0, 0), (-2, -1), 0.3, colors.grey), ("BOX", (0, 0), (-1, -1), 0.6, colors.black)]
    elif layout == "one_amount":
        bank, head, widths = "Udaharan Bank Ltd (sample)", ["S.No", "Date", "Particulars", "Amount (INR)", "Balance (INR)"], [11, 23, 92, 31, 32]
        body = [[str(i), d(r, "%d-%b-%Y"), text(r), money(r["debit"] or r["credit"]) + (" Dr" if r["debit"] else " Cr"), money(r["balance"]) + " Cr"] for i, r in enumerate(rows, 1)]
        lines += [("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EEF2F7")])]
    else:
        bank, head, widths = "Kalpit Gramin Bank (sample)", ["DATE", "DETAILS", "PAID OUT", "PAID IN", "BALANCE"], [22, 88, 25, 25, 29]
        body = [[d(r, "%d %b %y"), text(r), money(r["debit"]), money(r["credit"]), money(r["balance"])] for r in reversed(rows)]
    data = [head] + body
    table = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
    table.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 7.4), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("ALIGN", (-3 if layout != "one_amount" else -2, 0), (-1, -1), "RIGHT"), ("TOPPADDING", (0, 0), (-1, -1), 2.4), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.4)] + lines))

    def sample_mark(canvas, doc):
        canvas.setFont("Helvetica-Bold", 9)
        canvas.setFillColor(colors.red)
        canvas.drawCentredString(A4[0] / 2, A4[1] - 9 * mm, "SAMPLE - INVENTED DATA - NOT A REAL BANK STATEMENT")
    out = io.BytesIO()
    period = "Newest first" if layout == "newest_first" else "Oldest first"
    SimpleDocTemplate(out, pagesize=A4, topMargin=15 * mm, bottomMargin=12 * mm, leftMargin=10 * mm, rightMargin=10 * mm, title="Sample statement", invariant=1).build(
        [Paragraph(bank, styles["Heading2"]), Paragraph(f"{s['holder']} | A/c {s['account']} | 01 Aug 2026 to 30 Nov 2026 | {period} | Opening balance {s['opening_balance']:,.2f}", small),
         Spacer(1, 3 * mm), table], onFirstPage=sample_mark, onLaterPages=sample_mark)
    return out.getvalue()


def spoil(page: Image.Image, look: str, rng: np.random.Generator) -> Image.Image:
    """Turn a clean page into an office scan or a phone photo."""
    w, h = page.size
    if look == "scan":
        page = page.convert("L").rotate(float(rng.uniform(-1.3, 1.3)), expand=False, fillcolor=250, resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.7))
        px = np.asarray(page, np.float32) * 0.86 + 22 + rng.normal(0, 7, (h, w))
        px[:, int(w * rng.uniform(.2, .8))] -= 45  # a line from dust on the glass
        return Image.fromarray(np.clip(px, 0, 255).astype(np.uint8))
    m = int(w * 0.045)
    desk = Image.new("RGB", (w + 2 * m, h + 2 * m), (96, 74, 58))
    desk.paste(page.convert("RGB"), (m, m))
    W, H = desk.size
    j = lambda: float(rng.uniform(0, m * 0.85))
    desk = desk.transform((W, H), Image.QUAD, (j(), j(), j(), H - j(), W - j(), H - j(), W - j(), j()), resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.8))
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    a = rng.uniform(0, 2 * np.pi)
    light = 0.80 + 0.24 * ((x / W - .5) * np.cos(a) + (y / H - .5) * np.sin(a))
    light -= 0.20 * np.exp(-(((x / W - rng.uniform(.2, .8)) / .22) ** 2 + ((y / H - rng.uniform(.3, .9)) / .3) ** 2))  # shadow of a hand
    px = np.asarray(desk, np.float32) * light[..., None] * np.array([1.0, .96, .87], np.float32) + rng.normal(0, 5, (H, W, 1))
    return Image.fromarray(np.clip(px, 0, 255).astype(np.uint8))


def write_pdf(s: dict, layout: str, look: str, seed: int, path: Path) -> None:
    pdf = clean_pdf(s, layout)
    if look == "clean":
        path.write_bytes(pdf)
        return
    rng, canvas = np.random.default_rng(seed), Canvas(str(path), pagesize=A4, invariant=1)
    for page in pypdfium2.PdfDocument(pdf):
        spoiled = spoil(page.render(scale=150 / 72).to_pil(), look, rng)
        jpg = io.BytesIO()
        spoiled.save(jpg, "JPEG", quality=52)
        jpg.seek(0)
        canvas.drawImage(ImageReader(jpg), 0, 0, *A4)
        canvas.showPage()
    canvas.save()


def main():
    for folder, first_seed in (("messy_practice", 201), ("messy_test", 301)):
        out = HERE / "data" / folder
        out.mkdir(parents=True, exist_ok=True)
        for n, (layout, look) in enumerate((a, b) for b in LOOKS for a in LAYOUTS):
            seed = first_seed + n
            s = build(seed) | {"layout": layout, "look": look}
            write_pdf(s, layout, look, seed, out / f"statement_{n + 1:02d}.pdf")
            (out / f"statement_{n + 1:02d}.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
        print(f"{folder}: 9 statements")


if __name__ == "__main__":
    main()
