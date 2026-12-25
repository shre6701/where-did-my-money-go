"""Read a bank statement PDF into rows with Sarvam Document AI.

    python read_statement.py data/practice/statement_01.pdf

Each result is saved in cache/, so reading the same file twice costs nothing.
"""
import hashlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).parent
CACHE = HERE / "cache"
READINGS = HERE / "data" / "readings"  # Sarvam's real results for the practice statements, made by save_readings.py
FINISHED = {"completed", "partially_completed", "failed", "rejected"}

SCHEMA = {
    "type": "object",
    "properties": {
        "opening_balance": {"type": "number", "description": "Opening balance printed above the table, in INR"},
        "transactions": {
            "type": "array",
            "description": "Every row of the transaction table on every page, in the order printed. Leave out the header row.",
            "items": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "Date in the row, as YYYY-MM-DD. It is printed as DD/MM/YYYY."},
                    "description": {"type": "string", "description": "Description text exactly as printed"},
                    "debit": {"type": "number", "description": "Amount in the Withdrawal column, or 0 if it is empty"},
                    "credit": {"type": "number", "description": "Amount in the Deposit column, or 0 if it is empty"},
                    "balance": {"type": "number", "description": "Amount in the Balance column"},
                },
            },
        },
    },
}


def _number(value) -> float:
    if value in (None, ""):
        return 0.0
    return round(float(str(value).replace(",", "")), 2)


def _date(value) -> str:
    for form in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%d-%m-%y", "%d %b %Y", "%d-%b-%Y", "%d %b %y", "%d-%b-%y"):
        try:
            return datetime.strptime(str(value).strip(), form).date().isoformat()
        except ValueError:
            pass
    return str(value)  # keep what was read, so the scorer counts it as a mistake


def clean(result: dict) -> dict:
    rows = [{"date": _date(r.get("date")), "description": str(r.get("description") or "").strip(),
             "debit": _number(r.get("debit")), "credit": _number(r.get("credit")), "balance": _number(r.get("balance"))}
            for r in result.get("transactions") or []]
    return {"opening_balance": _number(result.get("opening_balance")), "transactions": rows}


def rows_that_dont_add_up(statement: dict) -> list:
    """Row numbers where the balance doesn't follow from the row before.

    Some banks print the newest row first, so the rows are tried in both directions.
    This finds reading mistakes without an answer key, so it also works on a statement nobody has checked."""
    def check(rows):
        bad, before = [], statement["opening_balance"]
        for i, r in rows:
            if abs(before - r["debit"] + r["credit"] - r["balance"]) > 0.01:
                bad.append(i)
            before = r["balance"]
        return sorted(bad)
    rows = list(enumerate(statement["transactions"]))
    return min(check(rows), check(rows[::-1]), key=len)


def _extract(name: str, content: bytes, kind: str, schema: dict, client, mode: str, wait: float) -> dict:
    job = client.doc_ai.extract(file=[(name, content, kind)], schema=json.dumps(schema), language="en-IN", mode=mode)
    for _ in range(200):
        status = client.doc_ai.get_status(job_id=job.job_id).status
        if status in FINISHED:
            break
        time.sleep(wait)
    if status != "completed":
        raise RuntimeError(f"{name}: the job ended as '{status}' (job {job.job_id})")
    return client.doc_ai.get_results(job_id=job.job_id).result


def read_own(content: bytes, kind: str, client, wait: float = 3) -> dict:
    """Someone's real statement. Banks print dates in many ways, so the schema doesn't promise one. Nothing is saved."""
    schema = json.loads(json.dumps(SCHEMA).replace(" It is printed as DD/MM/YYYY.", " Indian banks print the day before the month."))
    schema["properties"]["currency"] = {"type": "string", "description": "Three-letter code of the account's currency, such as INR"}
    name = "statement" + {"application/pdf": ".pdf", "image/png": ".png", "image/jpeg": ".jpg"}[kind]  # a file's own name can hold an account number
    result = _extract(name, content, kind, schema, client, "basic", wait)
    return {**clean(result), "currency": str(result.get("currency") or "").strip().upper()}


def cache_file(path: Path, content: bytes, mode: str = "basic") -> Path:
    key = hashlib.sha256(content + mode.encode() + json.dumps(SCHEMA).encode()).hexdigest()[:16]
    return CACHE / f"{path.stem}_{key}.json"


def fingerprint(content: bytes) -> str:
    """Changes when the PDF or the schema does. Git on Windows can change line endings, so those are ignored."""
    return hashlib.sha256(content.replace(b"\r\n", b"\n") + json.dumps(SCHEMA).encode()).hexdigest()


def reading_file(path) -> Path:
    path = Path(path)
    return READINGS / f"{path.parent.name}_{path.stem[-2:]}.json"


def read_statement(path, client=None, mode: str = "basic", wait: float = 3) -> dict:
    path = Path(path)
    content = path.read_bytes()
    saved = cache_file(path, content, mode)
    if saved.exists():
        return clean(json.loads(saved.read_text(encoding="utf-8")))
    if mode == "basic" and reading_file(path).exists():
        reading = json.loads(reading_file(path).read_text(encoding="utf-8"))
        if reading["fingerprint"] == fingerprint(content):
            return clean(reading["result"])
    if client is None:
        from dotenv import load_dotenv
        from sarvamai import SarvamAI
        load_dotenv(HERE / ".env")
        if not os.environ.get("SARVAM_API_KEY"):
            raise SystemExit("Add SARVAM_API_KEY to .env first.")
        client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"].strip())
    result = _extract(path.name, content, "application/pdf", SCHEMA, client, mode, wait)
    CACHE.mkdir(exist_ok=True)
    saved.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    return clean(result)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    s = read_statement(sys.argv[1])
    for r in s["transactions"]:
        print(f"{r['date']}  {r['debit']:>10,.2f} {r['credit']:>10,.2f} {r['balance']:>12,.2f}  {r['description']}")
    bad = rows_that_dont_add_up(s)
    print(f"\n{len(s['transactions'])} rows read. " + ("Every balance adds up." if not bad else f"Balance doesn't add up at rows {bad}."))
