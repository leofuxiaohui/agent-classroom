"""The Dark look's made colors (workshop/dark.py): every hard-coded color in style.css, skins.css's shared rules and a
page's own <style> blocks, written again under <html data-skin="dark"> and turned by its role. The rules never reach
the store's page or the landing page, and every text color they write reads at 4.5:1 on its own background."""
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server
from workshop import dark

ROOT = Path(__file__).resolve().parent.parent
STYLE = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
SKINS = (ROOT / "web" / "skins.css").read_text(encoding="utf-8")
client = TestClient(server.app)


def _rules(css):
    """(selector, body) for each plain rule, @media and the like unwrapped."""
    return [(s.strip(), b) for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", css) if not s.strip().startswith("@")]


def _scoped(sel):
    return all(one.strip().startswith((dark.SCOPE, ':where([data-skin="dark"]) body'))
               for one in re.split(r",(?![^(]*\))", sel))


def test_pale_turns_dark_and_its_text_still_reads():
    out = dark.dark_css(".badge{background:#fff3b0;color:#8a6d00}")
    bg, fg = re.search(r"background: (#\w+); color: (#\w+);", out).groups()
    assert dark.lum(dark.parse(bg)) < .12, "a pale badge becomes a dark one"
    assert dark.contrast(dark.parse(fg), dark.parse(bg)) >= 4.5


def test_what_must_stay_stays():
    """A strong fill keeps its white text, faces are never touched (Penny's picture least of all), a url() is left
    alone, and keyframes, html and :root get nothing."""
    out = dark.dark_css(".btn{background:#0d7c6d;color:#fff} .face{background:#fff} .penny{color:#333} "
                        ".u{background:url(a.png) #fff} html{background:#fff} :root{--x:#fff} @keyframes k{from{background:#fff}}")
    assert out.strip() == "", out


def test_teal_text_takes_the_dark_teal():
    """--brand is the fill under white text in both looks, so text in --brand switches to --brand-text in Dark."""
    out = dark.dark_css(".a{color:var(--brand)} .b{color:var(--bad)} .c{background:var(--brand);color:var(--brand)}")
    assert ".a { color: var(--brand-text); }" in out and ".b { color: var(--bad-text); }" in out
    assert ".c " not in out, "on a strong fill the text keeps its color"


def test_the_store_turns_but_the_landing_page_and_the_blog_never_do():
    """Dark turns the store's pages too (the owner, 2026-12-18: "Darken the store"); the landing page and the blog load
    neither Dark sheet, so they keep their one look."""
    out = dark.dark_css("body.site .y{color:#333} body.learn .x{border:1px solid #ddd} .z{color:#444}")
    assert ':where([data-skin="dark"]) body.site .y' in out
    assert ':where([data-skin="dark"]) body.learn .x' in out
    assert f"{dark.SCOPE} .z" in out
    assert "/skin/dark.css" in client.get("/shop").text
    for path in ("/", "/blog"):
        page = client.get(path).text
        assert "<style data-dark>" not in page and "/skin/" not in page, path


def test_every_made_rule_is_scoped_and_every_text_reads():
    """The whole of style.css: each rule lands under the Dark scope, and wherever a rule sets both a solid background
    and a text color, the two reach 4.5:1."""
    out = dark.dark_css(STYLE)
    rules = _rules(out)
    assert len(rules) > 300
    for sel, body in rules:
        assert _scoped(sel), sel
        bg = re.search(r"background(?:-color)?: (#[0-9a-f]{6})(?:;| !)", body)
        fg = re.search(r"(?<![-\w])color: (#[0-9a-f]{6})(?:;| !)", body)
        if bg and fg:
            assert dark.contrast(dark.parse(fg.group(1)), dark.parse(bg.group(1))) >= 4.5, (sel, body)


def test_skins_css_gets_its_shared_rules_turned_before_the_hand_written_dark():
    out = dark.skins(SKINS)
    made, hand = out.index("made by workshop/dark.py"), out.index(dark.MARK)
    assert made < hand
    block = out[made:hand]
    assert ':where([data-skin="dark"])' in block and ':where([data-skin="paper"])' not in block


def test_a_pages_own_styles_and_inline_colors_get_a_dark_twin():
    page = dark.dark_page('<style>.q{background:#fef3c7}</style><div style="color:#666">x</div><svg><rect fill="#eee"/></svg>')
    assert page.count("<style data-dark>") == 2
    assert re.search(r'\.q \{ background: #\w+; \}</style>', page)
    assert '[style="color:#666"] { color: #' in page and "!important" in page
    assert '[fill="#eee"] { fill: #' in page


def test_the_routes_serve_css():
    for name in ("dark.css", "skins.css"):
        r = client.get(f"/skin/{name}")
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/css"), name
        assert ':where([data-skin="dark"]' in r.text
    assert client.get("/skin/style.css").status_code in (404, 422)
    page = client.get("/units").text
    assert re.search(r'href="/skin/dark\.css\?v=[0-9a-f]{10}"', page) and re.search(r'href="/skin/skins\.css\?v=[0-9a-f]{10}"', page)


def test_it_is_quick():
    """It runs on each new version of style.css, so it has to stay fast."""
    import time
    t = time.perf_counter()
    dark.dark_css(STYLE)
    assert time.perf_counter() - t < 2


def test_a_rule_that_starts_on_the_pages_body_class_turns_too():
    """`.crm .ok` matches when the <body> is the .crm: the Dark twin must match there as well."""
    out = dark.scope(".crm .ok")
    assert ':where([data-skin="dark"]) body.crm .ok' in out
    assert "body.x" not in dark.scope(".x .y")  # a class no body carries keeps the one selector


def test_body_classes_match_server():
    src = Path("server.py").read_text(encoding="utf-8")
    classes = set(re.findall(r'body_class="([\w-]+)"', src)) - {"site", "landing"}
    assert classes <= dark.BODY, classes - dark.BODY


def test_a_half_white_panel_turns_but_a_faint_white_track_stays():
    """A box at .55 white (the Agent page's "both at once" box) would stay a pale veil on a dark sheet, with light
    words on it: from half white up it becomes the card as see-through. A fainter white is a track on a strong fill
    (a unit card's progress bar) and stays."""
    out = dark.dark_css(".a{background:rgba(255,255,255,.55)} .b{background:rgba(255,255,255,.3)}")
    assert re.search(r"\.a \{ background: rgba\(30,34,40,0\.55\); \}", out), out
    assert " .b " not in out


def test_the_certificate_paper_keeps_its_colors():
    """The certificate is a sheet of paper in both looks: its rules get no Dark twin, so it prints and saves the
    same, and web/certificate.html gives the paper the light ink back in Dark. What's around it still turns."""
    page = (ROOT / "web" / "certificate.html").read_text(encoding="utf-8")
    out = dark.dark_css(page[page.index("<style>"):page.index("</style>")])
    for keep in (".ct-paper", ".ct-seal", ".ct-st", ".ct-ring", ".ct-togo", ".ct-level", ".ct-arc", ".ct-foot"):
        assert keep + " " not in out and keep + "." not in out and keep + ":" not in out, keep
    assert ".ct-tier" in out and ".ct-form" in out, "the tiers and the name form are on the dark page and turn"
    assert re.search(r':where\(\[data-skin="dark"\]\) \.ct-paper \{ color-scheme: light; color: var\(--ink\); --ink: #1f1f27;', page)
    # Dark's own rule for links in main (skins.css) weighs (0,1,2): the stamps' links need more to keep their ink
    assert ":is(main, .kai-log, .du-card) a:not([class])" in SKINS and "  .ct-paper .ct-st a {" in page


def test_the_help_centers_guide_counts_read_in_dark():
    """Each help center panel's "6 guides" pill is its tint on its own soft tint, not on the card: in Dark the teal one
    read 3.4:1 until skins.css lifted it to --brand-text."""
    out = dark.dark_css(STYLE)
    skins = (ROOT / "web" / "skins.css").read_text(encoding="utf-8")
    brand_text = re.search(r'data-skin="dark"\]\) :is\(body, body\.site > \.side\) \{[^}]*--brand-text: (#\w+)', skins).group(1)
    assert ':where([data-skin="dark"]) .hc-panel:not(.hc-t1, .hc-t2, .hc-t3) { --tint-text: var(--brand-text); }' in skins
    pairs = {"hc-panel": (brand_text, re.search(r"\.hc-panel \{[^}]*--soft: (#\w+)", out).group(1))}
    for t in ("hc-t1", "hc-t2", "hc-t3"):
        m = re.search(r"\.%s \{ --tint-text: (#\w+); --soft: (#\w+); \}" % t, out)
        pairs[t] = m.groups()
    for name, (ink, soft) in pairs.items():
        assert dark.contrast(dark.parse(ink), dark.parse(soft)) >= 4.5, (name, ink, soft)
