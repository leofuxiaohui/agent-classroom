"""Two store papercuts the iOS Simulator pass found (2026-12-18). The browser checks are UAT row 763
(scripts/uat/phone_lane.py); these keep the fixes from being undone by hand."""
import pathlib
import re

WEB = pathlib.Path(__file__).resolve().parents[1] / "web"
read = lambda name: (WEB / name).read_text(encoding="utf-8")


def test_the_store_heros_buttons_leave_pennys_bubble_its_lane_on_a_phone():
    css = read("style.css")
    lane = re.search(r"body:has\(#cl-launch\) \.shop-hero \.shop-ctas \{ padding-right: (\d+)px; \}", css)
    bubble = re.search(r"#cl-launch \{ width: (\d+)px; height: \d+px; right: max\((\d+)px", css)
    assert lane and bubble, "the hero's lane rule or the phone bubble's size moved"
    # the lane is the bubble's width plus its gap to the edge, less the page's own 16 px padding, plus 4 px to spare
    assert int(lane[1]) >= int(bubble[1]) + int(bubble[2]) - 16 + 4
    assert "body:has(#cl-launch) .shop-hero .shop-ctas .shop-btn { flex: 0 1 auto; }" in css, "stretched, Get help reaches the bubble"
    assert css.index(lane[0]) > css.index("@media (max-width: 860px)"), "the lane is for a phone only"


def test_pennys_log_keeps_its_bottom_in_view_when_it_gets_shorter():
    js = read("widget.js")
    i = js.index("let logH = 0;")
    block = js[i:i + 260]
    assert "new ResizeObserver" in block and "log.scrollTop += logH - h" in block and ".observe(log)" in block
