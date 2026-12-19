"""The mobile UAT of the live site (UAT rows 751 and 752), at 360, 390 and 430 wide on a touch screen. What a machine can
hold of it: no box under 16px on a touch screen (the page zooms in on a tap and stays zoomed), no text under 12px where
the sweep found some, the store tour's help card pointing at parts the page has, and a long new reply in Penny's chat
opening at its first line. scripts/uat/mobile_polish.py measures it all in a browser."""
import re
from pathlib import Path

from tests.test_font_floor import size

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
read = lambda p: (ROOT / p).read_text(encoding="utf-8")  # noqa: E731


def test_the_tool_pages_zoom_no_box_on_a_touch_screen():
    # The tools wear the blog's look (seo.py), not style.css, so the compare list, the article list and the embed code were 13 to 14px
    css = read("seo.py")
    assert re.search(r"@media \(pointer: coarse\) \{ input, textarea, select \{ font-size: 16px !important; \}", css)
    assert re.search(r"@media \(pointer: coarse\) \{ input, textarea, select \{ font-size: 16px !important; \} \}", read("web/style.css"))


def test_small_text_the_sweep_found_is_12px_or_more():
    css = read("web/style.css")
    for sel in (".pill", ".hd-note", ".sees", ".tm-track small", ".crm-order.small .crm-status", ".tm-lesson-n", ".du-ab .ab", ".prod-badge"):
        assert size(sel, css) >= 12, sel
    tools = {"detective.css": [".k", ".x", ".td-asked small"], "chef.css": [".ch-pay small"], "trace.css": [".who", ".split .lb .me"],
             "redteam.css": [".rt-tr .who"], "decide.css": [".dm-tile small", ".zl-key"]}
    for f, sels in tools.items():
        for sel in sels:
            assert size(sel, read(f"web/tools/{f}")) >= 12, (f, sel)
    assert ".ob-pill { font: 600 12px/1" in read("web/learn/observe.html")
    cert = read("web/certificate.html")
    assert ".ct-sign small { font-size: .75rem;" in cert and ".ct-st.now em { font-style: normal; font-size: 12px;" in cert


def test_the_store_tours_help_card_points_at_parts_the_page_has():
    # It pointed past the search at a .help-cat the help center no longer has, so it lit all of it and the card sat on the heading
    tour = read("web/tour.js")
    m = re.search(r'through\(\$\("#help > h2"\), "([^"]+)"\), \$\("#help ([^"]+)"\)', tour)
    assert m, "the help card lights the heading through the search, then the first group of articles"
    shop = read("server.py")
    for cls in (m.group(1), m.group(2)):
        assert f'class="{cls.lstrip(".")}' in shop or f'class="{cls.lstrip(".")} ' in shop, f"the store's help center has no {cls}"


def test_a_long_new_reply_opens_at_its_first_line():
    js = read("web/widget.js")
    push = js[js.index("function push(e)"):js.index("function push(e)") + 700]
    assert "scrollPaddingTop" in push and 'e.kind !== "user"' in push and "getBoundingClientRect().top" in push


def media_of(rule_start, css):
    """The @media query a rule sits in (by counting braces), or "" at the top level."""
    i = css.index(rule_start)
    depth, stack = 0, []
    for m in re.finditer(r"@media[^{]*\{|\{|\}", re.sub(r"/\*.*?\*/", lambda c: " " * len(c.group()), css[:i], flags=re.S)):
        if m.group().startswith("@media"):
            stack.append((depth, m.group()[:-1].strip())); depth += 1
        elif m.group() == "{":
            depth += 1
        else:
            depth -= 1
            if stack and stack[-1][0] == depth:
                stack.pop()
    return stack[-1][1] if stack else ""


def test_on_a_phone_the_store_links_and_search_open_from_a_menu():
    from server import _shop_header
    for search in (True, False):
        head = _shop_header({"name": "Copper Pot", "shop": {}}, search=search)
        assert 'id="shop-menu"' in head and 'aria-controls="shop-nav"' in head and 'aria-expanded="false"' in head
        assert '<nav aria-label="Store" id="shop-nav">' in head and "data-find" in head and "Search help" in head
    css = read("web/style.css")
    assert media_of(".shop-head.menu-open nav { display: flex; }", css) == "@media (max-width: 860px)"
    assert media_of(".shop-ico.shop-menu, .shop-nav-find { display: none; }", css) == "", "a laptop never shows the menu"
    js = read("web/shop.js")
    assert "menu-open" in js and 'e.key === "Escape"' in js and "find?.click()" in js


def test_the_phone_rules_stay_in_the_phone_block():
    # A narrow-phone block once closed the 860 block early: the buy bar's rules fell under 340 and it never showed
    css = read("web/style.css")
    for rule in (".pp-bar { display: flex !important;", ".shop-head nav { display: none; position: absolute;",
                 "body.pp-bar-on:has(#pp-penny:not([hidden]))"):
        assert media_of(rule, css) == "@media (max-width: 860px)", rule
    assert media_of(".shop-brand { gap: 6px; }", css) == "@media (max-width: 380px)"


def test_on_a_phone_penny_sits_in_the_buy_bar():
    assert '<button type="button" class="pp-penny" id="pp-penny" aria-label="Ask {bot}" hidden></button>' in read("server.py")
    js = read("web/shop.js")
    assert 'getElementById("cl-launch")?.click()' in js and "MutationObserver(dress)" in js
    assert '$("#pp-penny")' in read("web/tour.js"), "the tour points at her button there, as the bubble steps aside"
