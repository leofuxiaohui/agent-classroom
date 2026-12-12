"""No id appears twice in a unit's page.

A Try it is mounted on a wrapper div (`<div id="nw">`), and its message box used to reuse that id (`<input id="nw">`),
so the page had two elements with one id: `#nw` found the wrapper in one place and the box in another, and a test
that clicked `#nw form button` could not tell which was meant. Each box now has its own id (`nw-q`, `fs-q`, `pk-q`, ...).
"""
import collections
import re
from pathlib import Path

LEARN = Path(__file__).resolve().parent.parent / "web" / "learn"


def test_no_unit_page_writes_the_same_id_twice():
    clashes = {}
    for f in sorted(LEARN.glob("*.html")):
        seen = collections.Counter(re.findall(r'\bid="([\w-]+)"', f.read_text(encoding="utf-8")))
        twice = sorted(k for k, n in seen.items() if n > 1)
        if twice:
            clashes[f.name] = twice
    assert not clashes, clashes


def test_the_message_boxes_have_their_own_ids():
    for name, ids in {"prompt.html": ["co-q", "nw-q", "fs-q", "fx-q"], "tools.html": ["pk-q"],
                      "tests.html": ["ft-clear"]}.items():
        html = (LEARN / name).read_text(encoding="utf-8")
        for i in ids:
            assert f'id="{i}"' in html and f"#{i}" in html, (name, i)
