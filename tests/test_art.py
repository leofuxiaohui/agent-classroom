"""The Art page (/art, workshop/art.py): the pieces that aren't about agents, the Gesture Tree and the Pop-up Tree Card,
moved off /tools (the owner, 2026-12-19). Art sits beside Playground in every bar with a box of its pieces, each shows
a screenshot of itself, and the old addresses redirect. scripts/uat/art.py checks it in a browser (UAT row 783)."""
import re

from fastapi.testclient import TestClient

import seo
import server
from agent.config import ROOT
from workshop import art, free_tools, gesture_tree, popup_card

client = TestClient(server.app)
LANDING = (ROOT / "web" / "landing.html").read_text(encoding="utf-8")


def test_the_art_page_lists_each_piece_with_a_screenshot():
    page = client.get(art.PATH).text
    assert page.count("<h1>") == 1 and "<h1>Art</h1>" in page and '<main class="bl-wrap bl-tools bl-art">' in page
    cards = re.findall(r'<li><a href="([^"]+)">', page)
    assert cards == [gesture_tree.PATH, popup_card.PATH]
    assert re.findall(r'<a class="bl-btn" href="([^"]+)">([^<]+) <span', page) == [(gesture_tree.PATH, "Play with it"), (popup_card.PATH, "Make a card")]
    for key in ("tree", "popup"):
        assert f"art-{key}-600.webp?v=" in page
        for pic in (f"art-{key}.webp", f"art-{key}-600.webp", f"art-{key}-thumb.webp", f"art-{key}-og.jpg"):
            assert client.get(f"/static/art/{pic}").status_code == 200, pic
    assert '<nav class="bl-crumb" aria-label="Breadcrumb"><a href="/">Home</a> › Art</nav>' in page
    assert '<a href="/art" aria-current="page">Art</a>' in page


def test_the_pieces_moved_off_tools_and_their_old_addresses_redirect():
    assert gesture_tree.PATH == "/art/gesture-tree" and popup_card.PATH == "/art/popup-card"
    tools = client.get("/tools").text
    assert 'href="/art/' not in re.search(r'<main class="bl-wrap bl-tools">.*?</main>', tools, re.S).group(0)
    assert len(re.findall(r"<li><a href=", tools)) == len(free_tools.TOOLS) == 7
    for old, new in art.OLD.items():
        r = client.get(old, follow_redirects=False)
        assert r.status_code == 301 and r.headers["location"] == new, old
    # a shared card lives after the #, which the browser keeps across the redirect: the server never sees it
    assert client.get("/tools/popup-card", follow_redirects=True).url.path == popup_card.PATH


def test_each_piece_says_it_is_on_art():
    for m in (gesture_tree, popup_card):
        page = client.get(m.PATH).text
        assert '<a href="/art" aria-current="page">Art</a>' in page and 'href="/tools" aria-current' not in page, m.PATH
        assert f'<a href="/">Home</a> › <a href="/art">Art</a> › {m.NAME}</nav>' in page, m.PATH
        crumbs = re.search(r'"@type": "BreadcrumbList".*?\]', page, re.S).group(0)
        assert '"name": "Art"' in crumbs and "/art" in crumbs and "Playground" not in crumbs, m.PATH
        src = re.search(r'property="og:image" content="([^"]+)"', page)[1]
        key = "tree" if m is gesture_tree else "popup"
        assert f"art-{key}-og.jpg?v=" in src and 'content="summary_large_image"' in page, m.PATH
        assert client.get(src.removeprefix("http://testserver")).status_code == 200
        for href in re.findall(r'<link rel="alternate"[^>]*href="(/[^"]+)"', page):  # every copy it points to opens
            assert client.get(href).status_code == 200, href
    assert client.get(gesture_tree.PATH).headers["permissions-policy"].startswith("camera=(self)"), "the tree still may ask for the camera"
    assert "/art/popup-card" in (ROOT / "web" / "tools" / "popup.js").read_text(encoding="utf-8"), "the saved picture's address"


def test_every_bar_has_art_with_a_box_of_its_pieces():
    want = [p for p, *_ in art.PIECES]
    for page in ("/blog", "/tools", art.PATH, gesture_tree.PATH):
        box = re.search(r'<span class="bl-dd"><a href="/art"[^>]*>Art</a><span class="bl-dd-menu">(.*?)</span></span>', client.get(page).text)
        assert box and re.findall(r'<a href="([^"]+)">', box.group(1)) == want, page
        assert box.group(1).count('class="bl-dd-t"') == 2 and "art-tree-thumb.webp?v=" in box.group(1)
    home = re.search(r'<span class="ld-dd"><a href="/art">Art</a><span class="ld-dd-menu">(.*?)</span></span>', LANDING)
    assert home and re.findall(r'<a href="([^"]+)">', home.group(1)) == want
    phone = re.search(r'<div class="ld-mtl" id="ld-atl" hidden>(.*?)</div>', LANDING)
    assert phone and re.findall(r'href="([^"]+)"', phone.group(1)) == want
    assert 'aria-controls="ld-atl" aria-label="Show the 2 art pieces">2<' in LANDING
    for p, name, _, _, key, line in art.PIECES:  # the home page says what the bar says
        assert f'<b>{name}</b><small>{line}</small>' in home.group(1) and f"art-{key}-thumb.webp" in home.group(1)
    assert all(p not in [q for q, *_ in free_tools.MENU] for p in want), "not in Playground's box"
    assert '<a href="/art">Art</a>' in seo.FOOT


def test_art_is_in_the_sitemap_and_the_old_addresses_are_not():
    pages = seo.public_pages()
    assert {art.PATH, gesture_tree.PATH, popup_card.PATH} <= set(pages)
    assert not {"/tools/gesture-tree", "/tools/popup-card"} & set(pages)
    assert f"{popup_card.PATH}</loc>" in client.get("/sitemap.xml").text
