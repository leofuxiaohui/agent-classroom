"""The Agent page's final check and its Switches (UAT row 366): the review's fixes stay fixed.

- It's the unit's Final check, "where does it live?", with no "ring" in its words, about changes Penny doesn't have yet.
- Each explanation links the lesson that teaches it; a wrong pick also marks the right place.
- The score line says "Units 1 to 7", doesn't repeat Where next's Unit 8, and offers Try again after a pass too.
- The Switches come before the final check, open on one Try it, and hold both prompt switches in one Prompt row.
Run: uv run pytest -q tests/test_agent_quiz.py
"""
import re
from pathlib import Path

from workshop import coach, learn

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "web" / "agent.html").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
SW = (ROOT / "web" / "switches.js").read_text(encoding="utf-8")
WORKSHOP = (ROOT / "WORKSHOP.md").read_text(encoding="utf-8")

QUIZ = re.findall(r'^    \["([^"]+)", "(\w+)", "([^"]+)", "([^"]+)", "([^"]+)"\],$', PAGE.split("const QUIZ = [", 1)[1].split("];", 1)[0], re.M)


def test_it_is_the_final_check_and_says_where_it_lives():
    assert "<h3>Final check: where does it live?</h3>" in PAGE and "Quiz: which ring?" not in PAGE
    assert '<p class="ag-sub">Changes ${esc(A.assistant)} doesn\'t have yet.' in PAGE
    assert len(QUIZ) == 6
    for q, _, why, _, _ in QUIZ:
        assert "ring" not in (q + why).lower(), q
    assert QUIZ[0][2] == "Only the model changes. The prompt, the tools and your code stay the same."
    # Review of Units 0 to 15, round 2 (2026-12-08): Q6 asked about a spend cap from Unit 14, a unit still ahead of
    # you. It asks about the loop limit you set in Unit 5 instead.
    assert QUIZ[5][0] == "Stopping after 3 model calls for one message" and QUIZ[5][3] == "/learn/loop#limit"
    assert QUIZ[5][2].endswith("Today the limit is 6.") and "(" not in QUIZ[5][2]
    assert not any(href.startswith("/learn/launch") for _, _, _, href, _ in QUIZ)
    assert "which ring is this?" not in WORKSHOP and "four rings" not in WORKSHOP
    assert "sorts Penny's parts by where they live" in WORKSHOP and "ask: where does this live?" in WORKSHOP


def test_each_answer_links_the_lesson_that_teaches_it():
    for q, _, _, href, go in QUIZ:
        unit, lesson = href.removeprefix("/learn/").split("#")
        n, name = re.fullmatch(r"Unit (\d+) · (.+)", go).groups()
        assert lesson in coach.lesson_ids(unit), (q, href)
        src = (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")
        assert re.search(rf'id: "{unit}", n: {n}, ', src), (q, "wrong unit number")
        assert re.search(rf'\{{ id: "{lesson}", short: "[^"]*?{re.escape(name)}"', src), (q, "wrong lesson name")
    assert '<a class="ag-learn" href="${href}">Learn it: ${esc(go)} <span aria-hidden="true">→</span></a>' in PAGE
    assert ".ag-quiz .ag-learn {" in CSS


def test_a_wrong_pick_marks_the_right_place():
    assert 'b.classList.toggle("right", !ok && b.dataset.answer === right)' in PAGE
    assert ".ag-quiz .ag-ring.right { border-color: var(--ok);" in CSS


def test_the_score_line():
    score = PAGE.split("function score()", 1)[1].split("\n  }\n", 1)[0]
    assert "That's Units 1 to 7 done: you know how an agent is built." in score and "all seven" not in score
    assert "starts the pilot before launch" not in score, "Where next says it"
    assert score.count("data-retry") == 2, "Try again after a pass as well as a fail"


def test_the_switches_come_before_the_final_check():
    assert 'document.getElementById("quiz").before(document.getElementById("switches"));' in PAGE
    assert 'window.dispatchEvent(new HashChangeEvent("hashchange"))' in PAGE, "a #sw- link still lands on its row"
    # The walk above it loads later and grows: the row stays in view while it does (UAT row 344 on a laptop).
    assert 'walk.observe(document.getElementById("walk"));' in PAGE and "setTimeout(() => walk.disconnect(), 2000);" in PAGE
    sw = PAGE.split('id="switches">', 1)[1].split("</p>", 1)[0]
    assert sw.startswith("<h3>Switches: take a part away</h3>")
    assert "<b>Try it:</b> switch Tools off, ask “Where's my kettle?” on the" in sw
    # One Prompt row holds both prompt switches (review round 2, 2026-12-08); the stack's part keeps "System prompt".
    assert 'instructions: ["Prompt", ' in SW and learn.SWITCH_LESSONS["prompt"][0] == "Prompt"


def test_a_pick_can_be_changed_and_the_score_keeps_the_first():
    click = PAGE.split("} else if (t.dataset.answer) {", 1)[1].split("score();", 1)[0]
    assert "b.disabled = true" not in click and "one try per question" not in click
    assert "answers[li.dataset.q] = t.dataset.answer;" in click and "firsts[li.dataset.q] ??= t.dataset.answer;" in click
    score = PAGE.split("function score()", 1)[1].split("\n  }\n", 1)[0]
    assert "Object.entries(firsts)" in score and "Object.entries(answers)" not in score, "the green ring can't turn a miss into a pass"
    assert score.count("right first time.") == 2
    assert '"Yes, fixed on the second go."' in click
