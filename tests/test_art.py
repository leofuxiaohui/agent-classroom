"""The Art page (/art, workshop/art.py): the pieces that aren't about agents, the Gesture Tree, the Starlight Tree, the
Christmas card maker, moved off /tools (the owner, 2026-12-19; the last two the same evening). Art sits beside Playground in every bar with a box of its pieces, each shows
a screenshot of itself, and the old addresses redirect. The Pop-up Tree Card came off the site the same day (the owner:
"remove this from the website"): its addresses land on /art. scripts/uat/art.py checks it in a browser (UAT row 783)."""
import re

from fastapi.testclient import TestClient

import seo
import server
from agent.config import ROOT
from workshop import art, free_tools, gesture_tree, holiday_card, paper_wonderland, starlight

client = TestClient(server.app)
LANDING = (ROOT / "web" / "landing.html").read_text(encoding="utf-8")


def test_the_art_page_lists_each_piece_with_a_screenshot():
    page = client.get(art.PATH).text
    assert page.count("<h1>") == 1 and "<h1>Art</h1>" in page and '<main class="bl-wrap bl-tools bl-art">' in page
    cards = re.findall(r'<li><a href="([^"]+)">', page)
    assert cards == [gesture_tree.PATH, starlight.PATH, holiday_card.PATH, paper_wonderland.PATH], "the two trees, the card maker, then Wonderland"
    assert re.findall(r'<a class="bl-btn" href="([^"]+)">([^<]+) <span', page) == [
        (gesture_tree.PATH, "Play with it"), (starlight.PATH, "Play with it"), (holiday_card.PATH, "Design a card"), (paper_wonderland.PATH, "Play it")]
    assert "art-starlight-og.jpg?v=" in re.search(r'property="og:image" content="([^"]+)"', page)[1]
    for key in ("tree", "starlight", "card", "wonderland"):
        assert f"art-{key}-600.webp?v=" in page
        own = ("holiday-cards.jpg",) if key == "card" else (f"art-{key}-og.jpg",)  # the card maker keeps its own share picture
        for pic in (f"art-{key}.webp", f"art-{key}-600.webp", f"art-{key}-thumb.webp", *own):
            assert client.get(f"/static/art/{pic}").status_code == 200, pic
    assert '<nav class="bl-crumb" aria-label="Breadcrumb"><a href="/">Home</a> › Art</nav>' in page
    assert '<a href="/art" aria-current="page">Art</a>' in page


def test_the_pieces_moved_off_tools_and_their_old_addresses_redirect():
    assert gesture_tree.PATH == "/art/gesture-tree" and starlight.PATH == "/art/starlight-tree" and holiday_card.PATH == "/art/christmas-card"
    assert set(art.OLD) == {"/tools/gesture-tree", "/tools/popup-card", "/art/popup-card", "/tools/starlight-tree", "/tools/christmas-card"}
    tools = client.get("/tools").text
    assert 'href="/art/' not in re.search(r'<main class="bl-wrap bl-tools">.*?</main>', tools, re.S).group(0)
    assert len(re.findall(r"<li><a href=", tools)) == len(free_tools.TOOLS) == 7
    for old, new in art.OLD.items():
        r = client.get(old, follow_redirects=False)
        assert r.status_code == 301 and r.headers["location"] == new, old
    # a shared card lives after the #, which the browser keeps across the redirect: the server never sees it
    assert client.get("/tools/christmas-card", follow_redirects=True).url.path == holiday_card.PATH
    main = re.search(r'<main class="bl-wrap bl-tools">.*?</main>', tools, re.S).group(0)
    assert 'class="tools-heading"' not in main and "Starlight" not in main, "the Playground's title has no holiday buttons now"


def test_the_pop_up_tree_card_is_gone_and_its_addresses_land_on_art():
    for old in ("/art/popup-card", "/tools/popup-card"):
        assert client.get(old, follow_redirects=False).headers["location"] == art.PATH, old
        assert client.get(old).text.count("<h1>Art</h1>") == 1, old
    assert not (ROOT / "web" / "tools" / "popup.js").exists() and not (ROOT / "web" / "art" / "art-popup.webp").exists()
    assert "Pop-up Tree Card" not in client.get(art.PATH).text and "/art/popup-card" not in LANDING
    assert "/art/popup-card" not in client.get("/sitemap.xml").text


def test_the_card_makers_catalog_names_only_files_that_exist():
    """The card maker draws its trees and ornaments from web/tools/popup/ (scripts/make_popup_art.py), which outlived
    the Pop-up Tree Card that first used them."""
    items = holiday_card.items()
    trees, cats, stickers = items["trees"], items["categories"], items["stickers"]
    assert len(trees) >= 10 and len(cats) >= 8
    ids = [x["id"] for x in trees + stickers]
    assert len(ids) == len(set(ids)), "an id is used twice"
    for x in trees + stickers:
        assert (holiday_card.ART / x["src"]).is_file(), x["src"]
        if x.get("lit"):
            assert (holiday_card.ART / x["lit"]).is_file(), x["lit"]
    first = trees[0]["src"]
    assert client.get(f"/static/tools/popup/{first}?v={holiday_card.art_version()}").status_code == 200
    assert f'"v":"{holiday_card.art_version()}"' in client.get(holiday_card.PATH).text


def test_each_piece_says_it_is_on_art():
    for m in (gesture_tree,):
        page = client.get(m.PATH).text
        assert '<a href="/art" aria-current="page">Art</a>' in page and 'href="/tools" aria-current' not in page, m.PATH
        assert f'<a href="/">Home</a> › <a href="/art">Art</a> › {m.NAME}</nav>' in page, m.PATH
        crumbs = re.search(r'"@type": "BreadcrumbList".*?\]', page, re.S).group(0)
        assert '"name": "Art"' in crumbs and "/art" in crumbs and "Playground" not in crumbs, m.PATH
        src = re.search(r'property="og:image" content="([^"]+)"', page)[1]
        assert "art-tree-og.jpg?v=" in src and 'content="summary_large_image"' in page, m.PATH
        assert client.get(src.removeprefix("http://testserver")).status_code == 200
        for href in re.findall(r'<link rel="alternate"[^>]*href="(/[^"]+)"', page):  # every copy it points to opens
            assert client.get(href).status_code == 200, href
    assert client.get(gesture_tree.PATH).headers["permissions-policy"].startswith("camera=(self)"), "the tree still may ask for the camera"


def test_the_starlight_tree_and_the_card_maker_say_they_are_on_art():
    tree, card = client.get(starlight.PATH).text, client.get(holiday_card.PATH).text
    for page in (tree, card):
        crumbs = re.search(r'"@type": "BreadcrumbList".*?\]', page, re.S).group(0)
        assert '"name": "Art"' in crumbs and "Playground" not in crumbs
    assert '<a href="/art" class="pill">' in tree and 'href="/tools"' not in tree, "the tree's back button goes to Art"
    assert "art-starlight-og.jpg?v=" in tree and 'content="summary_large_image"' in tree
    assert client.get(starlight.PATH).headers["permissions-policy"].startswith("camera=(self)"), "it still may ask for the camera"
    assert '<a href="/art" class="art-back"' in card and 'href="/tools"' not in card, "the card maker's back button goes to Art"
    assert "holiday-cards.jpg?v=" in card, "a generic share picture: a shared card's link can hold names"


def test_the_card_maker_is_full_screen_like_the_starlight_tree():
    """The owner, 2026-12-19: the editor opens expanded, with no site bar, crumb, title, FAQ or Expand button; Art,
    Undo and Redo float on the card's scene (UAT row 785)."""
    card = client.get(holiday_card.PATH).text
    assert '<body class="expanded">' in card, "expanded before the scripts run, so nothing jumps"
    for gone in ('class="bl-bar', 'class="bl-foot', 'class="bl-crumb', 'class="notes"', 'id="expand"', "<details>"):
        assert gone not in card, gone
    assert '<h1 class="sr">Pop-up Christmas card maker</h1>' in card, "a name for screen readers and search, not seen"
    head = re.search(r'<header class="maker-head">(.*?)</header>', card, re.S).group(1)
    assert head.index('class="art-back"') < head.index('id="undoBtn"') < head.index('id="redoBtn"')
    js, css = ((ROOT / "web/tools" / f).read_text(encoding="utf-8") for f in ("card.js", "card.css"))
    assert "expandWorkspace" not in js and 'classList.toggle("expanded",!play)' in js, "always expanded while editing"
    assert '"--sheet"' in js and "var(--sheet" in css, "a phone's card keeps clear of the editor sheet"
    assert "body.expanded #edit {\n  position: absolute;" in css, "the editor floats on the scene"


def test_the_card_makers_tabs_looks_snow_and_lettering():
    """The owner, 2026-12-20: a clearer open tab, six ready-made looks, more snowfall with a really large flake, and
    more lettering that looks the same everywhere (UAT row 789)."""
    tools = ROOT / "web/tools"
    js, art_js, css, share, stage, fonts = ((tools / f).read_text(encoding="utf-8") for f in
                                            ("card.js", "card-art.js", "card.css", "card-share.js", "card-stage.js", "card-fonts.js"))
    assert "#maker .tabs button[aria-pressed=true] { background: #116556; color: #fff;" in css, "the open tab is solid green"
    looks = re.search(r"const designs = \[(.*?)\];", js, re.S).group(1)
    assert re.findall(r'name: "([^"]+)"', looks) == ["Sugarplum", "Evergreen", "Midnight", "Winterberry", "Gingerbread", "Nutcracker"]
    # flake sizes and amounts keep their link indexes: Small, Medium, Large stay 0 to 2, so old links still open
    sizes = [float(x) for x in re.search(r"const snowSizes = \[([^\]]+)\]", art_js).group(1).split(",")]
    assert sizes[:2] == [.55, 1] and sizes[2] >= 4.8 and sizes[3] < sizes[0] and sizes[4] > 1.4 * sizes[2]  # Large doubled again, 2026-12-20
    assert re.search(r"const snowAmounts = \[1,", art_js), "an old link, with no amount, reads as Steady"
    assert "snow: true, snowSize: 0, snowAmount: 0," in js, "a new card starts with Small, Steady snow (the owner, 2026-12-20)"
    html = (tools / "card.html").read_text(encoding="utf-8")
    # the lettering sits right under the greeting it styles; one Share menu holds the link, the picture, the playable
    # card and Recipient view; a phone isn't offered the playable file, which it can't run (UAT row 798)
    assert re.search(r'id="greeting"[^>]*></label>\s*<h2 id="letteringTitle">Greeting lettering</h2>\s*<div class="choices" id="fonts"', html)
    menu = re.search(r'<div id="shareMenu".*?</div>', html, re.S).group(0)
    assert re.findall(r'<button id="(\w+)" role="menuitem"', menu) == ["shareCard", "download", "keepsake", "seeRecipient"]
    assert 'id="keepsake"' not in html.split('id="saveDialog"')[1], "the picture dialog only saves the picture"
    assert 'matchMedia("(hover: none) and (pointer: coarse)")' in share
    assert "const data = [7," in share and "snowAmount=0] = data" in share and "(data[0]>=7 ? 1 : 0)" in share
    page = client.get(holiday_card.PATH).text
    assert page.index("card-fonts.js") < page.index("card-art.js"), "the font loader comes first"
    assert page.count('data-snow="snowSize"') == 5 and page.count('data-snow="snowAmount"') == 3 and 'id="snowSize"' not in page
    # the web lettering: each font named in card-art.js is a woff2 in web/tools/fonts, with its license beside it
    files = dict(re.findall(r'"([A-Z][\w ]+)": "([a-z-]+)"', fonts.split("const styles")[0]))
    stacks = re.findall(r"\[\"\w+\", \"'([^']+)'", art_js)
    assert set(files) == {f for f in stacks if f in files} and len(files) == 5, (files, stacks)
    licence = (tools / "fonts/OFL.txt").read_text(encoding="utf-8")
    for name, stem in files.items():
        assert (tools / f"fonts/{stem}.woff2").read_bytes()[:4] == b"wOF2", stem
        assert f"{stem}.woff2: Copyright" in licence
    assert "SIL OPEN FONT LICENSE Version 1.1" in licence
    assert "await CardFonts.load(" in stage and "CardFonts.faces(xml)" in stage, "the 3D card and pictures carry the font"
    assert "window.CardFontData=" in share, "a saved, playable card carries its font"
    # the sender trying Recipient view keeps Back on a phone
    assert "body.awaiting:not(.sender-view) #maker #playTop #personal" in css and '"sender-view"' in js


def test_every_bar_has_art_with_a_box_of_its_pieces():
    want = [p for p, *_ in art.PIECES]
    for page in ("/blog", "/tools", art.PATH, gesture_tree.PATH):
        box = re.search(r'<span class="bl-dd"><a href="/art"[^>]*>Art</a><span class="bl-dd-menu">(.*?)</span></span>', client.get(page).text)
        assert box and re.findall(r'<a href="([^"]+)">', box.group(1)) == want, page
        assert box.group(1).count('class="bl-dd-t"') == len(art.PIECES) == 4 and "art-tree-thumb.webp?v=" in box.group(1)
    home = re.search(r'<span class="ld-dd"><a href="/art">Art</a><span class="ld-dd-menu">(.*?)</span></span>', LANDING)
    assert home and re.findall(r'<a href="([^"]+)">', home.group(1)) == want
    phone = re.search(r'<div class="ld-mtl" id="ld-atl" hidden>(.*?)</div>', LANDING)
    assert phone and re.findall(r'href="([^"]+)"', phone.group(1)) == want
    assert 'aria-controls="ld-atl" aria-label="Show the 4 art pieces">4<' in LANDING
    for p, name, _, _, key, line in art.PIECES:  # the home page says what the bar says
        assert f'<b>{name}</b><small>{line}</small>' in home.group(1) and f"art-{key}-thumb.webp" in home.group(1)
    assert all(p not in [q for q, *_ in free_tools.MENU] for p in want), "not in Playground's box"
    assert '<a href="/art">Art</a>' in seo.FOOT


def test_art_is_in_the_sitemap_and_the_old_addresses_are_not():
    pages = seo.public_pages()
    assert {art.PATH, gesture_tree.PATH, starlight.PATH, holiday_card.PATH, paper_wonderland.PATH} <= set(pages)
    assert not {"/tools/gesture-tree", "/tools/popup-card", "/art/popup-card"} & set(pages)
    assert f"{holiday_card.PATH}</loc>" in client.get("/sitemap.xml").text
