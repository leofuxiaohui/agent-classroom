"""Bugs the UAT sweep after the overlap fix found in the unit pages, one test each.

Run: uv run pytest -q tests/test_uat_sweep_fixes.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"


def page(name: str) -> str:
    return (LEARN / f"{name}.html").read_text(encoding="utf-8")


def test_narrow_spread_says_1_word_not_1_words():
    # prompt#narrow: B's answers can be 1 word apart; the spread line counts it with wd(), never a bare "words".
    p = page("prompt")
    assert "${spreadOf(b)} words apart" not in p
    assert p.count("<b>B</b>'s answers were ${wd(spreadOf(b))} apart at most") == 2
