"""A unit on a phone (web/learn/lesson.js): focus mode, the sheet of lessons, and "Ask Kai why".

No browser here, so these read the code and check the pieces are wired together. UAT.md walks through them by hand.
Run: uv run pytest -q tests/test_learn_phone.py
"""
import re
import subprocess
from pathlib import Path

from agent import knowledge

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
LESSON = (WEB / "learn" / "lesson.js").read_text(encoding="utf-8")
KAI = (WEB / "kai.js").read_text(encoding="utf-8")
CSS = (WEB / "style.css").read_text(encoding="utf-8")


def phone_css() -> str:
    """Every rule inside a (max-width: 860px) block, run together."""
    out, i = [], 0
    while (i := CSS.find("@media (max-width: 860px) {", i)) != -1:
        depth, j = 0, CSS.index("{", i)
        for k in range(j, len(CSS)):
            depth += {"{": 1, "}": -1}.get(CSS[k], 0)
            if depth == 0:
                out.append(CSS[j:k])
                break
        i = k
    return "\n".join(out)


def test_focus_mode_shows_the_blocks_of_a_lesson_in_their_order():
    # Continue reveals them one at a time, in the order every lesson has (Read, Try it, Takeaway, Quick check).
    order = [LESSON.index(f'data-blk="{b}"') for b in ("Read", "Try it", "Takeaway", "Quick check")]
    assert order == sorted(order)
    assert "data-reveal" in LESSON and "function reveal()" in LESSON
    assert ".du-later { display: none !important; }" in phone_css()


def test_focus_mode_is_for_a_new_lesson_on_a_phone_only():
    # A lesson you've seen or answered opens whole, and a wide screen never folds.
    fresh = next(l for l in LESSON.splitlines() if l.strip().startswith("fresh = "))
    line = next(l for l in LESSON.splitlines() if l.strip().startswith("shown = "))
    assert "!seen.has(" in fresh and "ans[" in fresh  # a lesson you haven't opened or answered yet
    assert "fresh" in line and "matchMedia(PHONE)" in line
    assert 'const PHONE = "(max-width: 860px)";' in LESSON


def test_the_lessons_sheet_replaces_the_row_of_pills_on_a_phone():
    assert 'data-sheet aria-haspopup="dialog"' in LESSON
    assert re.search(r'Sheet\.open\(\{\s*name: "lessons".*full: false', LESSON, re.S), "Back must close the sheet"
    assert re.search(r"\.du-stepbar[^{]*\{ display: none; \}", phone_css())
    assert re.search(r"\.du-pick, \.du-prog, \.du-sheet, \.du-shade \{ display: none; \}", CSS), "hidden on a wide screen"


def test_a_wrong_answer_can_ask_kai_why():
    assert "data-why" in LESSON and "window.Kai?.ask(" in LESSON
    # kai.js loads after the lesson starts, so the button checks for Kai's button, not window.Kai.
    assert 'document.getElementById("kai-open")' in LESSON
    # Ask Kai is a link at the end of the why, right or wrong, not a second button beside Continue.
    assert '<button type="button" class="du-ask" data-why>Ask Kai →</button>' in LESSON and "Still have doubts?" not in LESSON
    assert not re.search(r'<button[^>]*du-why', LESSON) and "I got it right" in LESSON  # .du-why is the reason under the right option
    assert "Sure? Check it." not in LESSON  # once you've picked, Check is the only thing to say
    assert "window.Kai = {\n    ask: (text, opts = {}) =>" in KAI  # and quote, for words picked on the page (tests/test_kai_here.py)


def test_the_search_terms_check_matches_the_real_search():
    # The word-search lesson's Try it (Unit 21, lesson 1) runs the real tokenizer, so the quiz answer must agree with it.
    assert knowledge.tokenize("Do my kettles have a warranty?") == ["kettle", "have", "warranty"]
    text = (WEB / "learn" / "vectors.html").read_text(encoding="utf-8")
    assert 'const QS = ["Do my kettles have a warranty?",' in text and 'id="sr" value="${esc(QS[0])}"' in text
    # The final check's BM25 question quotes the shipped index: "descale" is in one chunk, and "descaling my kettle"
    # keeps only "kettle", so the descale section ranks 5th, outside her 3. The Day 2 mission adds a section to the help
    # center, so once you (or its solution patch) have, the ranks are yours.
    ix = knowledge.index()
    descale = sum("descale" in d for d in ix.docs)
    assert descale == 1 and "Only the descale section has the word “descale”" in text
    assert knowledge.tokenize("descaling my kettle") == ["descaling", "kettle"]
    edited = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "data/articles"], cwd=ROOT).returncode != 0
    if not edited:
        top = [c for _, c in ix.search("descaling my kettle", k=5)]
        assert {c.title for c in top} == {"Gooseneck Kettle Guide"} and "descale" in knowledge.tokenize(top[4].section)
        assert "5th: “descaling” isn't “descale” to it" in text and "lands 5th, outside her 3" in text
    assert "descale" in knowledge.tokenize(ix.search("How do I descale my kettle?", k=1)[0][1].section)


def test_a_long_pytest_path_in_the_work_line_wraps_on_a_phone():
    # Fix and Prove's status line ("0 of 4 tests pass. Run: uv run pytest challenges/test_day2_customers_words.py") is a
    # flex item: without min-width: 0 it won't shrink below that path, the page grows to 470px and Continue goes off screen.
    rule = re.search(r"\.du-work-st > \[data-now\] \{([^}]*)\}", CSS)
    assert rule and "min-width: 0" in rule.group(1) and "overflow-wrap: anywhere" in rule.group(1)
    assert '<span data-now>' in LESSON and 'class="du-work-st"' in LESSON
