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
read = lambda number: site.post(f"/api/mine/{number}/read")
def fresh(content, password=""):
    mine.known.clear()
    number = add(content, password).json()["id"]
    return number, read(number)

assert site.get("/setup.json").json()["own"] is True
number = add(path.read_bytes()).json()["id"]
assert sent == [] and site.get(f"/mine/{number}/page.jpg").content[:2] == b"\xff\xd8" and site.get(f"/mine/{number}/file").content[:4] == b"%PDF"  # shown before Sarvam sees it
assert read(number).json() == {"read": 44, "doubtful": 0, "undated": 0}
assert "ACCOUNT" not in str(sent[0]["file"][0][0]) and "DD/MM/YYYY" not in sent[0]["schema"]
assert len(site.get("/api/statement/" + number).json()["rows"]) == 44
assert "3 subscriptions" in site.post("/api/ask", data={"statement": number, "question": "a"}).json()["answer"]

again = add(path.read_bytes()).json()["id"]
assert read(again).json()["read"] == 44 and len(sent) == 1  # the same file is not paid for twice
assert site.get("/api/statement/" + number).status_code == site.get(f"/mine/{number}/file").status_code == 404  # the first one is forgotten

w = pypdf.PdfWriter(clone_from=str(path)); w.encrypt("", "owner", algorithm="RC4-128"); half = io.BytesIO(); w.write(half)
assert fresh(half.getvalue())[1].status_code == 200 and not pypdf.PdfReader(io.BytesIO(sent[-1]["file"][0][1])).is_encrypted
locked, n = Path("data/bank_style/locked.pdf").read_bytes(), len(sent)
assert b"AESV3" in locked
for password, words in (("", "locked"), ("nope", "password didn")):
    got = add(locked, password); assert got.status_code == 423 and words in got.json()["detail"]
assert len(sent) == n and fresh(locked, "sample2026")[1].status_code == 200 and not pypdf.PdfReader(io.BytesIO(sent[-1]["file"][0][1])).is_encrypted

photo = Path("data/bank_style/photo.jpg").read_bytes()
fresh(photo); assert sent[-1]["file"][0][1:] == (photo, "image/jpeg")
from PIL import Image
sideways, exif = io.BytesIO(), Image.Exif(); exif[0x0112] = 6; exif[0x010F] = "PHONE"; Image.new("RGB", (40, 20)).save(sideways, "JPEG", exif=exif)
fresh(sideways.getvalue()); out = Image.open(io.BytesIO(sent[-1]["file"][0][1])); assert out.size == (20, 40) and not out.getexif()
assert add(b"hello").status_code == add(b"\x89PNG....").status_code == 422 and add(b"0" * (mine.MAX_FILE + 1)).status_code == 413

working, broken = docs.extract, True
def extract(**kw):
    if broken: raise RuntimeError("secret detail")
    return working(**kw)
docs.extract = extract
number, got = fresh(path.read_bytes()); assert got.status_code == 502 and "secret" not in got.text and "still here" in got.text
broken = False; assert read(number).status_code == 200  # tried again without the file

rows = [dict(r) for r in key["transactions"]]; rows[5]["balance"] += 7; rows[9]["date"] = "??"
reply["now"] = {"transactions": rows}
number, got = fresh(path.read_bytes()); assert (got.json()["doubtful"], got.json()["undated"]) == (2, 1)
assert site.get("/api/statement/" + number).status_code == 200
reply["now"] = {**key, "currency": "GBP"}; assert "GBP" in fresh(path.read_bytes())[1].json()["detail"]
reply["now"] = {"transactions": []}; assert fresh(path.read_bytes())[1].status_code == 422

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
