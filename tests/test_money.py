"""What money.py has to do."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
import money
import pytest


def pay(date, text, debit=0.0, credit=0.0):
    return {"date": date, "description": text, "debit": debit, "credit": credit, "balance": 0.0}


def stream(amounts=(499.0, 499.0, 499.0)):
    return [pay(d, f"UPI/AUTOPAY/STREAMKARO/{100000000 + i}", a)
            for i, (d, a) in enumerate(zip(["2026-09-05", "2026-10-06", "2026-11-05"], amounts))]


OTHER = [pay("2026-11-28", "UPI/CHAI POINT 24/555555555", 40.0)]  # the statement runs to the end of November


def test_same_shop_matches_although_the_reference_changes():
    assert money.merchant("UPI/AUTOPAY/STREAMKARO/123456789") == money.merchant("UPI/AUTOPAY/STREAMKARO/987654321")
    assert money.merchant("UPI/AUTOPAY/STREAMKARO/123456789") != money.merchant("UPI/AUTOPAY/GAANABOX/123456789")


def test_finds_a_monthly_payment():
    [sub] = money.find_subscriptions(stream() + OTHER)
    assert [p["amount"] for p in sub["payments"]] == [499.0, 499.0, 499.0]
    assert sub["price_rise"] is False and sub["still_active"] is True


def test_a_price_rise_is_still_the_same_subscription():
    [sub] = money.find_subscriptions(stream((499.0, 499.0, 599.0)) + OTHER)
    assert sub["price_rise"] is True and len(sub["payments"]) == 3


def test_no_payment_in_the_last_month_means_cancelled():
    [sub] = money.find_subscriptions(stream()[:2] + OTHER)
    assert sub["still_active"] is False


def test_rent_salary_and_mutual_funds_are_not_subscriptions():
    rows = []
    for m in ("09", "10", "11"):
        rows += [pay(f"2026-{m}-01", f"NEFT CR-NAMUNA SOFTWARE PVT LTD-SALARY 1{m}", credit=62500.0),
                 pay(f"2026-{m}-04", f"UPI/R KULKARNI/HOUSE RENT/1{m}", 15500.0),
                 pay(f"2026-{m}-10", f"ACH D-DHAN MUTUAL FUND SIP-1{m}", 2000.0)]
    assert money.find_subscriptions(rows + OTHER) == []


def test_shopping_often_in_one_place_is_not_a_subscription():
    rows = [pay(d, "UPI/KIRANA KING/777777777", a) for d, a in
            [("2026-09-03", 340.0), ("2026-09-11", 1210.0), ("2026-10-02", 95.0), ("2026-11-19", 610.0)]]
    assert money.find_subscriptions(rows + OTHER) == []


def test_finds_a_failed_autopay_charge_and_leaves_out_shopping():
    fee = pay("2026-10-12", "NACH RTN CHG 123456789 INCL GST", 295.0)
    [found] = money.find_fees(OTHER + [fee] + stream())
    assert (found["date"], found["amount"]) == ("2026-10-12", 295.0)


def test_short_numbers_stay_because_they_can_be_part_of_the_name():
    assert money.merchant("UPI/PETROL PUMP 7/620684370") == "PETROL PUMP 7"
    assert money.merchant("UPI/PETROL PUMP 7/620684370") != money.merchant("UPI/PETROL PUMP 8/620684370")


def test_monthly_shopping_at_changing_prices_is_not_a_subscription():
    rows = [pay(d, "UPI/KIRANA KING/777777777", a) for d, a in [("2026-09-03", 340.0), ("2026-10-02", 95.0), ("2026-11-02", 610.0)]]
    assert money.find_subscriptions(rows + OTHER) == []


def test_a_price_cut_is_not_a_price_rise():
    [sub] = money.find_subscriptions(stream((599.0, 499.0, 499.0)) + OTHER)
    assert sub["price_rise"] is False


def test_a_payment_that_is_not_due_yet_is_still_active():
    early_end = [pay("2026-10-25", "UPI/CHAI POINT 24/555555555", 40.0)]
    [sub] = money.find_subscriptions(stream()[:2] + early_end)
    assert sub["still_active"] is True


def test_refunds_and_shops_with_charge_in_the_name_are_not_bank_charges():
    rows = [pay("2026-10-12", "NACH RTN CHG 123456789 REVERSAL", credit=295.0), pay("2026-10-13", "UPI/MOBILE CHARGE POINT/123456789", 50.0)]
    assert money.find_fees(rows) == []


def test_a_bank_charge_every_month_is_a_charge_and_not_a_subscription():
    rows = [pay(f"2026-{m}-13", f"SMS ALERT CHG 1234567{m}", 17.7) for m in ("09", "10", "11")]
    assert money.find_subscriptions(rows) == [] and len(money.find_fees(rows)) == 3


def test_an_empty_statement():
    assert money.find_subscriptions([]) == [] and money.find_fees([]) == []


@pytest.mark.parametrize("text, name", [
    ("SI 4387XXXXXXXX5072 AKHARPRO SOFTW MUMBAI", "AKHARPRO SOFTW"),
    ("ACH D- TEZNET BROADBAND-ZEK8K517441131", "TEZNET BROADBAND"),
    ("UPI-NETRA TV-netratv.pay@namuna-NMNA0635750-507818629602-MANDATE EXECUTE", "NETRA TV"),
    ("UPI/AUTOPAY/STREAMKARO/123456789", "STREAMKARO"), ("SI-KHABAR PLUS NEWS 507608741", "KHABAR PLUS NEWS"),
])
def test_the_name_is_found_in_each_banks_way_of_writing(text, name):
    assert money.merchant(text) == name


def months(texts, amounts, dates=("2026-08-13", "2026-09-13", "2026-10-13", "2026-11-13")):
    return [pay(d, t, a) for d, t, a in zip(dates, texts, amounts)] + OTHER


def test_a_company_the_bank_spells_differently_each_month():
    texts = [f"ACH D- {n}-TWB2K87765817{i}" for i, n in enumerate(["SANGEETGO MUSIC", "SANGEET GO", "SANGEETGO", "SANGEETGO MUS"])]
    [sub] = money.find_subscriptions(months(texts, [99.0] * 4))
    assert len(sub["payments"]) == 4


def test_two_companies_with_similar_names_stay_apart():
    a = months([f"ACH D- STREAMKARO-AAA1B87765817{i}" for i in range(4)], [499.0] * 4)
    b = months([f"ACH D- STREAMBOX-AAA1B87765818{i}" for i in range(4)], [199.0] * 4, ("2026-08-14", "2026-09-13", "2026-10-15", "2026-11-13"))
    assert sorted(len(s["payments"]) for s in money.find_subscriptions(a + b)) == [4, 4]
    assert sorted(s["payments"][0]["amount"] for s in money.find_subscriptions(a + b)) == [199.0, 499.0]


def test_money_you_send_yourself_is_not_a_subscription():
    rows = months([f"UPI-P REDDY-p24@namuna-NMNA0271490-39056134883{i}-UPI" for i in range(4)], [14500.0] * 4)
    assert money.find_subscriptions(rows) == []


def test_a_late_payment_does_not_break_the_chain():
    [sub] = money.find_subscriptions(months(["SI 4387XXXXXXXX5072 AKHARPRO MUMBAI"] * 4, [420.0] * 4, ("2026-08-10", "2026-09-17", "2026-10-10", "2026-11-11")))
    assert len(sub["payments"]) == 4 and sub["still_active"]


def test_a_word_broken_by_a_narrow_column():
    texts = ["UPI-KHELZONE SPO-khelzone@namuna-NMNA0635750-507818629602-MAN DATE EXECUTE", "UPI-KHELZONE SPO-khelzone@namuna-NMNA0635750-507818629603-MANDATE EXECUTE"] * 2
    [sub] = money.find_subscriptions(months(texts, [649.0] * 4))
    assert len(sub["payments"]) == 4


def test_a_weekly_autopay_is_not_a_monthly_subscription():
    days = [f"2026-{m:02d}-{d:02d}" for m in (9, 10, 11) for d in (1, 8, 15, 22)]
    assert money.find_subscriptions([pay(d, "ACH D- DOODHWALA-AAA1B877658170", 210.0) for d in days] + OTHER) == []


@pytest.mark.parametrize("text", ["ECS RTN CHRGS 1953739114 INCL GST", "AMB CHRG INCL GST NOV-26", "DEBIT CARD ANNUAL FEE 195373", "SMS CHGS AUG-26"])
def test_bank_charges_in_other_spellings(text):
    assert len(money.find_fees([pay("2026-10-12", text, 295.0)])) == 1


def test_a_school_fee_is_not_a_bank_charge():
    assert money.find_fees([pay("2026-10-12", "ACH D- SCHOOL FEES-AAA1B877658170", 5000.0), pay("2026-10-12", "POS 4387XXXXXXXX1234 FEE COUNTER", 50.0)]) == []


@pytest.mark.parametrize("name", ["locked", "photo"])
def test_payment_lines_in_the_style_of_big_banks(name):
    key = json.loads((Path(__file__).parents[1] / "data" / "bank_style" / f"{name}.json").read_text(encoding="utf-8"))
    pays = lambda subs: sorted((s["price_rise"], s["still_active"], [(p["date"], p["amount"]) for p in s["payments"]]) for s in subs)
    assert pays(money.find_subscriptions(key["transactions"])) == pays(key["subscriptions"])
    assert [(f["date"], f["amount"]) for f in money.find_fees(key["transactions"])] == [(f["date"], f["amount"]) for f in key["fees"]]


@pytest.mark.parametrize("line, name", [
    ("TO TRANSFER-UPI/DR/630055108982/FILMGHAR/NMNA/filmghar.r/Mandate--", "FILMGHAR"), ("DEBIT-ACHDr NMNA00000000014238 KHABARDAILY-", "KHABARDAILY"),
    ("ME DC SI 524181XXXXXX4471 DHUNBOX SI", "DHUNBOX"), ("ACH D- TP ACH SURAKSHA LIFE-1234567890", "SURAKSHA LIFE")])
def test_names_in_the_style_of_big_banks(line, name):
    assert money.merchant(line) == name and money.is_automatic(line)


def test_charges_in_the_style_of_big_banks_are_named():
    from answers import answer
    rows = json.loads((Path(__file__).parents[1] / "data" / "bank_style" / "locked.json").read_text(encoding="utf-8"))["transactions"]
    said = answer("charges", rows)
    assert "₹531 for a failed autopay" in said and "₹17.70 for SMS alerts" in said and "₹41.30 for another charge" in said


def test_a_loan_or_an_investment_is_not_a_subscription_and_a_school_fee_is_not_a_bank_charge():
    monthly = lambda text: [{"date": f"2026-{m:02}-05", "description": text, "debit": 1500.0, "credit": 0.0, "balance": 0.0} for m in (9, 10, 11)]
    for text in ("ACH D-BAJAJ FINANCE LTD-123456", "ACH D-ZERODHA BROKING-123456", "ACH D-LIC OF INDIA-123456", "ACH D-NPS TRUST-123456", "NACH/HDB FINANCIAL SERVICES/1"):
        assert money.find_subscriptions(monthly(text)) == []
    assert len(money.find_subscriptions(monthly("ACH D-STREAMKARO MEDIA-123456"))) == 1
    assert money.find_fees(monthly("BIL/ONL/000123/ST MARYS SCHOOL FEES")) == [] and len(money.find_fees(monthly("SMS CHARGES"))) == 3
