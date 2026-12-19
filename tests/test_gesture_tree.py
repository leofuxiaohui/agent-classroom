"""Gesture Tree (/tools/gesture-tree, workshop/gesture_tree.py): a 3D Christmas tree of glowing points that you steer
with your hand through the webcam, or with the mouse. It plays in the browser (web/tools/tree.js, with three.js served
from web/tools/vendor/); these tests check the page, the camera rule it needs, that nothing loads from another site
until you ask for the hand, and that the gifts' photos are there. scripts/uat/gesture_tree.py plays it in a browser.
The spec is docs/GESTURE_TREE.md."""
import html
import json
import re

from fastapi.testclient import TestClient

import server
from agent.config import ROOT
from workshop import gesture_tree

TOOLS = ROOT / "web" / "tools"
client = TestClient(server.app)


def _get():
    r = client.get(gesture_tree.PATH)
    assert r.status_code == 200
    return r


def _data(page: str) -> dict:
    return json.loads(re.search(r'<script id="tr-data" type="application/json">(.*?)</script>', page, re.S).group(1))


def test_the_page_is_public_with_one_heading_its_faq_and_structured_data():
    page = _get().text
    assert f"<title>{html.escape(gesture_tree.TITLE)} | " in page and page.count("<h1") == 1 and "<h1>Gesture Tree</h1>" in page
    assert len(gesture_tree.DESCRIPTION) <= 160
    types = [json.loads(b)["@type"] for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
    assert {"WebApplication", "FAQPage", "BreadcrumbList"} <= set(types)
    for q, _ in gesture_tree.FAQ:
        assert f"<h3>{html.escape(q)}</h3>" in page
    assert "<noscript" in page and not re.search(r"\{(SHARE|CODE|FAQ)\}", page)


def test_only_this_page_may_ask_for_the_camera():
    """The site's default Permissions-Policy says camera=(); this page alone allows its own origin, and still no
    microphone, place or payment."""
    rule = _get().headers["permissions-policy"]
    assert "camera=(self)" in rule and "geolocation=()" in rule and "payment=()" in rule and "microphone" not in rule
    assert "camera=()" in client.get("/tools").headers["permissions-policy"]


def test_nothing_loads_from_another_site_until_you_ask_for_the_hand():
    """three.js is served from here; MediaPipe (too big for one response here) comes from its CDN, but only from
    tree_hands.js, which tree.js imports when you press Use my hand."""
    page = _get().text
    outside = re.findall(r'(?:src|href)="(https?://[^"]+)"', page.split("<main", 1)[1])
    assert all(u.startswith(("https://github.com/", "http://testserver")) for u in outside), outside
    assert (TOOLS / "vendor" / "three.module.js").is_file() and (TOOLS / "vendor" / "three.core.js").is_file()
    assert (TOOLS / "vendor" / "three-LICENSE.txt").is_file()
    js = (TOOLS / "tree.js").read_text(encoding="utf-8")
    assert "https://" not in js and "import(D.hands)" in js and "getUserMedia" not in js
    hands = (TOOLS / "tree_hands.js").read_text(encoding="utf-8")
    assert "cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@" in hands and "storage.googleapis.com/mediapipe-models/" in hands


def test_the_video_and_the_photos_never_reach_the_server():
    for name in ("tree.js", "tree_hands.js", "tree_music.js"):
        js = (TOOLS / name).read_text(encoding="utf-8")
        assert not re.search(r"\bfetch\(|XMLHttpRequest|sendBeacon|<form|WebSocket", js), name
    assert "localStorage" in (TOOLS / "tree.js").read_text(encoding="utf-8")


def test_its_files_carry_a_stamp_and_the_gifts_have_their_photos():
    page = _get().text
    for name in ("tree.css", "tree.js"):
        assert re.search(rf"/static/tools/{name}\?v=\w{{10}}", page), name
    data = _data(page)
    assert len(data["gifts"]) == 6 and [g["caption"] for g in data["gifts"]] == gesture_tree.GIFTS
    for g in data["gifts"]:
        path = g["src"].split("?", 1)[0]
        assert (TOOLS / path.removeprefix("/static/tools/")).is_file(), path
        assert client.get(g["src"]).status_code == 200
    assert client.get(data["three"]).status_code == 200 and client.get(data["hands"]).status_code == 200


def test_the_how_to_play_table_names_every_gesture_the_script_reads():
    page = _get().text
    js = (TOOLS / "tree.js").read_text(encoding="utf-8")
    for pose, words in (("Open_Palm", "Open hand"), ("Closed_Fist", "Fist"), ("Pointing_Up", "Point one finger"),
                        ("Victory", "Two fingers"), ("Thumb_Up", "Thumb up")):
        assert f'"{pose}"' in js and f"<td>{words}" in page, pose


def test_the_season_turns_after_twelfth_night():
    """Christmas from 1 December to 6 January, then a winter tree; ?season= overrides it."""
    js = (TOOLS / "tree.js").read_text(encoding="utf-8")
    assert "month === 11 || (month === 0 && day <= 6)" in js and '"Let it snow"' in js and 'get("season")' in js


def test_it_has_its_own_card_on_tools_but_stays_out_of_the_menus():
    """The owner's pick (2026-12-19): its own card on /tools, after the course tools and marked bl-toy, so row 671
    still counts seven. Like the other holiday toys it isn't in the Playground menus, and it has its own share picture."""
    import seo
    from workshop import free_tools
    page = client.get("/tools").text
    cards = re.findall(r'<li(?: class="([^"]+)")?><a href="([^"]+)">', page)
    assert cards[len(free_tools.TOOLS)] == ("bl-toy", gesture_tree.PATH) and len(cards) == len(free_tools.TOOLS) + len(free_tools.TOYS)
    assert "tools-tree-hero-720.webp?v=" in page and ">Play with it <" in page
    assert gesture_tree.PATH not in [p for _, items in free_tools.MENU for p, *_ in items]
    assert gesture_tree.PATH not in (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
    assert gesture_tree.PATH in seo.public_pages()
    head = _get().text
    src = re.search(r'property="og:image" content="([^"]+)"', head)[1]
    assert "gesture-tree-og.jpg?v=" in src and 'content="summary_large_image"' in head
    assert client.get(src.removeprefix("http://testserver")).status_code == 200
    for href in re.findall(r'<link rel="alternate"[^>]*href="(/[^"]+)"', head):  # every copy it points to opens
        assert client.get(href).status_code == 200, href


def test_esc_closes_the_photo_even_from_use_my_photo():
    """UAT row 779 found Esc did nothing once Tab reached Use my photo: the key handler skipped every key on an input
    before it looked for Esc. Esc comes first now."""
    js = (TOOLS / "tree.js").read_text(encoding="utf-8")
    keys = js[js.index('addEventListener("keydown"'):]
    assert keys.index('e.key === "Escape" && opened >= 0') < keys.index("INPUT|TEXTAREA|SELECT")


def test_the_settings_and_the_bar_fit():
    """UAT row 779: the settings panel's grid grew to its widest control and ran 13px out of its box, and on a phone
    Music and Settings, icons alone, were 42px wide. One column the panel's width, and every button 44px each way."""
    css = (TOOLS / "tree.css").read_text(encoding="utf-8")
    assert re.search(r"\.tr-set \{[^}]*grid-template-columns: minmax\(0, 1fr\)", css)
    assert re.search(r"\.tr-b \{[^}]*min-height: 44px; min-width: 44px", css)
