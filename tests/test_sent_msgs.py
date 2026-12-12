"""Behind the scenes numbers the messages a Try it sent, so "the model got all 3 messages" can be counted.

UAT row 263 (scripts/uat/sent_msgs.py) checks it in the browser; this keeps the parts it rests on in place.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LESSON = (ROOT / "web/learn/lesson.js").read_text(encoding="utf-8")
CSS = (ROOT / "web/style.css").read_text(encoding="utf-8")
MEMORY = (ROOT / "web/learn/memory.html").read_text(encoding="utf-8")


def test_peek_draws_what_was_sent_with_numbered_messages():
    assert "function sent(q)" in LESSON
    assert "${sent(r.request)}" in LESSON and "${sent(ok[0].request)}" in LESSON
    # The system prompt is shown but not counted, so the numbers match "N messages" on the page
    assert "sent every turn, not counted" in LESSON
    assert 'class="ag-pre ls-req"' in LESSON
    # A request with no messages (a plain prompt) still shows as plain JSON
    assert "if (!Array.isArray(q?.messages) || !q.messages.length) return pre(q);" in LESSON


def test_each_role_has_its_chat_colour_and_labels_stack_on_a_phone():
    for role, bg in (("user", "#e0f2fe"), ("assistant", "#f3e8ff"), ("tool", "#ccfbf1"), ("system", "#f1f5f9")):
        assert f".rq-m.{role} {{" in CSS and bg in CSS, role
    assert ".rq-lb {" in CSS and "user-select: none" in CSS
    narrow = CSS[CSS.index("@media (max-width: 860px) { .rq-lb"):]
    assert "position: static" in narrow.split("}")[0] + "}"


def test_memory_try_it_numbers_the_chat_and_counts_right():
    assert "let marks = null;" in MEMORY
    assert "the reply to message" in MEMORY and "not sent this turn" in MEMORY
    assert "the model got your one message, <b>number 1</b> above" in MEMORY
    assert "numbered <b>1 to ${sent.length}</b> in the chat above" in MEMORY
    # The old line said "all 1 messages" on the first turn
    assert "the model got all <b>${sent.length} messages</b>" in MEMORY
    assert "sent.length === 1" in MEMORY
