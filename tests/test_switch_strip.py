"""The chat's "Switches changed" strip resets the switches when it's on the Agent page, instead of linking to them.

On the bench the strip used to say "Reset them on this page" as a link to #switches: on /agent#switches that did
nothing at all, and it never reset anything. Now it's a Reset them button that calls Switches.reset(), the same
POST /api/config/reset as the switches' own Reset to finished agent, so the switches and the strip redraw together.
In the store it still links to the Agent page. UAT row 341 (scripts/uat/switch_strip.py) checks it in a browser.
Run: uv run pytest -q tests/test_switch_strip.py
"""
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"
WIDGET = (WEB / "widget.js").read_text(encoding="utf-8")
SWITCHES = (WEB / "switches.js").read_text(encoding="utf-8")
CSS = (WEB / "style.css").read_text(encoding="utf-8")


def test_the_bench_strip_is_a_reset_button_not_a_link_to_itself():
    assert '<a href="#switches">Reset them on this page</a>' not in WIDGET
    assert '<button type="button" class="cl-sw-reset">Reset them</button>' in WIDGET
    assert 'e.target.closest(".cl-sw-reset")) window.Switches?.reset()' in WIDGET


def test_the_store_strip_still_links_to_the_agent_page():
    assert '<a href="/agent#switches">Reset them on the Agent page</a>' in WIDGET


def test_switches_share_one_reset():
    assert "const reset = async () => draw(await post(\"/api/config/reset\"));" in SWITCHES
    assert "    reset,  //" in SWITCHES, "window.Switches.reset is the one the strip calls"


def test_the_button_reads_like_the_link_it_replaces():
    assert ".cl-sw-reset {" in CSS and "text-decoration: underline" in CSS.split(".cl-sw-reset {")[1].split("}")[0]
