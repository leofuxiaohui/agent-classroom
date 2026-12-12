"""Unit 5's "What she reads" Try it goes one piece at a time: you look inside each piece Penny sends again, then pick
what she still needs from it.

It was six boxes of the same weight under a bar of bare numbers, and it never said why call 3 still held old search
results, so a learner couldn't follow it. Now the Read says every tool result goes along again; three numbers put her
9-token message next to the 3,599-token call and the goal; the bar names its pieces, with the three you can't cut as
one gray "Always sent" block; and one card at a time shows what's in a piece, struck through where your pick cuts it
(red where it cuts something she needs). The goal and the status phrases stay from the last fix.
UAT rows 346 (scripts/uat/context_trim.py) and 347 (scripts/uat/context_steps.py) check it in a browser.
Run: uv run pytest -q tests/test_context_trim.py
"""
from pathlib import Path

LOOP = (Path(__file__).resolve().parent.parent / "web" / "learn" / "loop.html").read_text(encoding="utf-8")
PACKER = LOOP[LOOP.index("  function packer(el) {"):LOOP.index("    draw();\n  }", LOOP.index("  function packer(el) {"))]
LESSON = LOOP[LOOP.index('{ id: "context"'):LOOP.index("idea:", LOOP.index('{ id: "context"'))]


def test_the_read_says_every_tool_result_goes_along_again():
    # Since 2026-12-07 (row 449) the Read names the tool results, the bulk, not the whole list of what goes again.
    # Since 2026-12-08 (review round 2) the Read opens on the tool results and asks what to cut.
    assert "Every tool result goes back to the model on each call, the long ones too." in LESSON
    assert LESSON.index("Every tool result goes back") < LESSON.index("What can you cut") < LESSON.index("still leave her what she needs?")


def test_the_try_it_line_names_the_goal():
    assert "Go through the three pieces ${esc(bot)} sends again" in LESSON
    assert "Get call ${C.call} under the dashed line, ${n(goal)} tokens or fewer" in LESSON
    assert "goal = Math.floor(C.input_tokens * 2 / 3)" in LOOP, "the same number the task checks"


def test_three_numbers_put_her_message_next_to_the_call():
    assert "'s new message<b>${n(msg.tokens)} tokens</b>" in PACKER
    assert 'Call ${C.call} sends<b><span id="cx-n"></span> tokens</b>' in PACKER and "Your goal<b>${n(goal)} or fewer</b>" in PACKER


def test_the_bar_names_its_pieces_and_marks_the_goal():
    assert '<span class="cx-goal" style="left:${100 * goal / C.input_tokens}%" aria-hidden="true"><span>goal ${n(goal)}</span></span>' in PACKER
    assert '`${seg[p.id]}<small>${n(tok(p))}</small>`' in PACKER, "a trimmable piece's segment says what it is"
    assert 'class="cx-seg fixed"' in PACKER and ">Always sent<small>${n(fixedTok)}</small>" in PACKER, "the three fixed pieces are one block"
    assert "more to cut" in PACKER and "she's lost something she needs" in PACKER and "and she has what she needs" in PACKER


def test_one_piece_at_a_time():
    assert 'aria-label="Pieces you can trim"' in PACKER, "a step for each piece"
    assert "row.hidden = i !== at;" in PACKER, "only the current piece shows"
    assert 'class="cx-next" data-s="${i + 1}">Next: ${short[cuts[i + 1].id]} →</button>' in PACKER
    assert 'chip.setAttribute("aria-current", "step")' in PACKER


def test_each_piece_shows_whats_in_it_and_what_the_pick_cuts():
    assert '<ul class="cx-peek" aria-label="What\'s in it"></ul>' in PACKER
    assert '`cut${x.need && gone ? " lost" : ""}`' in PACKER, "struck through where cut, red where she needed it"
    assert "<small class=\"cx-o-t\">${n(o.tokens)}</small></button>" in PACKER, "each pick shows its cost"
    for piece in ("earlier:", "orders:", "help:"):
        assert piece in LOOP[LOOP.index("const INSIDE = {"):LOOP.index("  function packer(el) {")]


def test_what_cant_be_cut_is_one_line_that_says_why():
    assert '<div class="cx-fixed"><b>Always sent, ${n(fixedTok)} tokens:</b>' in PACKER
    assert "<summary>Why not cut these here?</summary>" in PACKER and "${FIXED[p.id]}" in PACKER


def test_a_pick_that_loses_something_is_red_not_green():
    assert '.cx-row.is-no .ls-pick button[aria-pressed="true"] { background: #fff; color: var(--bad);' in LOOP
