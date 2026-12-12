"""Why each answer is right or wrong: once you answer a check, every option shows its reason (the why under the
right one, the miss under each wrong one); each unit's end screen lists your answers; Learn lists your mistakes
from every unit. The engine is web/learn/lesson.js, the list is on Learn (web/units.html)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
SCORE = (ROOT / "web" / "units.html").read_text(encoding="utf-8")


def mark_check() -> str:
    return ENGINE.split("function markCheck()", 1)[1].split("\n    }\n", 1)[0]


def test_every_option_says_why_once_answered():
    body = mark_check()
    # the right one gets the why, every wrong one its miss: not only the one you picked
    assert 'a === q.answer ? q.why : q.miss?.[a]' in body
    assert "du-why" in body and "du-miss" in body
    assert "a === j && j !== q.answer && q.miss" not in body, "the miss shows under every wrong option, not just yours"
    assert "Your answer" in body, "the option you picked is marked"


def test_the_bar_does_not_repeat_the_why():
    foot = ENGINE.split("function foot()", 1)[1].split("function finish()", 1)[0]
    assert "linked(q.why" not in foot, "the why is under the right option now; the bar says where to look"
    assert "Each option now says why" not in foot, "each option already says why under it; the bar doesn't say so again"
    # Row 386: two short lines. On a miss the letter of the green option above, not its whole text again.
    assert '<button type="button" class="du-ask" data-why>Ask Kai →</button>' in foot
    assert "Still have doubts?" not in foot and "The answer: <b>" not in foot
    assert "✗ Not quite. It's ${letter}." in foot and 'const letter = "ABCD"[order(q).indexOf(q.answer)];' in foot
    assert '<p class="du-fbline">${ask}${savedLine()}</p>${coreNext()}</div>' in foot


def test_the_end_screen_has_your_answers():
    assert "function reviewHtml()" in ENGINE and 'tag("?", "Your answers")' in ENGINE
    end = ENGINE.split("function endHtml()", 1)[1].split("function checkWork(b)", 1)[0]
    assert "reviewHtml()" in end


def test_mistakes_are_saved_for_progress():
    assert "learn.wrong.${L.id}" in ENGINE
    save = ENGINE.split("const save = () =>", 1)[1].split("\n", 1)[0]
    assert "saveWrong()" in save, "every save updates the Mistakes list"
    for field in ("picked:", "miss:", "answer:", "why:", "fixed:"):
        assert field in ENGINE.split("function saveWrong()", 1)[1].split("function reviewHtml()", 1)[0]


def test_progress_lists_mistakes_from_every_unit():
    assert 'id="mistakes"' in SCORE and 'startsWith("learn.wrong.")' in SCORE
    assert 'id="miss-fixed"' in SCORE, "the ones you fixed can be shown too"
    assert "units.sort((a, b) => a.n - b.n)" in SCORE, "in unit order"


def test_the_answer_bar_shares_no_styles_or_clicks_with_the_feedback_card():
    # Row 386, COURSE_SOP F13. The bar's verdict is a div.du-fb and so is nothing else; the unit-end card is a
    # section.du-fb. Its card styles made a white box inside the bar, and its click router swallowed Ask Kai → and
    # the core path's link in the bar (both dead since the card came in).
    root = Path(__file__).resolve().parents[1] / "web"
    css = (root / "style.css").read_text(encoding="utf-8") + (root / "skins.css").read_text(encoding="utf-8")
    assert re.search(r"(?m)^section\.du-fb \{ max-width: 560px;", css)
    assert not re.search(r"(?m)^(:where\([^)]*\) )?\.du-fb \{", css), "a bare .du-fb rule reaches the answer bar too"
    assert 'if (b.closest("section.du-fb")) return fbAct(b);' in ENGINE and 'b.closest(".du-fb")' not in ENGINE
    assert 'root.querySelector("section.du-fb")' in ENGINE and 'root.querySelector(".du-fb")' not in ENGINE
