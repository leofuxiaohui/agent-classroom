"""A *For builders* fold gives no command to type: it names the file, says what it does, and puts what to have done in
an Ask your coding agent line (COURSE_SOP G21). The eight challenges went to a coding agent first (G20); the folds
around them still said to run `uv run ...`, use a terminal or stop the site with Ctrl+C. The fold's own words and the
functions it calls to draw its lab are read here; UAT.md row 546 opens every fold in a browser.
Run: uv run pytest -q tests/test_builders_no_terminal.py
"""
import re
from pathlib import Path

import pytest

from test_folds import FILES, _braced, folds

ROOT = Path(__file__).resolve().parents[1]
TYPE_IT = re.compile(r"uv run|\bterminal\b|Ctrl\+C|pytest -q|git apply|npm |curl ", re.I)


def fold_text(src: str, fold: str) -> str:
    """The fold, and the body of each function in this file it calls (its lab is drawn by one when it opens)."""
    calls = set(re.findall(r"\b([a-zA-Z_]\w*)\(", fold))
    bodies = [_braced(src, m.end()) for name in sorted(calls) for m in re.finditer(rf"\bfunction {name}\(", src)]
    return "\n".join([fold, *bodies])


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_no_fold_gives_a_command_to_type(path):
    src = path.read_text(encoding="utf-8")
    for f in folds(src):
        hit = TYPE_IT.search(fold_text(src, f))
        assert not hit, f"{path.name}: a builders fold says {hit.group(0)!r} near {fold_text(src, f)[max(0, hit.start() - 80):hit.end() + 40]!r}"


def test_the_asks_are_one_request_each_in_quotes():
    asks = [a for p in FILES for a in re.findall(r'<p class="ls-agentask"><b>Ask your coding agent</b>(.*?)</p>', p.read_text(encoding="utf-8"))]
    assert len(asks) >= 12, len(asks)  # tests, launch, fix (2), prove (4), observe (2), vectors, beyond
    for a in asks:
        assert a.startswith("“") and a.endswith("”") and "<" not in a, a


def test_the_ask_has_its_style():
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".ls-agentask {" in css and ".ls-agentask > b {" in css
    # its own class: .ls-ask is the Try it's question box, and a skin restyles that one (2026-12-09)
    assert css.count(".ls-agentask {") == 1
