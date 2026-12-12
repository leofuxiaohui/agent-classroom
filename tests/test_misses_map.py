"""The map in Keyword misses' builders fold shows both searches (UAT row 314).

It had one arrow, keyword search's, and named vector search only in the caption, so a reader saw a question jump to
the wrong article and no reason why. On a phone the one wide drawing shrank to about 6px type. Now each layout draws
both arrows with a legend, and a phone gets a tall layout of its own. Where the words sit is checked in the browser
(scripts/uat/deep_links.py: nothing runs off, overlaps or sits under an arrow)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "web" / "learn" / "knowledge.html").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def layouts():
    return re.findall(r'<svg viewBox="0 0 (\d+) \d+" class="kn-map (wide|tall)".*?</svg>', PAGE, re.S)


def test_a_wide_map_and_a_tall_one():
    found = {kind: width for width, kind in layouts()}
    assert found == {"wide": "680", "tall": "340"}


def test_each_draws_both_searches_with_a_legend():
    for m in re.finditer(r'class="kn-map (wide|tall)".*?</svg>', PAGE, re.S):
        svg = m.group(0)
        ends = re.findall(r'marker-end="url\(#kn-.-(ok|no)\)"', svg)
        assert sorted(ends) == ["no", "ok"], m.group(1)  # vector search (ok) and keyword search (no)
        # The wide map's legend is KEY(); the tall one writes it out, on two lines each.
        assert "KEY(" in svg or ("Vector search" in svg and "Keyword search" in svg), m.group(1)
        assert "Riley's question" in svg and "MEANS: RETURNS" in svg and "MEANS: BROKEN ITEMS" in svg


def test_a_phone_gets_the_tall_one():
    assert re.search(r"\.kn-map\.tall \{[^}]*display: none", CSS)
    assert re.search(r"@media \(max-width: 600px\) \{ \.kn-map\.wide \{ display: none; \} \.kn-map\.tall \{ display: block; \} \}", CSS)
