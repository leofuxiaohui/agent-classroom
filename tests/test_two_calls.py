"""Unit 2's Two calls, one turn (UAT row 290): the Try it reads as one turn's steps, not an A/B test, and the lesson
openings that recap an earlier lesson say enough for someone who didn't just see it."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"


def read(name: str) -> str:
    return (LEARN / name).read_text(encoding="utf-8")


def tool_memory() -> str:
    html = read("loop.html")  # Two calls, one turn is Unit 5, lesson 2 since 2026-12-11
    return html[html.index("async function toolMemory(el)"):html.index("Lesson.start({")]


def test_the_two_calls_are_steps_of_one_turn_not_a_and_b():
    js = tool_memory()
    assert 'class="ab' not in js, "A and B badges read as an A/B test: the two calls happen one after the other"
    # A strip of the turn's four steps: the customer asks, call 1 asks for the tool, the code runs it, call 2 replies.
    # The shared player (Lesson.play) numbers the cards “1 · …” and draws them as an ls-flow strip.
    assert 'Lesson.play({ strip: "flow"' in js
    for step in ("`${first} asks`", '"Call 1"', '"The code runs it"', '"Call 2"'):
        assert step in js, step
    assert "called the model twice, one after the other" in js
    # The strip's cards are the steps of a player (row 264): one chat grows below, not two lists side by side.
    lesson = read("lesson.js")
    assert '"ls-flow" : "mt-strip"} mem-turn' in lesson and 'class="mt-go"' in lesson and 'class="ls-two"' not in js


def test_the_difference_line_says_call_1_and_call_2():
    html = read("loop.html")
    diff = html[html.index("const diff = (one, two)"):html.index("async function toolMemory(el)")]
    assert "<b>A</b>" not in diff and "<b>B</b>" not in diff
    assert "Call 2 starts with" in diff and "as call 1" in diff and "prompt and " in diff


def test_a_wrapped_bubble_keeps_its_side():
    # The two calls' chat and the trim slider wrap each bubble in a div (a highlight, a strike-out); the user's stays on the right.
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".ls-msgs > div:not(.ls-msg) { display: flex; flex-direction: column; }" in css
    assert re.search(r"\.ls-msg\.user \{[^}]*align-self: flex-end", css)


def test_a_message_starts_a_call():
    # A message can start more than one call (Unit 5's Two calls, one turn shows two), so it isn't "one call".
    html = read("memory.html")
    assert "Each message you send starts a <b>call</b>" in html and "is one <b>call</b>" not in html


def test_lesson_openings_dont_lean_on_what_only_the_last_lesson_showed():
    # Each of these named something from the lesson before without saying what it was.
    gone = {
        "memory.html": ["the bars grew", "<span class=\"ls-from\">Call 2 got"],
        "change.html": ["Run before Friday, the return case", "The stop rule is written"],
        "connect.html": ["in your names.</span>", "one needed an agent of its own"],
        "errors.html": ["Each of the three failure types"],
        "fix.html": ["Your new section is the top result"],
        "guardrails.html": ["Sam's pushing still got a no", "kept the FREE50 review"],
        "judge.html": ["The judge that always says PASS caught"],
        "loop.html": ["With max_steps at 1"],
        "plan.html": ["three jobs and three nevers"],
        "tests.html": ["<span class=\"ls-from\">Your case from w034"],
        "tools.html": ["Signed in as you, CP-1001"],
        "value.html": ["<span class=\"ls-from\">A chat back about"],
        "voice.html": ["With the note, a listener"],
    }
    for name, old in gone.items():
        html = read(name)
        for s in old:
            assert s not in html, (name, s)
    assert "A <b>turn</b> is one customer message and the reply." in read("loop.html")
