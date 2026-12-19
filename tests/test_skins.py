"""The two looks a student flips between with the sidebar's light/dark button (web/skin.js, web/skins.css): Light
(Cream paper, the default) and Dark. A look changes colors, lines and the drawings of Kai and the customers, never Penny,
and never the landing page or the blog. Light leaves the store's own page as it is, and Dark turns it too. Dark's turned colors are made by workshop/dark.py (tests/test_dark.py)."""
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
CSS = (WEB / "skins.css").read_text(encoding="utf-8")
JS = (WEB / "skin.js").read_text(encoding="utf-8")
client = TestClient(server.app)


def _rules(css):
    """Every selector list in the CSS, comments dropped, @media unwrapped."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, depth, buf = [], 0, ""
    for ch in css:
        if ch == "{":
            sel = buf.strip()
            if not sel.startswith("@"):
                out.append(sel)
            buf, depth = "", depth + 1
        elif ch == "}":
            buf, depth = "", depth - 1
        else:
            buf += ch
            if depth and ";" in buf and not buf.strip().startswith("@"):
                buf = buf.rsplit(";", 1)[1]
    return out


def test_workshop_pages_carry_the_button_and_set_the_look_before_paint():
    for path in ("/agent", "/units", "/learn/prompt", "/traces", "/shop"):
        page = client.get(path).text
        head = page[:page.index("</head>")]
        assert 'localStorage.getItem("site.skin")' in head, path
        # The head script runs before the looks' CSS and before faces.js, so Kai's first picture already matches;
        # Dark's made rules for style.css come before skins.css, whose hand-written rules have the last word.
        assert head.index("site.skin") < head.index("/skin/dark.css") < head.index("/skin/skins.css") < head.index("/static/faces.js"), path
        assert 'id="look-open"' in page and 'aria-pressed="false"' in page and "/static/skin.js" in page, path


def test_the_landing_page_keeps_one_look():
    page = client.get("/").text
    assert "site.skin" not in page and "skins.css" not in page and "skin.js" not in page and "look-open" not in page
    assert "/skin/" not in page and "data-dark" not in page


def test_light_is_the_default_and_an_old_look_falls_back_to_it():
    """Only "dark" turns the page dark; nothing saved, or Soft flat and Classic saved before 2026-12-16, is Light."""
    page = client.get("/units").text
    m = re.search(r'<script>\(\(\)=>\{let s;.*?</script>', page)
    assert m and 'dataset.skin=s==="dark"?"dark":"paper"' in m.group(0) and "prefers-color-scheme" not in m.group(0)
    assert re.search(r'const DEFAULT = "paper";', JS)
    assert re.findall(r'\{ id: "(\w+)"', JS) == ["paper", "dark"], "two looks, the default first"


def test_one_button_flips_the_look():
    """No panel and no previews: the button toggles Light and Dark, says which with aria-pressed, and shows a moon in
    Light and a sun in Dark."""
    assert 'choose(current() === "dark" ? "paper" : "dark")' in JS and 'setAttribute("aria-pressed"' in JS
    assert "skin-look" not in JS and "skin-look" not in CSS and "radiogroup" not in JS
    page = client.get("/units").text
    assert 'class="i-moon"' in page and 'class="i-sun"' in page
    assert ".side-look .i-sun { display: none; }" in CSS
    assert ':where([data-skin="dark"]) .side-look .i-sun { display: inline; }' in CSS


def test_every_skin_rule_is_scoped_to_a_skin():
    """Look rules only apply under <html data-skin>; a page with no attribute (the store) is style.css, untouched."""
    skin_part = CSS[:CSS.index("the light/dark button")]
    for sel in _rules(skin_part):
        for one in re.split(r",(?![^(]*\))", sel):
            assert one.strip().startswith(":where([data-skin"), one


def test_light_leaves_the_store_and_dark_turns_it():
    """Light is the store's own look: no Light rule reaches its body or main, only the sidebar. Dark turns the whole
    store (the owner, 2026-12-18), and its cream takes the workshop's Dark paper, since cream turned would be olive."""
    skin_part = CSS[:CSS.index("the light/dark button")]
    for sel in _rules(skin_part):
        for one in re.split(r",(?![^(]*\))", sel):
            last = one.strip().split()[-1]
            if last.startswith("body") and 'data-skin="dark"' not in one:  # a Light rule on the page itself
                assert last.startswith("body:not(.site)") or last.startswith("body.learn"), one
    assert ':where([data-skin="dark"]) :is(body, body.site > .side) {' in CSS
    assert ':where([data-skin="dark"]) body.site { background: var(--paper); }' in CSS


def test_the_dark_link_color_stays_off_the_store():
    """Dark's plain-link color is for workshop pages: on /shop it painted the selected category tab dark ink on teal."""
    links = [one for sel in _rules(CSS) for one in re.split(r",(?![^(]*\))", sel) if "a:not([class])" in one]
    assert links and all("body:not(.site)" in one for one in links), links


def test_penny_never_changes():
    code = lambda t: re.sub(r"/\*.*?\*/|//[^\n]*", "", t, flags=re.S).lower()
    assert "penny" not in code(CSS) and "penny" not in code(JS)
    faces = (WEB / "faces.js").read_text(encoding="utf-8")
    assert "window.skinArt" in faces
    names = re.search(r"window\.SKIN_ART = /\^\((.+?)\)\(\?:-soft", faces).group(1)
    cast = re.sub(r"\(\?:-\(\?:[a-z|]+\)\)\?", "", names).split("|")  # you(?:-(?:long|...))? is you and its looks
    assert cast == ["kai", *CUSTOMERS] and "penny" not in cast


CUSTOMERS = ("riley", "maya", "jordan", "sam", "you")


def test_skin_art_picks_each_skins_file():
    """skinArt() in faces.js, run in node: Kai and the customers get the -paper line drawings in Light and
    in Dark (the flat -soft files until 2026-12-16), a page with no look the plain file, Penny never."""
    import json, shutil, subprocess
    node = shutil.which("node")
    if not node:
        import pytest
        pytest.skip("no node")
    faces = (WEB / "faces.js").read_text(encoding="utf-8")
    js = ("const out = {}; for (const skin of [undefined, 'dark', 'paper']) { globalThis.document = { documentElement: { dataset: skin ? { skin } : {} } };"
          "globalThis.window = globalThis;" + faces + "; out[skin || 'today'] = ['kai', 'riley.svg', 'you', 'sam-paper.svg', 'penny', 'penny.svg', 'samuel', 'riley-x'].map(skinArt); }"
          "console.log(JSON.stringify(out));")
    got = json.loads(subprocess.run([node, "-e", js], capture_output=True, text=True, check=True).stdout)
    assert got["today"] == ["kai", "riley.svg", "you", "sam.svg", "penny", "penny.svg", "samuel", "riley-x"]
    assert got["dark"] == ["kai-paper", "riley-paper.svg", "you-paper", "sam-paper.svg", "penny", "penny.svg", "samuel", "riley-x"]
    assert got["paper"] == ["kai-paper", "riley-paper.svg", "you-paper", "sam-paper.svg", "penny", "penny.svg", "samuel", "riley-x"]


def test_live_switch_and_whos_who_use_skin_art():
    """Picking a skin swaps the pictures already on the page; who's who on /units draws through skinArt too."""
    assert "window.skinArt(file)" in JS and 'img[src*="/static/art/"]' in JS
    assert "window.skinArt(c.art)" in (WEB / "whoswho.js").read_text(encoding="utf-8")


def test_pages_that_draw_kai_late_use_the_skin():
    """Learn draws its cast from story.py (kai.svg) after the page loads, after skin.js has run."""
    sc = (WEB / "you.html").read_text(encoding="utf-8")
    assert "window.skinArt(name)" in sc
    # Your card on Learn is drawn late too, so it goes through art() and follows the skin like the rest.
    assert '<img src="${art(`${look}.svg`)}"' in sc and '"/static/art/you.svg"' not in sc


def test_kai_and_the_customers_have_a_drawing_for_each_skin():
    for name in [f"{who}{skin}" for who in ("kai", *CUSTOMERS) for skin in ("", "-soft", "-paper")]:
        svg = (WEB / "art" / f"{name}.svg").read_text(encoding="utf-8")
        assert svg.lstrip().startswith("<svg") and "<script" not in svg, name
        assert client.get(f"/static/art/{name}.svg").status_code == 200, name


def test_title_rules_reach_only_the_lesson_title():
    """A skin's big title font is for the card's own heading. As a descendant rule it also blew up the Intro's
    small labels (Builds from Penny's spec, By the end you can) to 27px."""
    assert not re.search(r"\.du-card h2", CSS) and ".du-card > h2" in CSS


def test_no_web_font_download():
    """The skins use the system's rounded font, so the course still works offline."""
    assert "@import" not in CSS and "fonts.googleapis" not in CSS


def test_the_sidebar_still_shows_progress():
    """style.css draws each unit's progress as a ring (.side-n::before, from --p). The skins once hid it, so a unit
    half done looked like one not started, and a done unit became a solid disc instead of a full ring (UAT row 149)."""
    rules = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)
    assert not re.search(r"\.side-n::before\s*\{[^}]*display:\s*none", rules)
    assert re.search(r"\.side-n::before\s*\{[^}]*conic-gradient\(var\(--brand(-hi)?\) calc\(var\(--p", rules)
    done = re.search(r"a\.done \.side-n\s*\{([^}]*)\}", rules).group(1)
    assert "color-mix" in done and "background: var(--brand) !important" not in done and "background: var(--brand-hi) !important" not in done


def test_the_button_has_its_own_class_names():
    """The old Look panel was once class "look", and Memory's "Look it up" card is <li class="look">: the panel's fixed
    position pulled that card out of the lesson onto the sidebar (UAT row 188). The button's classes stay namespaced."""
    look = re.sub(r"/\*.*?\*/", "", CSS[CSS.index("the light/dark button"):], flags=re.S)
    classes = set(re.findall(r"(?<![\w-])\.([a-zA-Z][\w-]*)", " ".join(_rules(look))))
    assert classes and all(c.startswith(("side", "i-")) for c in classes), sorted(classes)


def _contrast(a, b):
    lum = lambda h: sum(w * ((c / 255) / 12.92 if c / 255 <= .03928 else ((c / 255 + .055) / 1.055) ** 2.4)
                        for w, c in zip((.2126, .7152, .0722), (int(h[i:i + 2], 16) for i in (1, 3, 5))))
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


def _tokens(skin):
    on = "body" if skin == "dark" else "body:not\\(.site\\)"
    block = re.search(r':where\(\[data-skin="%s"\]\) :is\(%s, body.site > .side\) \{([^}]*)\}' % (skin, on), CSS).group(1)
    full = lambda h: h if len(h) == 7 else "#" + "".join(c * 2 for c in h[1:])
    return {k: full(v) for k, v in re.findall(r"(--[\w-]+):\s*(#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3})\b", block)}


def test_skin_text_is_readable():
    """In Light --brand is the color of links and of white text on buttons, so it must reach 4.5:1 on the page, on white
    and under white text. In Dark it is still the fill under white text, and links take --brand-text, which must read on
    the near-black page and sheet. The bright teal (#14a38f, 3.15 on white) is --brand-hi, for fills with no text on
    them. The sidebar's small group labels (--side-h2) were 2.6:1 in Soft flat."""
    t = _tokens("paper")
    for bg in ("#ffffff", t["--paper"]):
        assert _contrast(t["--brand"], bg) >= 4.5, bg
    assert _contrast(t["--side-h2"], t["--side-bg"]) >= 4.5
    d = _tokens("dark")
    assert _contrast(d["--brand"], "#ffffff") >= 4.5
    for text in ("--brand-text", "--ink", "--muted", "--bad-text", "--ok-text"):
        for bg in ("--paper", "--sheet"):
            assert _contrast(d[text], d[bg]) >= 4.5, (text, bg)
    for text, bg in (("--side-h2", "--side-bg"), ("--side-ink", "--side-bg"), ("--side-cur-ink", "--side-cur")):
        assert _contrast(d[text], d[bg]) >= 4.5, (text, bg)
    rules = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)
    for sel, body in re.findall(r"([^{}]+)\{([^}]*)\}", rules):
        if re.search(r"(?<![-\w])color:[^;]*--brand-hi", body):
            raise AssertionError(f"--brand-hi is for fills, not text: {sel.strip()}")


def test_every_card_gets_the_skin_lines():
    """The Progress page's cards and the "Opens after ..." card once kept the old 1px gray border in every skin,
    the only cards that did."""
    for skin, sel in (("", ".me"), ("", "main > .later"), ("", ".me-tile"), ("", ".sc-day"), ("", ".sc-story"),
                      ('="dark"', ".me"), ('="dark"', "main > .later"), ('="dark"', ".sc-day")):
        assert re.search(r":where\(\[data-skin%s\]\) %s[ ,{]" % (re.escape(skin), re.escape(sel)), CSS), (skin, sel)


def test_the_xp_card_is_one_quiet_card():
    """The sidebar's XP card (XP.draw) was a ring round the badge, a pink XP line and an orange streak line. Now it is
    the badge, the name and what's next, one bar toward the next level, and a quiet line with the XP and the streak
    (UAT row 199). The XP number stays in a <b>: the flying "+10 XP" in lesson.js lands on #side-xp b."""
    xp = (WEB / "xp.js").read_text(encoding="utf-8")
    draw = xp[xp.index("function draw("):xp.index("function goal(")]
    assert 'class="xp-bar"' in draw and 'class="xp-meta"><b>' in draw and 'class="xpn"' in draw and "-day streak" in draw
    assert "days in a row" in draw  # in the tooltip
    style = re.sub(r"/\*.*?\*/", "", (WEB / "style.css").read_text(encoding="utf-8"), flags=re.S)
    assert not re.search(r"\.xp-lv::before", style)
    assert re.search(r"\.xp-bar i\s*\{[^}]*width:\s*calc\(var\(--p", style)
    rules = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)
    card = [b for s, b in re.findall(r"([^{}]*\.xp-[\w-]+[^{}]*)\{([^}]*)\}", rules)]
    assert card and not any("#d43d6a" in b.lower() for b in card) and not re.search(r"\.xp-txt b", rules)
    assert "#side-xp b" in (WEB / "learn" / "lesson.js").read_text(encoding="utf-8")


def test_cream_papers_ring_track_is_pale_so_teal_is_the_part_done():
    """Cream paper drew the part of a ring still to do in ink, so a unit not started was a black ring and the teal done
    part was the fainter of the two colors (UAT row 209). Its track is now the paper's pale --soft."""
    rules = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)
    paper = re.search(r':where\(\[data-skin="paper"\]\) \.side-n::before \{([^}]*)\}', rules)
    assert paper and "conic-gradient(var(--brand-hi) calc(var(--p, 0) * 1%), var(--soft) 0)" in paper.group(1)
    soft = re.search(r':where\(\[data-skin="paper"\]\) :is\([^)]*\)[^{]*\{[^}]*--soft: (#[0-9a-f]{6})', rules).group(1)
    assert sum(int(soft[i:i + 2], 16) for i in (1, 3, 5)) > 3 * 200, "the track is a pale color, not ink"


def test_a_ghost_button_stays_plain_in_every_skin():
    """lesson.js draws Check again, Skip anyway, Go to the check, Try again, Share and Take the final check again as
    `.du-go ghost`, the plain button beside the one that leads (COURSE_SOP I2). The skins fill every .du-go with the
    teal and a hard shadow, !important, so until 2026-12-06 each ghost led too. A .du-go.ghost rule (two classes, so it
    wins over .du-go) gives it back its white, with no shadow. UAT row 419, scripts/uat/ghost_buttons.py."""
    css = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)
    rules = [(sel.strip(), body) for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)]
    fills = [sel for sel, body in rules if re.search(r"\.du-go(?![\w.:-])", sel) and "background: var(--brand) !important" in body]
    assert fills, "the skins still fill .du-go with the teal"
    ghost = [body for sel, body in rules if any(s.strip() == ":where([data-skin]) .du-go.ghost" for s in sel.split(","))]
    assert ghost, "a :where([data-skin]) .du-go.ghost rule keeps a ghost plain in every skin"
    body = ghost[0]
    assert "background: var(--sheet, #fff) !important" in body and "box-shadow: none !important" in body, body
    assert "color: var(--ink) !important" in body, "a ghost's words are ink, not the teal's white"
    for sel, body in rules:
        if ".du-go.ghost" in sel:
            assert "var(--brand)" not in body, f"{sel} fills a ghost again"
    assert len(re.findall(r'class="du-go ghost"', (WEB / "learn" / "lesson.js").read_text(encoding="utf-8"))) >= 6


def test_a_page_printed_from_dark_prints_light():
    """Grey words on white is what a Dark page comes out as on paper: skin.js flips to the light look for the print
    and back after, without saving it (UAT row 674)."""
    before = JS[JS.index('"beforeprint"'):JS.index('"afterprint"')]
    assert 'apply("paper")' in before and "localStorage" not in before
    after = JS[JS.index('"afterprint"'):]
    assert 'apply("dark")' in after.split("\n")[0]


def test_dark_reaches_the_pages_own_scrollbar():
    """The scrollbar is the root's: in Dark <html> says color-scheme dark too, on the store as on the workshop (the
    landing page and the blog never load this sheet)."""
    assert ':where([data-skin="dark"]) { color-scheme: dark; }' in CSS
