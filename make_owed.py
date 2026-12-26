"""Make three practice statements about money that came back.

    pip install pypdfium2 pillow numpy pypdf
    python make_owed.py

    01  a phone photo. A cash machine gave no cash, and the money came back after 18 days
    02  a clean PDF. A UPI payment came back after 14 days, next to a shop refund and a quick return that must not count
    03  a clean PDF where nothing is owed: a return on the last allowed day, a refund, and a late one the bank already paid for

The banks, companies and people are invented. The lines follow the style of real banks, from general knowledge.
"""
import json
from pathlib import Path

import pypdfium2
from PIL import Image

from make_bank_style import finish
from make_messy import write_pdf

HERE = Path(__file__).parent
OUT = HERE / "data" / "owed_practice"


def monthly(months: tuple, start: int) -> list:
    rows = []
    for i, m in enumerate(months):
        ref = lambda n: str(start + m * 6101003 + n * 99991)
        rows += [(m, 1, f"BY TRANSFER-NEFT*NMNA0000113*N{ref(1)[-9:]}*PENSION--", 0, 24600), (m, 4, f"TO TRANSFER-UPI/DR/{ref(2)}/BHAKTI TV/NMNA/bhaktitv.r/Mandate--", 99 if i < 1 else 129, 0),
                 (m, 8, f"TO TRANSFER-UPI/DR/{ref(3)}/MEDPLUS N/NMNA/q71022984@/Payment--", (640, 815, 590)[i], 0), (m, 13, f"BIL/{ref(4)}/BIJLI VITARAN--", (720, 655, 610)[i], 0),
                 (m, 24, f"TO TRANSFER-UPI/DR/{ref(5)}/KIRANA ST/NMNA/q55810273@/Payment--", (1310, 980, 1465)[i], 0)]
    return rows


def statements() -> list:
    atm = lambda ref: f"ATM WDL-ATM CASH {ref} MG ROAD KOCHI--"
    first = monthly((9, 10, 11), 640000000000) + [
        (9, 17, atm(630117), 3000, 0), (10, 16, atm(630288), 2000, 0), (11, 3, atm(630412), 2000, 0), (11, 21, "BY TRANSFER-ATM REVERSAL 630412 MG ROAD KOCHI--", 0, 2000), (10, 28, "SMS CHARGES--", 17.7, 0)]
    second = monthly((9, 10, 11), 650000000000) + [
        (10, 12, "TO TRANSFER-UPI/DR/652990417716/SAREE HOU/NMNA/q30188217@/Payment--", 1240, 0), (10, 26, "BY TRANSFER-UPI/REV/652990417716/SAREE HOU/NMNA--", 0, 1240),
        (9, 10, "TO TRANSFER-UPI/DR/652110093345/KAPDA ONL/NMNA/kapda.onli/Order--", 899, 0), (9, 27, "BY TRANSFER-UPI/CR/652110093345/KAPDA ONL/NMNA/REFUND--", 0, 899),
        (11, 6, atm(711904), 1000, 0), (11, 8, "BY TRANSFER-ATM REVERSAL 711904 MG ROAD KOCHI--", 0, 1000)]
    third = monthly((9, 10, 11), 660000000000) + [
        (9, 14, atm(820551), 1500, 0), (9, 19, "BY TRANSFER-ATM REVERSAL 820551 MG ROAD KOCHI--", 0, 1500),
        (10, 9, "TO TRANSFER-UPI/DR/662700518842/GEETA STO/NMNA/q88120045@/Payment--", 760, 0), (10, 21, "BY TRANSFER-UPI/REV/662700518842/GEETA STO/NMNA--", 0, 760),
        (10, 22, "BY TRANSFER-TAT COMPENSATION 662700518842--", 0, 700), (11, 2, "TO TRANSFER-UPI/DR/663000112093/YATRA BUS/NMNA/yatrabus@n/Ticket--", 450, 0),
        (11, 19, "BY TRANSFER-UPI/CR/663000112093/YATRA BUS/NMNA/CANCELLED--", 0, 450)]
    tv = [("Bhakti TV", "BHAKTI TV", True)]
    made = [finish("Savitri Pillai", "XXXXXXXX5518", 21480.0, first, tv, ["SMS CHARGES"]), finish("Harish Kamble", "XXXXXXXX3307", 15230.5, second, tv, []),
            finish("Noor Jahan Sheikh", "XXXXXXXX8842", 11975.0, third, tv, [])]
    owed = ([{"kind": "cash", "amount": 2000, "paid": "2026-11-03", "back": "2026-11-21", "days": 18, "owed": 1300}],
            [{"kind": "payment", "amount": 1240, "paid": "2026-10-12", "back": "2026-10-26", "days": 14, "owed": 900}], [])
    return [{**s, "owed": o} for s, o in zip(made, owed)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for n, (s, layout) in enumerate(zip(statements(), ("one_amount", "seven_columns", "newest_first")), start=1):
        path = OUT / f"statement_{n:02d}.pdf"
        write_pdf(s, layout, "photo" if n == 1 else "clean", 301, path)
        path.with_suffix(".json").write_text(json.dumps(s, indent=1), encoding="utf-8")
        small = pypdfium2.PdfDocument(path.read_bytes())[0].render(scale=1.5).to_pil().convert("RGB")
        small.thumbnail((626, 1000), Image.LANCZOS)
        small.save(HERE / "web" / "previews" / f"o{n:02d}.jpg", quality=80)


if __name__ == "__main__":
    main()
