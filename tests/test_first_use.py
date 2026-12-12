"""A word is explained where you first meet it, not units later: tokens in Unit 1, p50 and p95 in Unit 12's first
lesson. And the course says Penny is "she" and only claims what was measured. UAT.md row 134 walks through it.
Run: uv run pytest -q tests/test_first_use.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def bodies(unit: str) -> list[str]:
    """Each lesson's Read text, in order."""
    src = (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")
    return re.findall(r"body: \(\) => `(.*?)`,\n", src, re.S)


def test_tokens_are_explained_in_unit_1s_first_lesson():
    """In its Read or its Takeaway: the Takeaway shows right after the Try it, so it's still where you first meet the word."""
    src = (ROOT / "web" / "learn" / "prompt.html").read_text(encoding="utf-8")
    first = src.split('id: "next"', 1)[1].split('{ id: "', 1)[0]
    assert "<b>tokens</b>" in first and "pieces of words" in first


def test_p50_and_p95_are_explained_before_the_cards_use_them():
    first = bodies("watch")[0]
    assert "<b>p50</b>" in first and "<b>p95</b>" in first and "1 in 20" in first


def test_temperature_is_a_claim_we_measured():
    src = (ROOT / "web" / "learn" / "prompt.html").read_text(encoding="utf-8")
    card = src.split('id: "next"', 1)[1].split("builders: {", 1)[1].split("} }", 1)[0]
    assert "temperature: 0.2" in card and "Claude 5.5" in card and "P.models[0]" not in card, \
        "we measured Claude 5.5 refusing it, so say that"


def test_penny_is_she_in_the_first_days():
    book = (ROOT / "WORKSHOP.md").read_text(encoding="utf-8").split("## Day 3", 1)[0]
    assert "have it answer" not in book and "so it either guesses" not in book
