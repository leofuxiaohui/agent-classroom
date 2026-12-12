"""A done unit in the sidebar: its ring is full and a small check sits on it, and the number stays, so you can
still tell which unit it is. Before, it was a solid teal disc, which looked like the page you're on. No browser
here, so these read the code; scripts/uat/sidebar_done.py (UAT.md row 149) looks at it in a real one.
Run: uv run pytest -q tests/test_sidebar_done.py
"""
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server

ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def rule(sel):
    m = re.search(re.escape(sel) + r" \{([^}]*)\}", CSS)
    assert m, sel
    return m.group(1)


def test_a_done_unit_keeps_its_number_in_a_full_ring():
    disc = rule(".side nav a.done .side-n")
    assert "background: rgba(94,234,212,.16)" in disc and "color: #fff" in disc, "a faint fill, not a solid teal disc"
    ring = rule(".side nav a.done .side-n::before")
    assert "background: #5eead4" in ring and "display: none" not in ring, "the ring is drawn, full"


def test_a_small_check_sits_on_the_ring_outside_the_number():
    tick = rule(".side nav a.done .side-n::after")
    assert "position: absolute" in tick and "right: -6px" in tick and "bottom: -5px" in tick, "clear of a two-digit number"
    assert "M6 12.5l4 4L18 8" in tick, "the same check as Learn's"
    assert "box-shadow: 0 0 0 1.5px #14213d" in tick, "cut out from the sidebar behind it"
    assert ".side nav a.done:hover .side-n::after" in CSS and '.side nav a.done[aria-current="page"] .side-n::after' in CSS, \
        "the cut-out follows the row's own colour when it's hovered or the page you're on"


def test_the_number_is_still_text_and_done_still_says_so():
    page = TestClient(server.app).get("/learn/memory").text
    assert '<span class="side-n">2</span>Memory' in page, "the number stays in the page, for screen readers too"
    xp = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
    assert 'a.classList.toggle("done", done)' in xp and 'a.title = done ? "Done"' in xp
