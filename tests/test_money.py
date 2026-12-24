"""What money.py has to do."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
import money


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
    assert money.merchant("UPI/PETROL PUMP 7/620684370") == "UPI/PETROL PUMP 7"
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
