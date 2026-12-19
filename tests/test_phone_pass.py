"""The phone pass after the iOS Simulator walk (2026-12-18): the hello pill, one Kai at a time, the test bench up top,
a shorter Traces page. The browser checks are UAT row 767 (scripts/uat/phone_pass.py); these keep the fixes from
being undone by hand. The buy bar's rule is in tests/test_ux_review.py, Traces' paging in tests/test_watch_follow.py."""
import pathlib
import re

WEB = pathlib.Path(__file__).resolve().parents[1] / "web"
read = lambda name: (WEB / name).read_text(encoding="utf-8")


def phone_block(css: str, at: str) -> str:
    """The @media (max-width: N) block a rule sits in, as text."""
    i = css.index(at)
    start = i
    while True:  # the nearest @media still open at the rule, not a one-line one that closed before it
        start = css.rindex("@media (max-width:", 0, start)
        if css.count("{", start, i) > css.count("}", start, i):
            return css[start:i]


def test_the_xp_chip_waits_while_the_hello_shows_on_a_phone():
    css = read("style.css")
    rule = ".du-top.hello .du-xp { display: none; }"
    assert rule in css
    assert phone_block(css, rule).startswith("@media (max-width: 860px)")  # a phone or a small tablet: a laptop has room for both
    # and it comes back when the hello goes, 4.5 s on
    assert 'document.querySelector(".du-top.hello")?.classList.remove("hello", "settle")' in read("learn/lesson.js")


def test_kais_tutorial_card_steps_aside_while_his_tour_talks_on_a_phone():
    js = read("tour.js")
    assert 'document.body.classList.toggle("touring", on);' in js
    css = read("style.css")
    rule = "body.touring .tm-tip:not(:has(.tour-lit)) { display: none; }"
    assert f"@media (max-width: 860px) {{ {rule} }}" in css
    # The Help desk's last step lights its steps, inside the card: that's why the :has() is there.
    assert '$("try").hidden ? [$("try-show")] : [$("steps")' in read("desk.html")


def test_the_test_bench_comes_up_under_the_title_on_a_phone():
    css = read("style.css")
    rule = ".ag-bench { order: 1; margin: 0 0 18px; }"
    assert rule in css and phone_block(css, rule).startswith("@media (max-width: 520px)")
    block = phone_block(css, rule)
    assert ".ag-main { display: contents; }" in block and ".ag-main > .hero { order: 0; }" in block
    agent = read("agent.html")
    assert re.search(r'<div class="ag-main">\s*<section class="hero', agent), "the title has to be the main column's first child"


# The second walk (2026-12-18, UAT row 774, scripts/uat/phone_pass2.py).

def test_your_badges_say_checking_while_the_checks_run():
    you = read("you.html")
    assert 'failed ? "Not checked" : "Checking…"' in you  # not "–/–", which read as broken
    assert '/${of ?? "–"}' not in you and "failed = true; me();" in you  # a failed check says so, not Checking… forever


def test_pennys_first_line_starts_clear_of_the_header_blur():
    css = read("style.css")
    assert ".cl-blur { bottom: -44px; }" in css and ".cl-top:not(.small) .cl-blur { bottom: 0; }" in css


def test_pennys_button_steps_aside_while_you_scroll_down_a_phone_page():
    js, css = read("widget.js"), read("style.css")
    assert 'launch.classList.toggle("tuck", on)' in js and 'matchMedia("(max-width: 860px)")' in js
    rule = "#cl-launch.tuck { translate: calc(100% + 24px) 0;"
    assert rule in css and phone_block(css, rule).startswith("@media (max-width: 860px)")
    # less motion: no slide, and the rule comes after the slide's, or the slide wins (it did, on the first try)
    slide = css.index("#cl-launch { transition: translate .25s")
    assert css.index("@media (prefers-reduced-motion: reduce) { #cl-launch { transition: none; } }") > slide
