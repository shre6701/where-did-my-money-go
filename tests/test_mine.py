"""mine.py changes the app, so it runs in a program of its own here. The other tests see the public version."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parents[1]
CHECK = r'''
import io, json, sys
sys.path.insert(0, ".")
import pypdf
from fastapi.testclient import TestClient
import mine, read_statement
from pathlib import Path
web = mine.web
path = Path("data/practice/statement_01.pdf")
key = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
sent, reply = [], {"now": {**key, "currency": "INR"}}
class N:
    def __init__(self, **kw): self.__dict__.update(kw)
docs = N(extract=lambda **kw: sent.append(kw) or N(job_id="j"), get_status=lambda job_id: N(status="completed"), get_results=lambda job_id: N(result=reply["now"]))
web.client = lambda: N(doc_ai=docs)
web.choose_topic = lambda q, c, language: ("subscriptions", 0.9)
def speak(text, path, c, language):
    path.write_bytes(b"x"); return path
web.speak = speak
before = set(Path("cache").glob("*")) if Path("cache").exists() else set()
site = TestClient(web.app, base_url="http://localhost:8000")
add = lambda content, password="", **kw: site.post("/api/mine", files={"file": ("ACCOUNT 1234.pdf", content)}, data={"password": password}, **kw)

assert site.get("/setup.json").json()["own"] is True
got = add(path.read_bytes()).json()
assert (got["read"], got["doubtful"], got["undated"]) == (44, 0, 0), got
assert "ACCOUNT" not in str(sent[0]["file"][0][0]) and "DD/MM/YYYY" not in sent[0]["schema"]
assert len(site.get("/api/statement/" + got["id"]).json()["rows"]) == 44
assert "3 subscriptions" in site.post("/api/ask", data={"statement": got["id"], "question": "a"}).json()["answer"]
assert site.get("/statement/" + got["id"] + ".pdf").status_code == 404

w = pypdf.PdfWriter(clone_from=str(path)); w.encrypt("", "owner", algorithm="RC4-128"); half = io.BytesIO(); w.write(half)
assert add(half.getvalue()).status_code == 200 and not pypdf.PdfReader(io.BytesIO(sent[-1]["file"][0][1])).is_encrypted
w = pypdf.PdfWriter(clone_from=str(path)); w.encrypt("abcd1234", algorithm="RC4-128"); locked = io.BytesIO(); w.write(locked); locked = locked.getvalue()
n = len(sent)
assert "locked" in add(locked).json()["detail"] and "password didn" in add(locked, "nope").json()["detail"] and len(sent) == n
assert add(locked, "abcd1234").status_code == 200 and not pypdf.PdfReader(io.BytesIO(sent[-1]["file"][0][1])).is_encrypted
assert site.get("/api/statement/" + got["id"]).status_code == 404   # the first statement is forgotten
assert add(b"hello").status_code == 422 and add(b"0" * (mine.MAX_FILE + 1)).status_code == 413
assert add(b"\x89PNG....").status_code == 200 and sent[-1]["file"][0][2] == "image/png"

rows = [dict(r) for r in key["transactions"]]; rows[5]["balance"] += 7; rows[9]["date"] = "??"
reply["now"] = {"transactions": rows}
got = add(path.read_bytes()).json(); assert got["doubtful"] == 2 and got["undated"] == 1
assert site.get("/api/statement/" + got["id"]).status_code == 200
reply["now"] = {**key, "currency": "GBP"}; assert "GBP" in add(path.read_bytes()).json()["detail"]
reply["now"] = {"transactions": []}; assert add(path.read_bytes()).status_code == 422

assert add(path.read_bytes(), headers={"origin": "https://evil.example"}).status_code == 403
assert TestClient(web.app, base_url="http://evil.example").get("/health").status_code == 403
assert (set(Path("cache").glob("*")) if Path("cache").exists() else set()) == before
print("fine")
'''


def test_your_own_statement():
    got = subprocess.run([sys.executable, "-c", CHECK], cwd=HERE, capture_output=True, text=True, encoding="utf-8")
    assert got.stdout.strip() == "fine", got.stderr[-1500:]


def test_the_public_page_has_no_upload():
    code = "import app; from fastapi.testclient import TestClient as T; s = T(app.app); print(s.post('/api/mine', files={'file': ('a', b'a')}).status_code, s.get('/setup.json').json()['own'])"
    got = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True, text=True)
    assert got.stdout.split() in (["404", "False"], ["405", "False"])
    assert "app:app" in (HERE / "render.yaml").read_text(encoding="utf-8") and "import mine" not in (HERE / "app.py").read_text(encoding="utf-8")
