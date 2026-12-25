"""Make two statements to try with mine.py. Their payment lines copy the style of two big Indian banks.

    pip install pypdfium2 pillow numpy pypdf cryptography
    python make_bank_style.py

    data/bank_style/locked.pdf    a PDF with the password sample2026
    data/bank_style/photo.jpg     a phone photo of one page

The other statements use a style made up for this project, so the rules in money.py had an easy time. These lines follow how
real banks write them, from general knowledge, not copied from anyone's statement. The banks, companies and people are invented.
"""
import io
import json
from datetime import date
from pathlib import Path

import numpy as np
import pypdf
import pypdfium2

from make_messy import clean_pdf, spoil

OUT = Path(__file__).parent / "data" / "bank_style"
PASSWORD = "sample2026"


def finish(holder: str, account: str, opening: float, rows: list, subscriptions: list, fees: list) -> dict:
    """rows: (month, day, text, money out, money in). subscriptions: (name, text to look for, still active)"""
    balance, done = opening, []
    for month, day, text, out, into in sorted(rows, key=lambda r: r[:2]):
        balance = round(balance - out + into, 2)
        done.append({"date": date(2026, month, day).isoformat(), "description": text, "debit": float(out), "credit": float(into), "balance": balance})
    subs = []
    for name, find, active in subscriptions:
        payments = [{"date": r["date"], "amount": r["debit"]} for r in done if find in r["description"]]
        subs.append({"name": name, "payments": payments, "price_rise": payments[-1]["amount"] > payments[0]["amount"], "still_active": active})
    return {"holder": holder, "account": account, "opening_balance": opening, "transactions": done, "subscriptions": subs,
            "fees": [{"name": r["description"], "date": r["date"], "amount": r["debit"]} for r in done if any(f in r["description"] for f in fees)]}


def locked() -> dict:
    rows = []
    for i, m in enumerate((8, 9, 10, 11)):
        ref = lambda n: str(620000000000 + m * 7919000 + n * 104729)
        rows += [
            (m, 1, f"NEFT CR-NMNA0000240-KALPNA INFOTECH PVT LTD-ISHAAN VERMA-NMNAN5202{ref(1)[-9:]}", 0, 68400),
            (m, 3, f"UPI-DEEPA NAIR-DEEPANAIR81@OKNAMUNA-NMNA0001203-{ref(2)}-RENT", 16500, 0),
            (m, 4, f"UPI-CHITRAPLEX-CHITRAPLEX.PAYU@NAMUNABANK-NMNA0MERUPI-{ref(3)}-MANDATEEXECUTE", 299 if i < 2 else 349, 0),
            (m, 5, f"EMI 41870233 CHQ S418702330{i + 7} {m:02d}2641870233", 5210, 0),
            (m, 7, f"ME DC SI 524181XXXXXX4471 DHUNBOX SI", 119, 0),
            (m, 10, f"ACH D- TP ACH NAMUNA MF-{ref(5)[-10:]}", 2000, 0),
            (m, 15, f"UPI-LOHA FITNESS CLUB-LOHAFIT@NMNA-NMNA0000091-{ref(6)}-UPIMANDATE", 1100, 0),
            (m, 16, f"BIL/ONL/{ref(7)[-9:]}/BIJLI VITARAN/{ref(8)[-8:]}", (1180, 1342, 1015, 876)[i], 0),
            (m, 20, f"IB BILLPAY DR-NMNACC-552260XXXXXX9034", (8420, 11265, 7391, 9980)[i], 0),
            (m, 22, f"ATW-524181XXXXXX4471-S1ANPU04-PUNE", (3000, 2000, 5000, 2000)[i], 0),
            (m, 12, f"UPI-SHREE KRUPA DAIRY-Q481203377@YBL-NMNA0YBLUPI-{ref(9)}-PAYMENT FROM PHONE", (412, 380, 455, 398)[i], 0),
            (m, 25, f"POS 524181XXXXXX4471 TAZA MART PUNE", (1862, 2240, 1399, 2075)[i], 0)]
        if i < 2:
            rows.append((m, 18, f"UPI-PADHAI PLUS-PADHAIPLUS@NMNA-NMNA0MERUPI-{ref(10)}-MANDATEEXECUTE", 499, 0))
    rows += [
        (9, 30, "INSTAALERT CHG JUL-SEP26 300926-MIR2627", 17.7, 0), (10, 13, "ACH DEBIT RETURN CHARGES 101026 101026-MIR2628", 531, 0),
        (11, 9, "DC INTL POS TXN MARKUP+ST 081126-MIR2629", 41.3, 0), (9, 30, "CREDIT INTEREST CAPITALISED", 0, 611),
        (11, 8, "POS 524181XXXXXX4471 GLOBAL TOYS ONLINE", 1000, 0), (10, 27, "UPI-TAZA MART-TAZAMART.REFUND@NMNA-NMNA0MERUPI-628811207731-REFUND", 0, 249)]
    return finish("Ishaan Verma", "XXXXXXXX7731", 42816.35, rows,
                  [("Chitraplex", "CHITRAPLEX", True), ("Dhunbox", "DHUNBOX", True), ("Loha Fitness Club", "LOHA FITNESS", True), ("Padhai Plus", "PADHAI PLUS", False)],
                  ["INSTAALERT", "RETURN CHARGES", "MARKUP"])


def photo() -> dict:
    rows = []
    for i, m in enumerate((9, 10, 11)):
        ref = lambda n: str(630000000000 + m * 6101000 + n * 99991)
        rows += [
            (m, 2, f"BY TRANSFER-NEFT*NMNA0000113*N{ref(1)[-9:]}*SAFAR TRAVELS LLP--", 0, 41250),
            (m, 4, f"TO TRANSFER-UPI/DR/{ref(2)}/FILMGHAR/NMNA/filmghar.r/Mandate--", 199, 0),
            (m, 5, f"TO TRANSFER-UPI/DR/{ref(3)}/ANIL SHI/NMNA/anil.shind/Room rent--", 9000, 0),
            (m, 9, f"DEBIT-ACHDr NMNA00000000014238 KHABARDAILY-", 149 if i < 1 else 199, 0),
            (m, 11, f"TO TRANSFER-UPI/DR/{ref(4)}/JALPAN C/NMNA/q90211834@/Payment--", (240, 185, 310)[i], 0),
            (m, 14, f"DEBIT-ACHDr NMNA00000000090071 NAMUNA MUTUAL FUND-", 1000, 0),
            (m, 19, f"ATM WDL-ATM CASH 9{ref(5)[-3:]} NASHIK ROAD NASHIK--", (2000, 1500, 3000)[i], 0),
            (m, 23, f"TO TRANSFER-UPI/DR/{ref(6)}/PRIYA MA/NMNA/priya.mano/UPI--", (600, 250, 1200)[i], 0)]
    rows += [(9, 25, "CREDIT INTEREST--", 0, 214), (10, 21, "DEBIT-DEBIT CARD AMC 2026-27--", 236, 0), (11, 16, "SMS CHARGES--", 14.16, 0)]
    return finish("Meenal Shinde", "XXXXXXXX2096", 18340.5, rows, [("Filmghar", "FILMGHAR", True), ("Khabar Daily", "KHABARDAILY", True)], ["DEBIT CARD AMC", "SMS CHARGES"])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    first, second = locked(), photo()
    writer = pypdf.PdfWriter(clone_from=io.BytesIO(clean_pdf(first, "seven_columns")))
    writer.encrypt(PASSWORD, algorithm="AES-256")
    writer.write(str(OUT / "locked.pdf"))
    pages = pypdfium2.PdfDocument(clean_pdf(second, "one_amount"))
    if len(pages) != 1:
        raise SystemExit("The photo should show one page.")
    spoil(pages[0].render(scale=170 / 72).to_pil(), "photo", np.random.default_rng(77)).save(OUT / "photo.jpg", quality=70)
    for name, s in (("locked", first), ("photo", second)):
        (OUT / f"{name}.json").write_text(json.dumps(s, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
