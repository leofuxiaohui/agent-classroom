"""Course pages carry none of the plain AI tells (COURSE_SOP.md rule C5).

Only phrases with no innocent use are listed, so a hit is always worth rewriting. Where a phrase has one ("know the
result?" in a check), the pattern matches only the tell ("The result?" opening a sentence). The humanizer pass in every
review catches the rest by eye.
A new tell that a review finds goes in TELLS, with a dated line in the SOP's Lessons log.
Run: uv run pytest -q tests/test_ai_tells.py
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGES = sorted((ROOT / "web" / "learn").glob("*.html")) + [ROOT / "web" / "agent.html"] + sorted((ROOT / "blog").glob("*.md"))  # blog: BLOG_SOP.md E1

TELLS = [
    # Stock AI words and hype
    r"\bdelve", r"\bseamless(ly)?\b", r"\bgame[- ]chang", r"\bunleash", r"\bsupercharg", r"\bcutting[- ]edge\b",
    r"\bsecret sauce\b", r"\bsilver bullet\b", r"\bsuperpower", r"\bholy grail\b", r"\ba testament to\b",
    r"\btapestry\b", r"\bin today's\b", r"\bbuckle up\b", r"\brest assured\b", r"\bmake no mistake\b",
    r"\blet that sink in\b", r"\bit's worth noting\b", r"\bit's important to note\b", r"\bin conclusion\b",
    r"\bis here to help\b", r"\bharness the power\b", r"\bunlock the (power|potential|full)\b",
    # Staged openers and closers
    r"\bhere's the (thing|kicker|catch)\b", r"\blet's dive\b", r"\bdive (right )?in\b", r"\bthe real magic\b",
    r"\bmagic happens\b", r"\bplot twist\b", r"\bsimple as that\b", r"\band that's the point\b",
    r"(?:^|[.!?>\"“]\s*)the (result|catch|twist|best part)\?",  # as a sentence: "The result? ..."
    # Staged contrast: "It isn't just X. It's Y."
    r"\b(isn't|is not|it's not)( just| only| about)? [^.?!<\"]{1,40}[.;,] (it's|it is)\b",
]
PATTERN = re.compile("|".join(f"(?:{t})" for t in TELLS), re.I)


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_no_ai_tells(page):
    text = page.read_text(encoding="utf-8")
    hits = [text[max(0, m.start() - 40):m.end() + 40].replace("\n", " ") for m in PATTERN.finditer(text)]
    assert not hits, f"{page.name}: rewrite these in plain words (COURSE_SOP.md C5): {hits}"


@pytest.mark.parametrize("line", [
    "Penny is here to help with your order.", "Let's dive in.", "The result? A happy customer.",
    "It isn't just a chatbot. It's a teammate.", "Tools unleash the model.", "A seamless hand-off",
])
def test_the_pattern_catches_each_kind(line):
    assert PATTERN.search(line), line


@pytest.mark.parametrize("line", [
    "pastes the best parts into the request", "watch the slowest turns (p95), not only the middle",
    "Where's the fix?", "How does the second call know the result?", "ask if that's it.", "the secrets FAIL",
    "One more thing the model can act on.",
])
def test_plain_lines_pass(line):
    assert not PATTERN.search(line), line
