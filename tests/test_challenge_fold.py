"""A challenge's builders fold shows the real fix, a line at a time (workshop/challenges.py, lesson.js challengeHtml).
Each row is a line of solutions/day-N-challenge.patch, each challenge has one line that does the job, its checks name
the tests in its file, and the page and the badge endpoints carry it. The Before column is held to a real run in
tests/test_challenges.py. UAT.md row 544 walks through it in a browser.
Run: uv run pytest -q tests/test_challenge_fold.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from workshop import challenges, learn, progress

ROOT = Path(__file__).resolve().parents[1]
DAYS = sorted(challenges.CHALLENGES)


def patch_lines(day: int) -> dict[str, list[str]]:
    """The patch's lines by sign ("+", "-", " ") and the files it touches ("@"), indents taken off."""
    out = {"+": [], "-": [], " ": [], "@": []}
    for line in (ROOT / "solutions" / f"day-{day}-challenge.patch").read_text(encoding="utf-8").splitlines():
        if line.startswith("+++ b/"):
            out["@"].append(line[6:])
        elif line.startswith(("+++", "---", "@@", "diff ", "index ")):
            if line.startswith("@@"):
                out[" "].append(line.split("@@")[-1].strip())  # the hunk header names the def it sits in
        elif line[:1] in "+- ":
            out[line[0]].append(line[1:].strip())
    return out


def row_texts(day: int) -> list[tuple[str, str]]:
    rows = []
    for sign, text, _ in challenges.CHALLENGES[day]["diff"]:
        rows.append((sign, "".join(t for t, _ in text) if isinstance(text, list) else text))
    return rows


@pytest.mark.parametrize("day", DAYS)
def test_every_row_is_a_line_of_its_patch(day):
    lines = patch_lines(day)
    for sign, text in row_texts(day):
        if sign == "…":
            continue
        t = text.strip()
        if sign == "@":
            assert t in lines["@"], f"Day {day}: the patch doesn't touch {t}"
        elif sign == " ":  # a line the fix keeps: in the patch's context, or in the file it touches
            files = "\n".join((ROOT / f).read_text(encoding="utf-8") for f in lines["@"] if (ROOT / f).exists())
            assert any(t in l for l in lines[" "]) or t in files, f"Day {day}: {t!r} isn't next to the fix"
        else:
            code = re.sub(r"\s+#.*$", "", t) if not t.startswith("#") else t
            assert any(l == t or re.sub(r"\s+#.*$", "", l) == code or (t.endswith("…") and l.startswith(t[:-1]))
                       for l in lines[sign]), f"Day {day}: {sign}{t!r} isn't a line of its patch"


@pytest.mark.parametrize("day", DAYS)
def test_each_challenge_has_one_line_that_does_the_job(day):
    page = challenges.for_page(day)
    assert sum(g["right"] for g in page["glosses"]) == 1
    keys = {r["k"] for r in page["rows"] if r.get("k") is not None} | {
        p["k"] for r in page["rows"] if isinstance(r["t"], list) for p in r["t"] if p["k"] is not None}
    assert keys == set(range(len(page["glosses"]))), "every gloss belongs to a row you can tap"
    assert len(page["glosses"]) >= 2, "the right line and at least one near miss"
    for g in page["glosses"]:
        assert g["right"] or g["g"].startswith(("Not this one", "Not these", "Close")), g["g"]


@pytest.mark.parametrize("day", DAYS)
def test_the_checks_name_every_test_in_its_file_once(day):
    f = challenges.test_file(day)
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", f],
                         cwd=ROOT, capture_output=True, text=True, timeout=120).stdout
    names = [l.split("::", 1)[1] for l in out.splitlines() if "::" in l]
    assert names, out
    claimed = [n for n in names for keys, _, _ in challenges.CHALLENGES[day]["checks"]
               if any(n == k or n.startswith(k + "[") for k in keys)]
    assert sorted(claimed) == sorted(names)
    c = challenges.CHALLENGES[day]
    assert not all(before for _, _, before in c["checks"]), "something fails before the fix"


@pytest.mark.parametrize("day", DAYS)
def test_the_brief_says_where_what_and_done_when(day):
    page = challenges.for_page(day)
    assert page["test"] == challenges.test_file(day) and (ROOT / page["test"]).exists()
    lines = page["copy"].splitlines()
    assert [l.split(":")[0] for l in lines[1:]] == ["Where", "What", "Done when"]
    assert f"uv run pytest {page['test']} passes" in page["copy"] and "<" not in page["copy"]


def test_each_page_carries_only_its_own_challenges():
    client = TestClient(server.app)
    for unit in ("fix", "prove", "loop"):
        text = client.get(f"/learn/{unit}").text
        data = json.loads(re.search(r"window\.CHALLENGES = (.*?);</script>", text).group(1))
        assert sorted(int(d) for d in data) == sorted(d for d, (u, _) in learn.CHALLENGE.items() if u == unit)
        assert "</script" not in re.search(r"window\.CHALLENGES = (.*?);</script>", text).group(1)


@pytest.fixture
def fresh(tmp_path, monkeypatch):
    monkeypatch.setattr(progress, "PROGRESS_FILE", tmp_path / "progress.json")
    return TestClient(server.app)


def test_finding_the_line_earns_the_badge_once(fresh):
    assert fresh.get("/api/progress/challenge/3").json()["found"] is False
    first = fresh.post("/api/progress/challenge/3").json()
    assert first["found"] and [b["key"] for b in first["new_badges"]] == ["challenge-3"]
    assert first["badges_total"] >= first["badges_earned"] >= 1
    again = fresh.post("/api/progress/challenge/3").json()
    assert again["found"] and again["new_badges"] == []
    assert fresh.get("/api/progress/challenge/3").json()["found"] is True
    assert fresh.get("/api/progress/challenge/4").json()["found"] is False


@pytest.mark.parametrize("day", [0, 9])
def test_a_day_with_no_challenge_is_404(fresh, day):
    assert fresh.get(f"/api/progress/challenge/{day}").status_code == 404
    assert fresh.post(f"/api/progress/challenge/{day}").status_code == 404


def test_copy_the_brief_is_its_own_small_pill():
    """Copy the brief is a .ch-copybtn pill with an icon, not a .du-go (every skin makes those 17px, !important)."""
    js = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    btn = js[js.index('<p class="ch-copy">'):js.index("</p>", js.index('<p class="ch-copy">'))]
    assert 'class="ch-copybtn" data-copy' in btn and "<svg" in btn and "du-go" not in btn
    assert ".ch-copybtn {" in css and ".ch-copybtn.done {" in css and "ch-copybtn" not in (ROOT / "web" / "skins.css").read_text(encoding="utf-8")
