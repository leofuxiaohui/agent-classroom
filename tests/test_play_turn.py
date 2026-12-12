"""Unit 2's Two calls, one turn plays the turn one step at a time (UAT row 264): the strip's cards are the steps, one
chat grows below, each call rings what it sends the model, and nothing animates with less motion. The player itself is
shared (Lesson.play in web/learn/lesson.js); Unit 2 gives it the four steps."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def tool_memory() -> str:
    html = (ROOT / "web" / "learn" / "loop.html").read_text(encoding="utf-8")  # Unit 5, lesson 2 since 2026-12-11
    return html[html.index("async function toolMemory(el)"):html.index("Lesson.start({")]


def player() -> str:
    js = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    return js[js.index("// ---- Play the turn"):js.index("// Play the turn for a live run")]


def css() -> str:
    return (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def test_two_calls_uses_the_shared_player_with_four_big_cards():
    js = tool_memory()
    assert 'Lesson.play({ strip: "flow"' in js
    for card in ("`${first} asks`", '"Call 1"', '"The code runs it"', '"Call 2"'):
        assert card in js, card
    assert "show(" not in js and "addEventListener" not in js, "the shared player handles the clicks"


def test_the_strip_cards_are_buttons_and_there_is_back_and_next():
    js = player()
    assert 'class="mt-go"' in js and 'type="button"' in js, "each card in the strip is a button you can click or press"
    assert "mt-back" in js and "mt-next" in js and "Next step →" in js and "Play again ↺" in js
    assert 'class="mt-cap" aria-live="polite"' in js, "the line saying what happens is read out when it changes"
    assert "aria-current" in js
    assert "${s + 1} of ${spec.steps.length} · " in js, "each line starts “2 of 4 · Call 1.”"


def test_each_step_says_what_the_call_sends():
    js = tool_memory()
    for line in ("Nothing has gone to the model yet", "No model in this step", "the model writes ${first}'s reply"):
        assert line in js, line
    # Call 1 rings the prompt and message 1; call 2 the prompt and every message so far; step 3 rings nothing.
    assert "const rings = [0, one.length, 0, calls.length]" in js
    for tag in ("sent with every call, not counted", "call 1's answer", "added by the code", "the reply to ${first}"):
        assert tag in js, tag
    assert "<b>1 of 4" not in js, "the player numbers the lines, not each lesson"


def test_no_her_or_his_for_the_customer():
    js = tool_memory()
    for word in (" her ", " his ", "Her ", "His "):
        assert word not in js, word


def test_the_rings_and_less_motion():
    c = css()
    assert ".mt-sent .ls-msg { outline: 2px dashed" in c
    assert "@keyframes mt-pop" in c
    i = c.index("@keyframes mt-pop")
    assert "prefers-reduced-motion: reduce) { .mt-pop .ls-msg { animation: none; }" in c[i:i + 400]


def test_back_and_next_sit_outside_ls_row():
    # Skins force every button in .ls-row to the main look, so Back would read as a second main button there.
    js = player()
    nav = js[js.index('<div class="mt-nav">'):]
    nav = nav[:nav.index("</div>")]
    assert "ls-row" not in nav and 'class="ls-btn mt-back"' in nav and 'class="ls-btn main mt-next"' in nav
