"""Five phone papercuts the mobile UAT of agentclassroom.dev found (2026-12-18). The browser checks are UAT row 762
(scripts/uat/phone_papercuts.py); these keep the fixes from being undone by hand."""
import pathlib
import re

WEB = pathlib.Path(__file__).resolve().parents[1] / "web"
read = lambda name: (WEB / name).read_text(encoding="utf-8")


def media(css, width):
    """The bodies of every @media (max-width: <width>px) block, joined."""
    out, i = [], 0
    while (i := css.find(f"@media (max-width: {width}px)", i)) >= 0:
        j = css.index("{", i) + 1
        depth = 1
        k = j
        while depth:
            depth += {"{": 1, "}": -1}.get(css[k], 0)
            k += 1
        out.append(css[j:k - 1])
        i = k
    return "\n".join(out)


def test_pennys_full_screen_chat_keeps_its_box_above_the_home_bar():
    assert "#cl-panel .cl-form { margin-bottom: calc(10px + env(safe-area-inset-bottom, 0px)); }" in media(read("style.css"), 520)


def test_the_menu_bar_has_no_line_down_a_phones_right_edge():
    assert ":where([data-skin]) .side { border-right: 0; }" in media(read("skins.css"), 860)


def test_the_home_menu_button_sits_at_the_right_edge():
    page = read("landing.html")
    assert ".ld-brand {" in page and "margin-right: auto" in page.split(".ld-brand {", 1)[1].split("}", 1)[0]
    # a margin shorthand on the brand in a later rule sets that auto back to 0: the 44 px tap rule uses margin-block
    later = page.split(".ld-brand {", 1)[1]
    assert not re.search(r"\.ld-brand \{[^}]*\bmargin: ", later), "a margin shorthand on .ld-brand undoes its margin-right: auto"
    assert ".ld-top .ld-brand { padding: 8px 0; margin-block: -8px; }" in page


def test_the_home_chat_boxes_have_one_round_focus_ring():
    page = read("landing.html")
    assert ".ld .ld-box input:focus-visible { outline: 0; }" in page
    assert ".ld-box:has(> input:focus-visible) { outline: 3px solid #1c83c7; outline-offset: 2px; }" in page
    assert ".ld-box:focus-within { border-color: var(--brand); }" in page, "the pale #99d5cf ring was too faint on cream to show focus"


def test_the_lock_cards_button_opens_the_unit_it_waits_for():
    later = read("xp.js").split("function later(", 1)[1].split("\n  }\n", 1)[0]
    assert 'const need = units.slice(0, units.indexOf(a) + 1).find((el) => !seen(el.dataset.lesson) && !el.hasAttribute("data-optional"));' in later
    assert 'if (need && (!go || go.page !== need.getAttribute("href")))' in later
