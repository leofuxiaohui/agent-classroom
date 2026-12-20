"""A tap on the phone's tab bar (Learn, Store, Agent, Watch, You) or a tab's pages (Website, CRM, Help desk) took 0.4 to
1.2 s to show the next page on the hosted site (the owner, 2026-12-20). What each fix keeps true; UAT row 803 times it."""
import hashlib
import re
import shutil

from fastapi.testclient import TestClient

import server
from agent import telemetry
from agent.config import ROOT
from workshop import coach


def test_a_units_minutes_are_worked_out_once_per_file(tmp_path, monkeypatch):
    """Learn and You list every unit's minutes: parsing 24 unit files took 110 to 160 ms a load (most of their wait)."""
    (tmp_path / "web" / "learn").mkdir(parents=True)
    f = tmp_path / "web" / "learn" / "loop.html"
    shutil.copy(ROOT / "web" / "learn" / "loop.html", f)
    monkeypatch.setattr(coach, "ROOT", tmp_path)
    first = coach.lesson_minutes("loop")
    hits = coach._lesson_minutes.cache_info().hits
    assert coach.lesson_minutes("loop") == first and coach._lesson_minutes.cache_info().hits == hits + 1, "read again"
    assert coach.unit_minutes("loop") == coach.unit_minutes("loop") and coach.lesson_ids("loop") == coach.lesson_ids("loop")
    # a changed unit file is read again: its first lesson grows by 400 words
    src = f.read_text(encoding="utf-8")
    body = re.search(r'body: \(\) => `<p>', src)
    f.write_text(src[:body.end()] + "word " * 400 + src[body.end():], encoding="utf-8")
    assert coach.lesson_minutes("loop")[0] >= first[0] + 2, (first, coach.lesson_minutes("loop"))


def test_files_without_their_hash_are_checked_against_vercels_cdn_not_the_function():
    c = TestClient(server.app)
    r = c.get("/static/art/penny.svg")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-cache", "the browser still checks it every load (2026-12-13)"
    assert r.headers["vercel-cdn-cache-control"] == "max-age=31536000", "but Vercel's CDN answers, not the Python function"
    again = c.get("/static/art/penny.svg", headers={"If-None-Match": r.headers["etag"]})
    assert again.status_code == 304 and again.headers["vercel-cdn-cache-control"] == "max-age=31536000"
    kept = c.get(server.asset("style.css"))
    assert kept.headers["cache-control"] == server.KEEP and "vercel-cdn-cache-control" not in kept.headers
    assert "vercel-cdn-cache-control" not in c.get("/static/art/no-such-file.svg").headers, "a 404 is never kept"


def test_telemetry_is_stamped_with_its_hash():
    """Its time was the same for every file on Vercel (?v=1540000000), so it was never kept."""
    token = telemetry.COUNTED.set(True)
    try:
        v = re.search(r'telemetry\.js\?v=(\w+)"', telemetry.tags()).group(1)
    finally:
        telemetry.COUNTED.reset(token)
    assert v == hashlib.sha1((ROOT / "web" / "telemetry.js").read_bytes()).hexdigest()[:10]
    assert server._current("/static/telemetry.js", v), "so the server keeps it a year (KEEP)"


def test_a_tab_starts_loading_when_the_finger_lands():
    c = TestClient(server.app)
    for path in ("/units", "/shop", "/agent", "/traces", "/you", "/crm", "/desk"):
        page = c.get(path).text
        assert server.PREFETCH in page and page.index(server.PREFETCH) < page.index("</head>"), path
    rules = re.search(r'<script type="speculationrules">(.*?)</script>', server.PREFETCH).group(1)
    import json
    assert json.loads(rules) == {"prefetch": [{"where": {"selector_matches": ".tabs a, .seg a"}, "eagerness": "moderate"}]}


def test_a_tapped_tab_turns_current_at_once():
    js = (ROOT / "web" / "touch.js").read_text(encoding="utf-8")
    assert 'addEventListener("touchstart", () => {}, { passive: true })' in js, "iOS shows :active only with a touch listener"
    assert 'closest?.(".tabs a, .seg a")' in js and 'a.setAttribute("aria-current", "page")' in js
    assert 'addEventListener("pageshow"' in js, "back to a kept page: its own tab is current again"
