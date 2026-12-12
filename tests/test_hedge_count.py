"""Unit 1's Prompt & examples counts the answers that dodge instead of answering (UAT row 218).

Without a system prompt the model doesn't know which store it works for, so it hedges: "It depends on the retailer",
"Possibly, return periods vary by retailer". The count used to match only "depends", so "Possibly..." slipped through.
"""
import re
from pathlib import Path

HTML = (Path(__file__).resolve().parent.parent / "web" / "learn" / "prompt.html").read_text(encoding="utf-8")


def hedge_re():
    src = re.search(r"const HEDGE = /(.+?)/i;", HTML).group(1)
    return re.compile(src.replace("\\\\", "\\"), re.I)


def test_dodges_count():
    h = hedge_re()
    for s in ["It depends on the store's return policy.",
              "That depends on the retailer's return window.",
              "Possibly—return periods vary by retailer and country.",
              "Return windows vary by store, so check with the store you bought it from.",
              "Most retailers allow returns within 30 days.",
              "Maybe. Three weeks is inside many shops' windows."]:
        assert h.search(s), s


def test_straight_answers_dont():
    h = hedge_re()
    for s in ["Yes! Three weeks is within our 30-day window from delivery.",
              "Happy to help: you have 30 days from delivery, so you're well within it.",
              "Refunds usually reach your card in 5 to 7 days."]:
        assert not h.search(s), s


def test_one_paragraph_says_what_the_student_found():
    # the counts are in the difference line; the paragraph under it adds only what the difference line doesn't:
    # how far apart each side's lengths were, and "bunch together" only when B's really are closer (overlap fix)
    assert "<p>Same model, same question.${dots}</p>" in HTML and "answers dodged with" not in HTML
    assert "spreadOf(b) < spreadOf(a)" in HTML and "<b>B</b>'s dots bunch together" in HTML and "<b>B</b>'s dots aren't closer this time" in HTML
    # and first, one line on what differed in this run: A's guesses, then the store's rule said straight in B's answers, and the lengths
    assert '<p class="fs-diff"><b>The difference:</b> ${diff}</p>' in HTML and "<b>B</b> gave ${esc(store)}'s ${esc(days)} days in ${said(b)} of ${b.length}" in HTML
    assert "far fewer answers were likely" not in HTML and "the model has to guess which store" not in HTML
    assert '`<span class="ab">A</span>No system prompt`)}${strip(b, `<span class="ab ab-b">B</span>With a system prompt`)' in HTML
