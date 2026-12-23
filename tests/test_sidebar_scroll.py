"""The sidebar keeps its place when you click a link in it. Each link loads a new page, which used to draw the long
sidebar from the top again, so a unit near the bottom (Releases, Monitoring) jumped out of sight. No browser here,
so these read the code; scripts/uat/sidebar_scroll.py (UAT.md row 148) clicks through it in a real one.
Run: uv run pytest -q tests/test_sidebar_scroll.py
"""
from pathlib import Path

from fastapi.testclient import TestClient

import server

ROOT = Path(__file__).resolve().parents[1]
XP = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
SIDE = XP.split("function side()", 1)[1].split("\n  }\n", 1)[0]


def test_the_sidebar_saves_its_scroll_as_you_leave_and_puts_it_back():
    assert 'addEventListener("pagehide"' in SIDE, "saved as the page goes, whatever link took you away"
    assert 'sessionStorage.setItem("side.y"' in SIDE and 'sessionStorage.getItem("side.y")' in SIDE, "this tab only"
    assert "offsetTop" in SIDE, "saved from the top of the menu: the Continue card above it isn't on every page"
    assert SIDE.count("try {") >= 2, "sessionStorage can be blocked"


def test_a_page_reached_another_way_brings_its_own_link_into_view_above_ask_kai():
    assert 'aria-current="page"' in SIDE and ".kai-ask" in SIDE, "Ask Kai sits at the foot and can cover a link"
    assert "scrollIntoView" not in SIDE, "that would scroll the page too, not just the sidebar"


def test_every_workshop_page_restores_it_after_the_xp_and_continue_cards_are_drawn():
    assert "side," in XP.split("return { LEVELS", 1)[1]
    page = TestClient(server.app).get("/learn/change").text
    assert "XP.lessons(); XP.draw(); XP.cont(); XP.side();" in page, "after the cards that change the sidebar's height"


def test_the_tab_on_its_edge_hides_the_menu_on_every_workshop_page():
    """The menu's tab (2026-12-22, a more immersive page): UAT.md rows 878 and 879, scripts/uat/side_tab.py."""
    c = TestClient(server.app)
    for path in ("/shop", "/units", "/learn/change", "/traces"):
        page = c.get(path).text
        head, body = page.split("</head>", 1)
        assert 'localStorage.getItem("site.side")==="off"' in head, f"{path}: set before the page paints, so the menu never flashes"
        assert 'class="side" id="side-menu"' in body and 'id="side-tab" aria-expanded="true" aria-controls="side-menu"' in body, path
        assert body.index('id="side-menu"') < body.index("</aside>") < body.index('id="side-tab"') < body.index("<main>"), "outside the menu it hides"
    assert "side-tab" not in c.get("/").text, "the landing page has no sidebar"


def test_a_hidden_menu_keeps_its_scroll_and_comes_back_for_a_tour():
    assert "if (!el.offsetWidth) return;" in SIDE, "a hidden menu's scroll is 0: saving it would lose your place"
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    hide = 'html[data-side="off"] body:not(.touring) > .side { display: none; }'
    assert hide in css, "a tour points at things in the menu"
    assert css.rindex("@media", 0, css.index(hide)) == css.index("@media (min-width: 861px) {\n  html[data-side"), "a phone keeps its top bar"
