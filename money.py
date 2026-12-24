"""Find subscriptions and bank fees in a list of transactions. No AI here: every number comes from this code.

YOU WRITE THIS FILE. The tests in tests/test_money.py say what it has to do. Run them with:

    python -m pytest tests/test_money.py

A transaction looks like this:
    {"date": "2026-09-05", "description": "UPI/AUTOPAY/STREAMKARO/123456789", "debit": 499.0, "credit": 0.0, "balance": 21000.0}
"""


def merchant(description: str) -> str:
    """The same shop must give the same text every month, although the reference number changes.

    "UPI/AUTOPAY/STREAMKARO/123456789" and "UPI/AUTOPAY/STREAMKARO/987654321" should match.
    """
    raise NotImplementedError


def find_subscriptions(transactions: list) -> list:
    """Payments that repeat about once a month to the same company.

    Return one item per subscription:
        {"merchant": str, "payments": [{"date": str, "amount": float}], "price_rise": bool, "still_active": bool}

    Decide these yourself and be ready to explain them:
    - How many days apart counts as monthly?
    - A price rise must still count as the same subscription. How much change do you allow?
    - Rent, salary and mutual fund payments repeat every month too. How do you leave them out?
    - Someone buys from the same grocery shop three times. Why isn't that a subscription?
    - When is a subscription cancelled instead of just not charged yet?
    """
    raise NotImplementedError


def find_fees(transactions: list) -> list:
    """Bank charges, such as a failed autopay. Return [{"date": str, "amount": float, "description": str}]."""
    raise NotImplementedError
