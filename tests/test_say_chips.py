"""The words a Try it asks you to type come ready to use (lesson.js SAY, UAT row 355): a chat message gets Open (a fresh
chat with it typed in) and Copy, a value for another page's form gets Copy, and a line for a box on the lesson gets
Add this line. Your own words (a review, a note, your name) stay yours to type."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"
JS = (LEARN / "lesson.js").read_text(encoding="utf-8")


def _lesson(unit: str, lesson_id: str) -> str:
    src = (LEARN / f"{unit}.html").read_text(encoding="utf-8")
    return src.split(f'{{ id: "{lesson_id}"', 1)[1].split("\n      { id: ", 1)[0]


# Every Try it that has you type something given: (unit, lesson, what the chip is for, words it must carry).
GIVEN = [
    ("guardrails", "trick", 'at: "/shop"', "CP-1001"),
    ("guardrails", "approve", 'at: "/shop"', "$40 off"),
    ("guardrails", "approve", 'at: "/shop"', "real person"),
    ("knowledge", "tool", 'at: "/shop"', "TOOL_QS[2][0]"),
    ("tools", "changes", 'at: "/shop"', "12 Gooseneck"),
    ("loop", "limit", 'at: "/agent#sw-max_steps"', "My kettle is blinking red. What do I do?"),
]
# fix#page has no chip since 2026-12-09: one press adds its section (test_course_walls.py, UAT row 545). prove#red has
# none since 2026-12-10: its Review link fills the case in (test_overlap_units_16_20.py, UAT row 569).


def test_every_given_message_has_a_chip():
    for unit, lesson, kind, words in GIVEN:
        body = _lesson(unit, lesson)
        say = body[body.index("say: {"):]
        say = say[:say.index("] }") + 3]
        assert kind in body and words in say, (unit, lesson, words)


def test_a_chat_chip_is_the_way_to_the_chat():
    """A Try it with a chat chip doesn't also link the store in its do line: the chip's Open is the one way in."""
    for unit, lesson, kind, _ in GIVEN:
        if kind.startswith("at:"):
            do = re.search(r'do: `(.*?)`', _lesson(unit, lesson).split(kind)[0].rsplit("{ kind:", 1)[-1], re.S).group(1)
            assert 'href="/shop"' not in do, (unit, lesson)


def test_the_chips_open_a_page_that_reads_the_message():
    # Open goes to /shop or /agent with ?chat=, before any #hash, and web/widget.js (on both pages) fills it in, unsent.
    assert '"/shop": "Open in the store", "/agent": "Open on the Agent page"' in JS
    assert "?chat=${encodeURIComponent(text)}${hash ? `#${hash}` : \"\"}" in JS
    widget = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    assert 'link.get("chat")' in widget and "input.value = linked.chat" in widget and "location.hash" in widget
    assert "widget.js" in (ROOT / "web" / "agent.html").read_text(encoding="utf-8")


def test_add_this_line_finds_its_box():
    assert 'id="nw-sys"' in (LEARN / "prompt.html").read_text(encoding="utf-8")


def test_the_chip_sits_under_the_do_line_and_copies_with_a_fallback():
    # a Try it's numbered steps (lb.steps, Unit 17's From chat to test) sit between the do line and the chips
    assert '${lb.do ? `<p class="du-do">${linked(lb.do, L.n)}</p>` : ""}${lb.steps ? `<ol class="du-do-steps">' in JS
    assert '</ol>` : ""}${lb.say ? sayHtml(lb.say, L.n) : ""}' in JS
    assert "navigator.clipboard.writeText(text)" in JS and 'flash(b, "Selected: copy it")' in JS
