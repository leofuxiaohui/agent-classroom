"""The desktop polish pass: page headers, the gate card, the tour, Kai's hint, Traces, and the store's cart and orders.
These read the pages and their scripts; nothing here calls a model."""
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server

WEB = Path(__file__).resolve().parent.parent / "web"


@pytest.fixture
def api():
    return TestClient(server.app)


def read(name: str) -> str:
    return (WEB / name).read_text(encoding="utf-8")


def test_every_workshop_page_has_the_same_header_and_names_its_unit(api):
    for path, kicker in [("/traces", "Unit 8 · Tracing"), ("/monitor", "Unit 12 · Monitoring"),
                         ("/review", "Unit 9 · Error analysis"), ("/crm", "Store tool"), ("/desk", "Store tool")]:
        page = api.get(path).text
        assert re.search(r'<section class="hero [^"]*page-head">', page), path
        # Monitor's label links the unit that teaches it (UAT row 682)
        assert re.search(rf'<p class="ls-kicker">(?:<a href="/learn/[a-z]+">)?{kicker}', page), path
        assert "__UNIT" not in page, path  # every __UNIT:x__ is filled in by its unit's number and name
    assert server._unit_names("__UNIT:nope__") == "__UNIT:nope__"  # an unknown unit is left alone, so a test sees it


def test_no_page_still_counts_13_units():
    for f in WEB.rglob("*"):
        if f.suffix in (".html", ".js"):
            assert not re.search(r"(Unit|unit) \$?\{?\w*\}? ?of 13\b|\d+ of 13 units", f.read_text(encoding="utf-8")), f


def test_the_gate_card_shows_how_far_you_are_and_hides_the_page_behind_it():
    xp, css = read("xp.js"), read("style.css")
    assert "later-bar" in xp and "units done" in xp and "more to open it" in xp
    assert "inert" in xp  # the blurred page behind the card can't be tabbed into
    # The card's styles are only for the gate: Progress uses "later" on its evals box too.
    assert re.search(r"^main > \.later \{ position: absolute", css, re.M)
    assert not re.search(r"^\.later \{", css, re.M)


def test_the_tour_can_be_skipped_and_kai_waits_before_he_says_hello():
    tour, kai = read("tour.js"), read("kai.js")
    assert "Skip tour" in tour and "tour-quiet" in tour
    assert "kai.hinted" in kai and "20000" in kai  # once per student, after 20 seconds
    assert "/learn/" in kai  # only on a unit's page


def test_traces_has_quick_views_more_filters_and_groups_by_default():
    page = read("traces.html")
    for quick in ('data-quick=""', 'data-quick="look"', 'data-quick="person"'):
        assert quick in page
    assert ">More filters<" in page
    assert 'localStorage.getItem("tr.group") !== "0"' in page  # grouped unless you turned it off
    assert "↳ reply to __ASSISTANT__" in page  # a short reply says what it answered


def test_traces_filters_say_whats_on():
    """UAT row 421: a lesson's "see traces" link set a filter the page didn't name, the More filters badge counted the
    set of traces as a filter, the menus had no names, and the signals used other words than Unit 12's table."""
    page = read("traces.html")
    head = page[page.index('<h3 class="tr-h">'):page.index("</h3>")]
    assert "Traces in" in head and 'id="source"' in head  # the set is in the title, not among the filters
    assert 'id="tr-on"' in page and "Remove filter:" in page and ">Clear all<" in page  # a chip per filter, × drops it
    assert '+ ($("source").value !== "chat")' not in page  # the badge counts only real filters
    for name in ("Day", "Version", "Outcome", "Code check", "Signal", "Customer", "Tool", "Order"):
        assert f"<span>{name}</span>" in page, f"the {name} menu is named"
    assert '<div class="tr-g">Narrow the list</div>' in page and '<div class="tr-g">Show</div>' in page
    for code, words in (("asked_for_person", "Asked for a person"), ("rephrased", "Said it again"), ("handed_off", "Handed to a person")):
        assert f'{code}: "{words}"' in page, f"{code} reads {words}, as in Unit 12"
    assert 'id="refresh"' not in page and "Clear filters" not in page  # live sets refresh every 5 s; Clear all replaces it
    assert "wide(true)" not in page  # a link's filter shows as a chip, so the menus stay shut


def test_the_cart_has_a_summary_card_and_one_demo_notice(api):
    cart = read("cart.js")
    assert 'class="cart-grid"' in cart and 'class="cart-card"' in cart
    assert "Shipping" in cart and "Subtotal" in cart
    assert 'class="demo-tag"' in cart  # the notice is labeled and stands out
    page = api.get("/cart").text
    assert 'class="shop-demo"' not in page  # no second, quieter notice under it


def test_orders_say_when_it_arrives_and_until_when_you_can_return_it(api):
    cart = read("cart.js")
    assert "arrives" in cart and "return by" in cart
    assert '["Track"' in cart and '["Return"' in cart
    assert 'data-window="30"' in api.get("/orders").text  # from returns.window_days in business.yaml


def test_the_store_nav_marks_where_you_are_and_small_categories_go_three_across(api):
    assert 'aria-current", "page"' in read("shop.js")
    page = api.get("/shop/cookware").text
    assert 'class="prods prods-3"' in page  # five products
    assert '<a class="shop-btn" href="/shop/cookware/' in page  # every card has View, not only Ask


def test_lesson_buttons_are_in_sentence_case():
    css = read("style.css")
    rule = re.search(r"^\.du-go \{ flex: none;[^\n]*", css, re.M).group(0)
    assert "uppercase" not in rule
