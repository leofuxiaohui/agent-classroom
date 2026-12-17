"""Kai's tour on the CRM and the Help desk (2026-12-07; UAT row 443).

Kai's intro on both pages is one idea and one press, with a "Show me around" button. The button opens a four-card
tour drawn by the store's engine (web/tour.js) from the page's own window.PAGE_TOUR. It opens by itself on a first
visit, but only once the "later" card is gone. On the Help desk the four steps of a hand-off are a row of pills, and
only the one you're on is spelled out.
"""
import re

import pytest
from fastapi.testclient import TestClient

import server

WEB = server.ROOT / "web"
read = lambda p: (WEB / p).read_text(encoding="utf-8")


@pytest.fixture
def api():
    return TestClient(server.app)


def _tour(page):
    html = read(page)
    body = html[html.index("window.PAGE_TOUR = {"):]
    return body[:body.index("] };") + 4]


def test_both_pages_set_up_a_four_card_tour_with_its_own_key():
    for page, key, name in (("crm.html", "tour.crm", "CRM tour"), ("desk.html", "tour.desk", "Help desk tour")):
        t = _tour(page)
        assert f'window.PAGE_TOUR = {{ open: "tour-me", key: "{key}", name: "{name}"' in t
        assert len(re.findall(r"\btitle: ", t)) == 4 and t.count("end: true") == 1
        # the yellow Tutorial button opens Kai's line and starts the tour (UAT rows 445 and 459)
        assert ('<div><button type="button" class="tm-tut" id="tour-me" aria-haspopup="dialog" aria-controls="tour">'
                '<i data-ico="play"></i> Tutorial</button> <b>Kai, your coach:</b>') in read(page)


def test_the_server_loads_the_tour_only_where_a_page_sets_one_up(api):
    for path, has in (("/crm", True), ("/desk", True), ("/traces", False), ("/learn/memory", False)):
        html = api.get(path).text
        assert html.count('<script src="/static/tour.js') == has
    shop = api.get("/shop").text
    assert shop.count('<script src="/static/tour.js') == 1 and "PAGE_TOUR" not in shop  # the store keeps its own tour


def test_the_engine_reads_the_page_tour_and_waits_for_the_later_card():
    js = read("tour.js")
    assert "const PAGE = window.PAGE_TOUR;" in js and "PAGE ? PAGE.steps :" in js and "PAGE ? PAGE.key :" in js
    assert 'classList.contains("is-later")' in js and "MutationObserver" in js  # don't open behind "Look around anyway"
    assert 'if (!PAGE) open.classList.toggle("tour-quiet"' in js  # the store's button styling stays the store's


def test_kai_says_one_short_thing_on_each_page():
    for page in ("crm.html", "desk.html"):
        line = re.search(r"<b>Kai, your coach:</b> “(.+?)”", read(page), re.S).group(1)
        assert len(re.sub(r"<[^>]+>", "", line).split()) <= 20, line
    assert "try-lead" not in read("desk.html")


def test_the_desk_steps_are_four_pills_with_only_the_current_one_spelled_out():
    html = read("desk.html")
    assert 'const NAMES = ["Be the customer", "Claim", "Reply", "Hand back"];' in html
    assert 'id="step-now" aria-live="polite"' in html and 'aria-current="step"' in html
    assert "<b>Lead.</b>" not in html
    css = read("style.css")
    assert ".hd-steps { display: flex;" in css and ".hd-steps li.now" in css
    # on a phone the sticky Riley/Support switch covered whatever scrolled into view: the lit part, the Hand back button
    assert "html:has(.hd-roles) { scroll-padding-top:" in css


def test_how_it_works_has_three_lines_on_each_page():
    for page in ("crm.html", "desk.html"):
        html = read(page)
        how = html[html.index('<details class="tm-how">'):]
        how = how[:how.index("</details>")]
        assert how.count("<li>") == 3, page


def test_penny_view_fits_a_phone():
    # `1fr` is `minmax(auto, 1fr)`: a long line in Penny's view of a record pushed the one column, and the page, to 2,208 px
    css = read("style.css")
    rule = re.search(r"@media \(max-width: 1000px\) \{ \.crm-grid, \.crm-cols \{ grid-template-columns: ([^;]+);", css)
    assert rule and rule.group(1) == "minmax(0, 1fr)", rule and rule.group(1)


def test_your_turn_on_the_crm_is_two_pills_and_card_4_starts_from_the_teams_view():
    html = read("crm.html")
    # card 4 says "pick Maya" while Penny's view kept the list from taking a press: it turns that view off first
    card = html[html.index('title: "Your turn"'):]
    card = card[:card.index("` },")]
    assert "enter: () => { if (asBot) toggleBot(); }" in card and "Watch her record" in card
    assert "ticket waiting" not in card and "Help desk" not in card  # the desk is locked until Unit 6
    assert 'id="steps" aria-label="Your turn: two steps"' in html and 'id="step-now" aria-live="polite"' in html
    assert 'const NAMES = ["Pick Maya", `See it as ${bot}`];' in html and 'data-step="as-bot"' in html
    assert 'localStorage.setItem("crm.tried", "1")' in html
    assert "__LATER_UNIT__" in html and 'body.replace("__LATER_UNIT__", LATER["/desk"])' in (server.ROOT / "server.py").read_text(encoding="utf-8")
    assert "s.enter?.();" in read("tour.js")


def test_the_desk_says_penny_may_ask_first_and_counts_her_questions_right():
    html = read("desk.html")
    assert html.count("may ask a question first, then hands the chat over") == 2 and "question or two" not in html
    assert 'read ${asked === 1 ? "it" : "them"}, don\'t ask again' in html


def test_the_three_tours_look_alike_and_the_spot_follows_the_page():
    css, js = read("style.css"), read("tour.js")
    # a workshop page's h2 is in capitals: the tour's titles aren't, on any page (the store's never were)
    rule = css[css.index(".tour h2, body.site .tour h2 {"):]
    assert "text-transform: none" in rule[:rule.index("}")]
    # the store's tour button is sticky over the menu: it steps back without going see-through
    quiet = css[css.index(".kai-ask.tour-quiet {"):]
    assert "opacity" not in quiet[:quiet.index("}")]
    # the CRM's list fills in after the card is up: the spot is redrawn when the page or what it lights changes size
    assert "new ResizeObserver(() => { if (!card.hidden) paint(false); })" in js
    assert "grown.observe(document.body); lit.forEach((el) => grown.observe(el));" in js


def test_kais_button_leads_to_the_page_tour_and_kais_card_is_the_tutorial(api):
    # The store's Kai button is its tour. On the CRM and the Help desk it's Ask Kai, and its panel opens with the
    # page's tour on top, so the button says both (UAT row 459).
    for path, has in (("/crm", True), ("/desk", True), ("/traces", False), ("/learn/memory", False)):
        html = api.get(path).text
        assert ("<small>Tour or a question</small>" in html) == has and ("<small>Your coach</small>" in html) != has
    kai, tour = read("kai.js"), read("tour.js")
    assert '<button type="button" class="kai-tour" id="kai-tour" hidden></button>' in kai
    assert "tourOffer();" in kai and "show(false, false); window.PAGE_TOUR?.start?.(open);" in kai
    assert 'go = typeof T?.start === "function"' in kai and "if (PAGE) PAGE.start = (from) =>" in tour
    assert 'const open = document.getElementById(PAGE ? PAGE.open || "" : "tour-open");' in tour
    assert "if (!PAGE && !open) return;" in tour
    assert "A tutorial, about a minute" in kai and 'replace(/ tour$/i, "")' in kai and "cards, about" not in kai
    assert "tm-len" not in tour and "tm-len" not in read("style.css")
    # Kai's card opens on a yellow Tutorial button for the quick tour, and its ✕ folds it into a Show me around button
    # by the title, on both pages (the owner, 2026-12-16: "remove the black box", "the card can be close into show me
    # around", then "i want the tutorial button (yellow) back")
    show = ('<button type="button" class="tm-btn ghost tm-show" id="try-show" hidden><span class="tm-tag">Tutorial</span>'
            ' Show me around</button></p></section>')
    for page, key in (("crm.html", "crm.try"), ("desk.html", "hd.try")):
        html = read(page)
        assert show in html and 'id="try">' in html and html.count('id="tour-me"') == 1
        assert '<button type="button" class="tm-x" id="try-hide" aria-label="Fold the tutorial into Show me around">✕</button>' in html
        assert f'localStorage.setItem("{key}", on ? "" : "hidden")' in html and f'localStorage.getItem("{key}") !== "hidden"' in html
        assert '$("try-hide").addEventListener("click", () => { showTry(false); $("try-show").focus(); });' in html
    css = read("style.css")
    assert "tm-tour" not in css and ".tm-tag {" in css and ".tm-show {" in css and ".tm-tut {" in css
    assert "background: #fcd34d; color: #422006; border: 1px solid #d97706;" in css
    # its display: flex would beat [hidden], and the row would show on every page (it did, in the first UAT run)
    assert ".kai-tour[hidden] { display: none; }" in read("style.css")
