"""The Agent page's switch rows read at a glance, and each toggle is a pill with its knob inside it.

- Each row's name is bold (web/switches.js puts it in <b class="sw-name">), its help stays plain.
- A skin's line round the panel's boxes skips the toggles: a border shrank the 46 x 28 track under the knob
  (style.css places the knob for it), so Cream paper drew a rounded box with the knob over its right edge.
  The toggle gets the line as a ring outside it instead.
- On a phone, a dropdown (Prompt, Search) goes under the words instead of squeezing them to a third of the row.
UAT row 345 (scripts/uat/switch_rows.py) checks it in a browser.
Run: uv run pytest -q tests/test_switch_rows.py
"""
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"
SWITCHES = (WEB / "switches.js").read_text(encoding="utf-8")
CSS = (WEB / "style.css").read_text(encoding="utf-8")
SKINS = (WEB / "skins.css").read_text(encoding="utf-8")


def test_the_name_is_bold_and_its_own_line():
    assert '<b class="sw-name">${label}</b><small>${help}</small>' in SWITCHES
    rule = CSS[CSS.index(".sw .sw-name {"):][:120]
    assert "display: block" in rule and "font-weight: 700" in rule


def test_a_skins_border_skips_the_toggles():
    assert ":where([data-skin]) .panel input:not([type=checkbox])" in SKINS
    assert ":where([data-skin]) .panel input," not in SKINS, "a border on the toggle pushes its knob out of the track"
    assert ":where([data-skin]) .sw input[type=checkbox] { box-shadow: 0 0 0 2px var(--ink); }" in SKINS
    assert ':where([data-skin="soft"]) .sw input[type=checkbox] { box-shadow: 0 0 0 1.5px var(--edge-d); }' in SKINS


def test_on_a_phone_wide_controls_go_under_the_words():
    q = CSS[CSS.index("@media (max-width: 560px) { .sw:has("):][:300]
    assert ".sw:has(> :is(select, a, span)) { flex-wrap: wrap;" in q
    assert ".sw:has(> :is(select, a, span)) > div { flex: 1 1 100%; }" in q and ".sw > select { max-width: 100%; }" in q
