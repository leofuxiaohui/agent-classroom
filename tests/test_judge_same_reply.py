"""Unit 11's Lesson 2 shows a code check and a judge on the same reply, once both replies are graded (UAT.md row 888).
COURSE_SOP E25: a drawing that answers the lesson's question appears after the press.
Run: uv run pytest -q tests/test_judge_same_reply.py
"""
import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parents[1] / "web" / "learn" / "judge.html").read_text(encoding="utf-8")
GRADE = PAGE[PAGE.index("function gradeIt("): PAGE.index("function sameReply(")]
SAME = PAGE[PAGE.index("function sameReply("): PAGE.index("  // ---- 2. the rubric")]


def test_it_opens_only_once_both_replies_are_graded():
    assert "graded.size === EXAMPLES.length" in GRADE and GRADE.count("sameReply(") == 1
    assert "Grade both, and a code check and a judge will read the same reply." in GRADE


def test_the_code_check_really_finds_its_word_and_the_guess_has_none():
    word, said, guess = re.search(r'const word = "(.*?)", said = "(.*?)", guess = "(.*?)";', SAME).groups()
    assert word in said.lower(), "the PASS is true: the word is in the reply"
    assert word not in guess.lower() and "because" not in guess, "the quick check's word stays the check's own"
    assert "made-up reply" in SAME, "the two replies above are real, and this one isn't"


def test_it_leaves_the_idea_to_the_takeaway():
    assert "only a reader can" not in SAME and 'idea: "Some rules leave no sign in the text that code can find, so only a reader can grade them."' in PAGE
