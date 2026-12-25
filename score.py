"""Score the project against the answer key.

    python score.py            practice statements: use these while you build
    python score.py --test     test statements: only for the final score
    python score.py --messy    messy practice statements: other layouts, scans and photos
    python score.py --messy --test    messy test statements: only for the final score
    python score.py --no-ai    skip Sarvam and use the correct rows, to check money.py on its own (free)

Don't change money.py because of what the test statements show. Then the test score would mean nothing.
"""
import argparse
import json
from pathlib import Path

import money
from read_statement import read_statement, rows_that_dont_add_up

HERE = Path(__file__).parent


def payments_key(sub):
    return tuple(sorted((p["date"], round(p["amount"], 2)) for p in sub["payments"]))


def compare(expected: list, found: list, key) -> tuple:
    """(correct, missed, wrongly added)"""
    want, got = [key(x) for x in expected], [key(x) for x in found]
    correct = 0
    for k in want:
        if k in got:
            got.remove(k)
            correct += 1
    return correct, len(want) - correct, len(got)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--messy", action="store_true")
    ap.add_argument("--no-ai", action="store_true")
    args = ap.parse_args()
    files = sorted((HERE / "data" / ("messy_" * args.messy + ("test" if args.test else "practice"))).glob("*.pdf"))
    if not files:
        raise SystemExit("The statements are missing. Run git pull.")
    rows, subs, fees, flags = [0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0]
    by_look = {}
    for pdf in files:
        key = json.loads(pdf.with_suffix(".json").read_text(encoding="utf-8"))
        try:
            s = key if args.no_ai else read_statement(pdf)
        except RuntimeError as e:  # Sarvam gave up on the file: everything in it counts as missed
            print(e)
            s = {"opening_balance": 0.0, "transactions": []}
        r = compare(key["transactions"], s["transactions"], lambda t: (t["date"], t["debit"], t["credit"], t["balance"]))
        found = money.find_subscriptions(s["transactions"])
        b = compare(key["subscriptions"], found, payments_key)
        f = compare(key["fees"], money.find_fees(s["transactions"]), lambda x: (x["date"], round(x["amount"], 2)))
        for total, part in ((rows, r), (subs, b), (fees, f)):
            total[:] = [x + y for x, y in zip(total, part)]
        by_payments = {payments_key(x): x for x in found}
        for want in key["subscriptions"]:
            got = by_payments.get(payments_key(want))
            flags[1] += 1
            flags[0] += bool(got) and got["price_rise"] == want["price_rise"] and got["still_active"] == want["still_active"]
        for total, part in zip(by_look.setdefault(f"{key['look']}, {key['layout'].replace('_', ' ')}" if args.messy else "all", ([0, 0, 0], [0, 0, 0], [0, 0, 0])), (r, b, f)):
            total[:] = [x + y for x, y in zip(total, part)]
        bad = rows_that_dont_add_up(s)
        print(f"{pdf.stem}: rows {r[0]}/{r[0] + r[1]}, subscriptions {b[0]}/{b[0] + b[1]} (+{b[2]} wrong), fees {f[0]}/{f[0] + f[1]} (+{f[2]} wrong)"
              + (f", balance doesn't add up at {len(bad)} rows" if bad else ""))
    if args.messy:
        print("\n| Look and layout | Rows | Subscriptions | Bank fees |\n|---|---|---|---|")
        for look, parts in by_look.items():
            print(f"| {look} | " + " | ".join(f"{c} of {c + m}" + f", {w} wrong" * (w > 0) for c, m, w in parts) + " |")
    print(f"\n{('messy ' * args.messy + ('test' if args.test else 'practice')).capitalize()} statements: {len(files)}" + (" (correct rows used, Sarvam not tested)" if args.no_ai else ""))
    print("| What | Correct | Missed | Wrongly added |\n|---|---|---|---|")
    for name, (c, m, w) in (("Rows read from the PDF", rows), ("Subscriptions", subs), ("Bank fees", fees)):
        print(f"| {name} | {c} of {c + m} | {m} | {w} |")
    print(f"| Price rise and cancelled flags | {flags[0]} of {flags[1]} | {flags[1] - flags[0]} | - |")


if __name__ == "__main__":
    main()
