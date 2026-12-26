"""Keep what Sarvam read from the 22 practice statements in the repo, so the web page opens them at once.

    python save_readings.py

It copies the real results from cache/. A statement that isn't there is read by Sarvam now, which costs credits.
Nothing is corrected: if Sarvam misread a row, the mistake is saved too. The test sets are left alone.
"""
import json

import read_statement as rs


def main():
    client, total, copied = None, 0, 0
    rs.READINGS.mkdir(parents=True, exist_ok=True)
    for folder in ("practice", "messy_practice", "owed_practice"):
        for pdf in sorted((rs.HERE / "data" / folder).glob("*.pdf")):
            target, content, total = rs.reading_file(pdf), pdf.read_bytes(), total + 1
            target.unlink(missing_ok=True)  # so the result comes from Sarvam, not from an older copy
            before = rs.cache_file(pdf, content).exists()
            if not before and client is None:
                from voice import connect
                client = connect()
            statement = rs.read_statement(pdf, client)
            result = json.loads(rs.cache_file(pdf, content).read_text(encoding="utf-8"))
            target.write_text(json.dumps({"fingerprint": rs.fingerprint(content), "result": result}, ensure_ascii=False, indent=1), encoding="utf-8")
            copied += before
            print(f"{folder}/{pdf.name}: {len(statement['transactions'])} rows, " + ("from cache" if before else "read by Sarvam now"))
    print(f"\nSaved {total} readings in data/readings: {copied} from cache, {total - copied} new.")


if __name__ == "__main__":
    main()
