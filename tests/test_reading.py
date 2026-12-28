import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import make_statements
import read_statement as rs


def fake_client(result, last_status="completed", seen=None):
    """The real Sarvam library talking to a stand-in server."""
    from sarvamai import SarvamAI
    statuses = ["running", last_status]
    usage = {"pages_processed": 1, "pages_total": 1, "pages_succeeded": 1, "pages_failed": 0}

    def answer(request):
        if seen is not None:
            seen.append((request.method, request.url.path, request.read()))
        base = {"job_id": "j1", "usage": usage, "created_at": "x", "updated_at": "x"}
        if request.url.path.endswith("/extract"):
            return httpx.Response(200, json={**base, "run_id": "r1", "status": "pending"})
        if request.url.path.endswith("/status"):
            return httpx.Response(200, json={**base, "status": statuses.pop(0), "documents": []})
        return httpx.Response(200, json={**base, "type": "extract", "status": "completed", "result": result, "annotations": {}, "version": 1})
    return SarvamAI(api_subscription_key="test", httpx_client=httpx.Client(transport=httpx.MockTransport(answer)))


@pytest.fixture
def pdf(tmp_path, monkeypatch):
    monkeypatch.setattr(rs, "CACHE", tmp_path / "cache")
    s = make_statements.build(1)
    make_statements.write_pdf(s, tmp_path / "a.pdf")
    return tmp_path / "a.pdf", s


def test_reads_a_statement_and_saves_it_so_the_second_read_is_free(pdf):
    path, s = pdf
    seen = []
    client = fake_client({"opening_balance": s["opening_balance"], "transactions": s["transactions"]}, seen=seen)
    first = rs.read_statement(path, client, wait=0)
    calls = len(seen)
    assert first["transactions"] == s["transactions"] and rs.rows_that_dont_add_up(first) == []
    assert rs.read_statement(path, client, wait=0) == first and len(seen) == calls
    assert b"Withdrawal column" in seen[0][2] and b"%PDF" in seen[0][2]


def test_a_failed_job_is_an_error_and_is_not_saved(pdf):
    with pytest.raises(RuntimeError, match="failed"):
        rs.read_statement(pdf[0], fake_client({}, last_status="failed"), wait=0)
    assert not rs.CACHE.exists()


def test_cleans_commas_blanks_and_dates():
    got = rs.clean({"opening_balance": "1,000.50", "transactions": [
        {"date": "05/09/2026", "description": " X ", "debit": "1,200.00", "credit": None, "balance": ""}]})
    assert got == {"opening_balance": 1000.5, "transactions": [
        {"date": "2026-09-05", "description": "X", "debit": 1200.0, "credit": 0.0, "balance": 0.0}]}


def test_the_balance_check_finds_a_misread_amount():
    s = json.loads(json.dumps(make_statements.build(3)))
    s["transactions"][5]["debit"] += 100
    assert rs.rows_that_dont_add_up(s) == [5]


def test_every_statement_in_the_answer_key_adds_up():
    for seed in [*range(1, 11), *range(101, 121)]:
        s = make_statements.build(seed)
        assert rs.rows_that_dont_add_up(s) == []
        assert min(r["balance"] for r in s["transactions"]) > 0


def test_the_balance_check_copes_with_newest_first():
    s = json.loads(json.dumps(make_statements.build(3)))
    s["transactions"].reverse()
    assert rs.rows_that_dont_add_up(s) == []
    s["transactions"][5]["debit"] += 100
    assert rs.rows_that_dont_add_up(s) == [5]


def test_every_messy_answer_key_adds_up():
    files = sorted(Path(__file__).parents[1].glob("data/messy_practice/*.json"))
    assert len(files) == 9  # the ones kept back stay closed
    for f in files:
        assert rs.rows_that_dont_add_up(json.loads(f.read_text(encoding="utf-8"))) == [], f


def test_saved_readings_need_no_sarvam_but_only_for_the_same_file(pdf, tmp_path, monkeypatch, capsys):
    import save_readings
    path, s = pdf
    monkeypatch.setattr(rs, "HERE", tmp_path)
    monkeypatch.setattr(rs, "READINGS", tmp_path / "data" / "readings")
    folder = tmp_path / "data" / "practice"
    folder.mkdir(parents=True)
    copy = folder / "statement_01.pdf"
    copy.write_bytes(path.read_bytes())
    rs.read_statement(copy, fake_client({"opening_balance": 5, "transactions": s["transactions"]}))
    save_readings.main()
    assert "1 from cache, 0 new" in capsys.readouterr().out and rs.reading_file(copy).name == "practice_01.json"
    monkeypatch.setattr(rs, "CACHE", tmp_path / "empty")
    assert rs.read_statement(copy, client="not used")["opening_balance"] == 5
    copy.write_bytes(copy.read_bytes() + b"\n%changed")
    with pytest.raises(AttributeError):  # another file: it asks Sarvam, and this client can't
        rs.read_statement(copy, client="not used")


def test_the_saved_readings_match_the_statements():
    files = sorted(rs.READINGS.glob("*.json"))
    assert not any("test" in f.name for f in files)
    for f in files:
        folder, number = f.stem.rsplit("_", 1)
        content = (rs.HERE / "data" / folder / f"statement_{number}.pdf").read_bytes()
        assert json.loads(f.read_text(encoding="utf-8"))["fingerprint"] == rs.fingerprint(content)
