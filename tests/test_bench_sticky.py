"""The Agent page's test bench stays in view at the foot of the page (UAT row 151).

On a laptop the bench is a sticky column in .ag-grid. A sticky item can't leave its grid row, and main's 120px bottom
padding sits under the grid, so at the bottom of the page the row ended 120px above the window and pushed the bench
up: at 1280x800 its "Test bench" header was 80px off screen. .ag-main grows into that padding and .ag-grid's negative
margin gives the space back, so the row reaches within 16px of the window's bottom and the page is as tall as before.
"""
import re
from pathlib import Path

CSS = (Path(__file__).resolve().parent.parent / "web" / "style.css").read_text(encoding="utf-8")


def block(query):
    start = CSS.index(query)
    depth, i = 0, CSS.index("{", start)
    for j in range(i, len(CSS)):
        depth += {"{": 1, "}": -1}.get(CSS[j], 0)
        if depth == 0:
            return CSS[i:j]
    raise AssertionError(query)


def px(rule, prop, css):
    m = re.search(re.escape(rule) + r"\s*\{[^}]*?" + prop + r":\s*(-?\d+)px", css)
    assert m, (rule, prop)
    return int(m.group(1))


def test_the_bench_row_reaches_into_mains_bottom_padding():
    two_cols = block("@container (min-width: 900px)")
    main_pad = int(re.search(r"\nmain \{[^}]*padding: \d+px \d+px (\d+)px", CSS).group(1))
    top = px(".ag-bench", "top", two_cols)
    grow, back = px(".ag-main", "padding-bottom", two_cols), px(".ag-grid", "margin-bottom", two_cols)
    assert grow == -back, "the row grows into main's padding and the page stays as tall"
    assert grow == main_pad - top, "the row ends where the bench's sticky top leaves it: 16px above the window's bottom"


def test_only_the_two_column_layout_changes():
    # Narrower (or with Kai open) the bench is a card after the switches, and on a phone it opens full screen.
    outside = CSS.replace(block("@container (min-width: 900px)"), "")
    assert ".ag-main { padding-bottom" not in outside and ".ag-grid { margin-bottom" not in outside
