"""Pop-up Tree Card (/tools/popup-card, workshop/popup_card.py): a free holiday toy where you decorate a tree and
fold it into a 3D pop-up card. It plays in the browser (web/tools/popup.js); these tests check the page, what search
engines read, and that the art catalog the page reads (web/tools/popup/items.json) matches the files beside it.
scripts/uat/popup_card.py (UAT row 778) plays it in a browser."""
import html
import json
import re

from fastapi.testclient import TestClient

import server
from agent.config import ROOT
from workshop import popup_card

TOOLS = ROOT / "web" / "tools"
ART = TOOLS / "popup"
client = TestClient(server.app)


def _page() -> str:
    r = client.get(popup_card.PATH)
    assert r.status_code == 200
    return r.text


def _data(page: str) -> dict:
    return json.loads(re.search(r'<script id="pc-data" type="application/json">(.*?)</script>', page, re.S).group(1))


def test_the_page_is_public_with_one_heading_its_faq_and_structured_data():
    page = _page()
    assert f"<title>{html.escape(popup_card.TITLE)} | " in page and page.count("<h1") == 1 and "<h1>Pop-up Tree Card</h1>" in page
    assert len(popup_card.TITLE) <= 60 and len(popup_card.DESCRIPTION) <= 160
    types = [json.loads(b)["@type"] for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
    assert {"WebApplication", "FAQPage", "BreadcrumbList"} <= set(types)
    for q, _ in popup_card.FAQ:
        assert f"<h3>{html.escape(q)}</h3>" in page
    assert "<noscript" in page and "{FAQ}" not in page and "<!--" not in page.split("<main", 1)[1][:200]


def test_its_stylesheet_and_script_carry_a_stamp_of_their_bytes():
    page = _page()
    for name in ("popup.css", "popup.js"):
        stamp = popup_card._stamp(TOOLS / name)
        assert f"/static/tools/{name}?v={stamp}" in page
        assert client.get(f"/static/tools/{name}?v={stamp}").status_code == 200


def test_the_catalog_names_only_files_that_exist_each_with_its_shape():
    items = popup_card.items()
    trees, cats, stickers = items["trees"], items["categories"], items["stickers"]
    assert len(trees) >= 10 and len(cats) >= 8
    ids = [x["id"] for x in trees + stickers]
    assert len(ids) == len(set(ids)), "an id is used twice"
    names = {c["id"] for c in cats}
    for x in trees + stickers:
        assert (ART / x["src"]).is_file(), x["src"]
        assert 0.2 < x["ratio"] < 5, x
        if x.get("lit"):
            assert (ART / x["lit"]).is_file(), x["lit"]
    for s in stickers:
        assert s["cat"] in names and 0.03 < s["w"] < 1, s
    assert all(any(s["cat"] == c for s in stickers) for c in names), "a tab with no stickers"


def test_the_description_counts_the_stickers_there_are():
    n = len(popup_card.items()["stickers"])
    assert f"with {n} stickers" in popup_card.DESCRIPTION


def test_the_page_carries_the_catalog_and_a_stamp_for_the_art():
    data = _data(_page())
    assert data["items"] == popup_card.items() and data["v"] == popup_card.art_version() and data["art"] == "/static/tools/popup/"
    first = data["items"]["trees"][0]["src"]
    assert client.get(f"/static/tools/popup/{first}").status_code == 200


def test_a_card_never_reaches_the_server():
    """A shared card lives after the #, so the page sends nothing: no fetch, no form, no beacon."""
    js = (TOOLS / "popup.js").read_text(encoding="utf-8")
    assert not re.search(r"\bfetch\(|XMLHttpRequest|sendBeacon|<form", js)
    assert "location.hash" in js and "localStorage" in js


def test_it_has_its_own_card_on_tools_but_stays_out_of_the_menus():
    """The owner's "Yes, list it" (2026-12-19): a card on /tools after the Gesture Tree, marked bl-toy, in the sitemap,
    with its own share picture; like the other holiday toys it isn't in the Playground menus or on the home page."""
    import seo
    from agent.config import ROOT
    from workshop import free_tools
    page = client.get("/tools").text
    cards = re.findall(r'<li(?: class="([^"]+)")?><a href="([^"]+)">', page)
    assert cards[-1] == ("bl-toy", popup_card.PATH) and len(cards) == len(free_tools.TOOLS) + len(free_tools.TOYS)
    assert "tools-popup-hero-720.webp?v=" in page and ">Make a card <" in page
    for pic in ("tools-popup-hero-720.webp", "tools-popup-hero.webp", "popup-card-og.jpg"):
        assert client.get(f"/static/art/{pic}").status_code == 200, pic
    assert popup_card.PATH not in [p for _, items in free_tools.MENU for p, *_ in items]
    assert popup_card.PATH not in (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
    assert popup_card.PATH in seo.public_pages() and f"{popup_card.PATH}</loc>" in client.get("/sitemap.xml").text
    head = _page()
    src = re.search(r'property="og:image" content="([^"]+)"', head)[1]
    assert "popup-card-og.jpg?v=" in src and 'content="summary_large_image"' in head
    assert client.get(src.removeprefix("http://testserver")).status_code == 200
