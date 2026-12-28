"""Money that came back late: what counts, and above all what must not."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace as N

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import claim
from answers import answer
from owed import find_late_returns
from phrases import PHRASES

DATA = Path(__file__).parents[1] / "data"
ROWS = json.loads((DATA / "owed_practice" / "statement_01.json").read_text(encoding="utf-8"))["transactions"]


def row(date, text, debit=0.0, credit=0.0):
    return {"date": date, "description": text, "debit": debit, "credit": credit, "balance": 0.0}


OUT = row("2026-11-03", "ATW-524181XXXXXX4471-S1ANPU04-PUNE", 2000.0)


def owed(*rows):
    return [(c["days"], c["owed"]) for c in find_late_returns(list(rows))]


@pytest.mark.parametrize("path", sorted(p for p in DATA.glob("*/*.json") if p.parent.name not in ("test", "messy_test")), ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_every_statement_in_the_repo(path):
    key = json.loads(path.read_text(encoding="utf-8"))
    rows = key["result"]["transactions"] if "result" in key else key["transactions"]
    if "owed" in key:
        assert [{k: c[k] for k in ("kind", "amount", "paid", "back", "days", "owed")} for c in find_late_returns(rows)] == key["owed"]
    elif "owed" not in path.stem and "result" not in key:
        assert not find_late_returns(rows)


@pytest.mark.parametrize("back, amount", [("2026-11-05", None), ("2026-11-08", None), ("2026-11-09", 100), ("2026-11-21", 1300)])
def test_the_first_five_days_are_free(back, amount):
    assert owed(OUT, row(back, "REV-ATW-524181XXXXXX4471-S1ANPU04-PUNE", credit=2000.0)) == ([(int(back[-2:]) - 3, amount)] if amount else [])


@pytest.mark.parametrize("out, back", [
    ("UPI-SAREE HOUSE-Q301@YBL-NMNA0YBLUPI-652990417716-PAYMENT", "REV-UPI-SAREE HOUSE-Q301@YBL-NMNA0YBLUPI-652990417716-PAYMENT"),
    ("UPI/DR/652990417716/SAREE HOU/NMNA", "UPI/REVERSAL/652990417716"), ("POS 652990 TAZA MART", "RVSL POS 652990 TAZA MART"),
    ("TO TRANSFER-UPI/DR/652990417716/SAREE HOU", "BY TRANSFER-UPI/REV/652990417716/SAREE HOU")])
def test_ways_banks_write_a_return(out, back):
    assert owed(row("2026-10-12", out, 1240.0), row("2026-10-26", back, credit=1240.0)) == [(14, 900)]


@pytest.mark.parametrize("text, credit", [
    ("UPI/CR/652990417716/SAREE HOU/REFUND", 1240.0), ("UPI/REV/652990417716/ORDER CANCELLED REFUND", 1240.0),  # the shop's own refund
    ("UPI/REV/111111111111/OTHER", 1240.0), ("UPI/REV/652990417716", 1200.0),  # another payment, another amount
    ("SAREE HOUSE 652990417716", 1240.0), ("REV SMS CHARGES 652990417716", 1240.0), ("IMPS REV 652990417716", 1240.0)])
def test_what_must_not_become_a_claim(text, credit):
    assert owed(row("2026-10-12", "UPI/DR/652990417716/SAREE HOU/NMNA", 1240.0), row("2026-10-26", text, credit=credit)) == []


def test_what_the_bank_already_paid_is_taken_off():
    back, paid = row("2026-11-21", "REV-" + OUT["description"], credit=2000.0), lambda n: row("2026-11-22", "TAT COMPENSATION", credit=n)
    assert owed(OUT, back, paid(1300.0)) == [] and owed(OUT, back, paid(500.0)) == [(18, 800)]


def test_two_withdrawals_that_look_the_same_give_the_smaller_amount():
    assert owed(OUT, {**OUT, "date": "2026-11-10"}, row("2026-11-21", "REV-" + OUT["description"], credit=2000.0)) == [(11, 600)]


@pytest.mark.parametrize("language", PHRASES)
def test_the_answer_says_may_and_has_every_number(language):
    text = answer("owed", ROWS, language)
    assert all(x in text for x in ("₹2,000", "₹1,300", "18", "5")) and "{" not in text
    assert "₹" not in answer("owed", [], language)


LETTER = ("The cash machine gave no cash. Please check this transaction. Please credit the compensation due under RBI circular {rule}, "
          "which by my calculation is {owed}. Please reply in writing.")


def talk(letters, reviews=()):
    seen, letters, reviews = [], list(letters), list(reviews)

    def reply(**kw):
        seen.append(kw)
        text = (reviews.pop(0) if reviews else "OK") if kw["model"] == "gemma4" else letters.pop(0)
        if isinstance(text, Exception):
            raise text
        return N(choices=[N(message=N(content=text))])
    return N(chat=N(completions_v2=reply)), seen


CASE = find_late_returns(ROWS)[0]


def test_the_letter_is_filled_in_by_python():
    client, seen = talk([LETTER.replace("{owed}", "₹5,000"), LETTER + " Call 98765.", LETTER[:-12], LETTER, LETTER, LETTER])
    text = claim.write_claim(CASE, ROWS, "en", client)
    assert text.startswith("₹2,000 left my account on 3 November and came back on 21 November, 18 days later. RBI gives banks 5 days. The cash") and "₹1,300" in text and "629/02.01.014" in text and "{" not in text
    assert "ATM REVERSAL 630412" in text and "₹5,000" not in text and "gemma4" in [k["model"] for k in seen]
    assert not any(x in str(seen) for x in ("1,300", "2,000", "630412", "November"))  # neither model sees them


def test_the_second_reader_can_ask_for_another_letter(monkeypatch):
    odd, good = LETTER.replace("Please check", "Please do check"), LETTER

    def draft(*results):
        left = iter(results)
        monkeypatch.setattr(claim, "one_draft", lambda *a: next(left, (None, False)))
        return claim.draft("p", "en", None)
    assert draft((odd, False), (None, False), (good, True)) == good
    assert draft((odd, False)) == odd  # better than nothing: it passed every check in the code
    with pytest.raises(RuntimeError):
        draft()


def test_what_the_second_reader_says_is_understood():
    said = lambda text: claim.second_reader(LETTER, "en", talk([], [text])[0])[0]
    assert said("OK") and said("Ok, looks fine.") and said(RuntimeError("busy"))
    assert not said("NO, it repeats itself.") and not said("**No**: odd.")


def test_english_left_in_another_language_is_noticed():
    assert claim.stray_english("ATM ने my account से {owed} लिए", "hi") and not claim.stray_english("ATM ने मेरे खाते से {owed} लिए, RBI circular {rule}", "hi")


@pytest.mark.parametrize("language", PHRASES)
def test_the_facts_come_from_python_in_every_language(language):
    said = claim.facts(CASE, language)
    assert all(x in said for x in ("₹2,000", "18", "5", "RBI")) and "₹1,300" not in said and "{" not in said and said[-1] in ".।"


@pytest.mark.parametrize("out, back", [
    ("ATM WDL 630412 MG ROAD", "CASH REV 630412"), ("ATM WDL 630412 MG ROAD", "AUTO REVERSAL 630412"), ("ATM WDL 630412 MG ROAD", "ATM REVERSAL 000000630412"),
    ("CWDR/630412/PUNE", "CWDR REV 630412"), ("NFS CASH WDL 630412", "NFS CASH REV 630412"), ("UPI/DR/652990417716/SAREE HOU", "UPI_REV_652990417716"),
    ("UPI/DR/652990417716/SAREE HOU", "UPI/652990417716/RTN"), ("UPI/DR/652990417716/SAREE HOU", "REV/652990417716")])
def test_more_ways_to_write_a_return(out, back):
    assert owed(row("2026-11-03", out, 2000.0), row("2026-11-21", back, credit=2000.0)) == [(18, 1300)]


@pytest.mark.parametrize("out, back", [
    ("UPI/DR/652990417716/KAPDA ONL/YESB", "UPI/CR/652990417716/KAPDA ONL/item returned"), ("UPI/DR/652990417716/RAHUL", "UPI/CR/652990417716/RAHUL/returned"),
    ("UPI/P2A/652990417716/RAHUL/SBIN", "UPI/REV/652990417716/RAHUL"), ("POS 652990 SHOP", "POS CHARGEBACK REV 652990 SHOP"),
    ("ATM TXN FEE 652990417", "REV ATM TXN FEE 652990417"), ("ATM CASH DEPOSIT 652990", "ATM CASH DEPOSIT REVERSED 652990"), ("UPI/DR/652990417716/IPO", "UPI/REV/652990417716/IPO MANDATE")])
def test_money_that_came_back_for_another_reason(out, back):
    assert owed(row("2026-11-03", out, 2000.0), row("2026-11-21", back, credit=2000.0)) == []


def test_only_the_banks_own_compensation_is_taken_off():
    back, paid = row("2026-11-21", "REV-" + OUT["description"], credit=2000.0), lambda text, n: row("2026-11-20", text, credit=n)
    assert owed(OUT, back, paid("INSURANCE MOTOR ACCIDENT COMPENSATION", 50000.0)) == [(18, 1300)]
    assert owed(OUT, back, paid("COMPENSATION 222222", 200.0)) == [(18, 1300)] and owed(OUT, back, paid("ATM PENALTY CR", 1300.0)) == []


def test_a_payment_the_person_said_no_to_is_never_given_an_amount():
    three = [r for i, n in enumerate((630411, 630412, 630413)) for r in (row(f"2026-10-0{i + 1}", f"ATM WDL {n}", 1000.0 + i), row(f"2026-10-2{i}", f"ATM REV {n}", credit=1000.0 + i))]
    rows = [c["row"] for c in find_late_returns(three)]
    assert len(rows) == 3 and "1 more" in answer("owed", three)
    for language in PHRASES:
        assert "₹" not in answer("owed", three, language, None, rows)
        assert "₹1,002" in answer("owed", three, language, rows[2]) and "₹1,000" not in answer("owed", three, language, rows[2])


def test_the_letter_names_the_rule_of_that_day():
    assert claim.rule("2026-11-21").startswith("DPSS.CO.PD No.629") and "2026-27/484" in claim.rule("2026-11-21")
    assert claim.rule("2027-01-10") == "RBI/DPSS/2026-27/484"


def test_a_letter_that_shows_if_the_writer_is_a_man_or_a_woman_is_refused():
    from cancel import GENDERED
    for text in ("मैं अनुरोध कर रहा हूँ।", "मैं बता रही हूँ।", "मैं चाहूँगा कि", "मी विनंती करते.", "ਮੈਂ ਬੇਨਤੀ ਕਰ ਰਿਹਾ ਹਾਂ।", "હું વિનંતી કરું છું, હું કરતો નથી"):
        assert GENDERED.search(text), text
    for text in ("मेरा अनुरोध है कि जाँच करें।", "कृपया तपासणी करा.", "ਕਿਰਪਾ ਕਰਕੇ ਜਾਂਚ ਕਰੋ।", "કૃપા કરીને તપાસ કરો."):
        assert not GENDERED.search(text), text
