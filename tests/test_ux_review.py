"""The UX review's fixes (UAT rows 152 to 162): each is pinned here by the code that makes it. No model calls."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"


def read(name):
    return (WEB / name).read_text(encoding="utf-8")


CSS = read("style.css")


def test_the_end_screen_puts_next_under_the_score_and_folds_the_answers():
    js = read("learn/lesson.js")
    assert 'class="du-go big du-next"' in js and ".du-next {" in CSS
    end = js.split('<div class="du-endnav">', 1)[1].split("</div>", 1)[0]
    assert "Next:" not in end  # not at the bottom any more
    assert '<details class="du-answers"><summary>' in js and '<details class="du-answers" open' not in js


def test_the_intro_bar_stays_at_the_bottom_on_a_phone():
    assert ".du-foot.intro { position: static; }" not in CSS
    assert ".du-foot.intro { position: sticky; }" in CSS


def test_the_locked_certificate_says_saved_and_points_to_the_next_unit():
    cert = read("certificate.html")
    assert 'class="ct-saved" role="status"' in cert and "Saved. It shows on the certificate below." in cert
    assert 'class="ct-next ${t.cls}"' in cert and 'class="ct-pring"' in cert and ".ct-next" in cert.split("@media print", 1)[1]


def test_the_buy_bar_comes_once_add_has_gone_by():
    shop = read("shop.js")
    # Not on the first screen, where Add is still below the fold: only once it has scrolled up off the screen.
    assert "const gone = add.getBoundingClientRect().bottom <= 0;" in shop
    # Read on scroll: a flick past Add never crossed the screen's edge with it in view, so an observer never fired.
    assert 'addEventListener("scroll", soon, { passive: true });' in shop and "IntersectionObserver(([e])" not in shop


def test_pennys_reply_shows_a_card_for_each_product():
    widget = read("widget.js")
    assert 'class="cl-prods"' in widget and "products: data.products" in widget
    assert 'data-add="${esc(p.title)}"' in widget and '"/api/cart/add"' in widget and "Pick a ${esc(p.pick)}" in widget
    assert ".cl-prod {" in CSS and ".cl-prod-add" in CSS


def test_pennys_bubble_is_smaller_on_a_phone_and_the_page_scrolls_clear_of_it():
    tabs = CSS.split("/* ---- phones: five tabs along the bottom", 1)[1]
    assert "#cl-launch { width: 48px; height: 48px; right: max(14px, env(safe-area-inset-right));" in tabs
    assert "body:has(.tabs):has(#cl-launch) main { padding-bottom: calc(132px" in tabs


def test_an_empty_cart_is_a_card_with_a_way_on():
    cart = read("cart.js")
    assert "Your cart is empty</h2>" in cart and 'href="/shop#shop">Browse the shop</a>' in cart
    assert 'class="cart-ask" data-ask="${esc(ASK_ADD)}"' in cart  # widget.js's data-ask: one tap asks Penny
    assert cart.count("emptyCard(bot,") == 2  # the cart and the checkout
    assert ".cart-empty img" in CSS


def test_the_agent_page_has_a_test_pill_on_a_phone():
    widget = read("widget.js")
    assert 'id: "bench-fab"' in widget and "Test ${esc(bot)}" in widget and "IntersectionObserver" in widget
    assert ".bench-fab { display: inline-grid;" in CSS and "width: 52px; height: 52px; padding: 0; border: 0; border-radius: 50%;" in CSS and "@media (min-width: 521px) { .bench-fab { display: none; } }" in CSS


def test_crm_tags_are_short_with_the_reason_under_them():
    crm = read("crm.html")
    assert '"Team only"' in crm and "reads these`" in crm and 'class="sees-why"' in crm
    assert "Team only ·" not in crm and "<code>start_return</code>" in crm and ".sees-why {" in CSS


def test_turns_in_a_conversation_are_lean_rows():
    traces = read("traces.html")
    assert "turns.map(lean)" in traces and 'class="tr-out ${OUT[t.outcome] || "bad"}"' in traces
    assert 'class="tr-secs"' in traces and ".tr.lean .tr-line" in CSS
    lean = traces.split("function lean(t)", 1)[1].split("function row(t)", 1)[0]
    assert "tokens" not in lean and "who(t.customer_id)" not in lean and "llm_calls" not in lean


def test_every_count_of_units_uses_the_required_ones():
    xp, kai, landing = read("xp.js"), read("kai.js"), read("landing.html")
    later = xp.split("function later(", 1)[1].split("\n  }\n", 1)[0]
    assert 'units.filter((el) => !el.hasAttribute("data-optional"))' in later
    assert "of ${req.length}</b> units done" in later and 'aria-valuemax="${req.length}"' in later
    assert "units().filter((u) => !u.optional)" in kai and 'optional: a.hasAttribute("data-optional")' in kai
    assert "L.units.filter((u) => !u.optional)" in landing
