"""Units 5-10 (loop, guardrails, trace, errors, tests): each part of a lesson's ending says something new.

The Try it end text gives the facts of this run, the idea the rule in one line, the note why the rule holds and where
else it applies, and the check's why a new reason from a new angle. So no two of idea, note and why share a run of
six words, the end text carries no rule, and a wrong pick never shows the answer.
Run: uv run pytest -q tests/test_overlap_units_5_10.py
"""
import re
from pathlib import Path

import pytest

from test_lesson_content import field, steps

LEARN = Path(__file__).resolve().parent.parent / "web" / "learn"
UNITS = ["loop", "guardrails", "trace", "errors", "tests"]
WHY = re.compile(r'why:\s*("(?:[^"\\]|\\.)*"|`[^`]*`)', re.S)


def src(unit: str) -> str:
    return (LEARN / f"{unit}.html").read_text(encoding="utf-8")


def plain(s: str | None) -> str:
    s = (s or "").strip().rstrip(",").strip()
    return re.sub(r"\$\{[^}]*\}", " ", re.sub(r"<[^>]+>", " ", s))


def runs(s: str, n: int = 6) -> set[str]:
    w = re.findall(r"[a-z0-9']+", s.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


LESSONS = [(u, sid, st) for u in UNITS for sid, st in steps(LEARN / f"{u}.html")]


def test_all_29_lessons_are_here():
    assert len(LESSONS) == 29  # Tracing has 5 (What is a trace?, 2026-12-22); Evals has 6 (What is an eval?, 2026-12-22; Multi-turn evals, 2026-12-14); Evals had 4 (How sure is 3 of 3? is part of Run it again; Fix or test? and Did it happen? went to Unit 11, 2026-12-11); Loop has 6 (Two calls, one turn came from Unit 2, 2026-12-11); Evals has 7 (Did it happen?, 2026-12-11); Evals had 6 (30 of 30, 2026-12-10); Error analysis 6 (write notes, name the groups, 2026-12-10); Evals has 5 now (Golden dataset); Guardrails has 6 lessons now (Return rules is part of Ask vs. enforce): trick + hidden, approve + handoff, missing + tests; Error analysis 5 (read + group, checks cut: Pick a sample teaches it); Tracing 4 (secrets went to Unit 6)


@pytest.mark.parametrize("unit,sid,step", LESSONS, ids=[f"{u}#{s}" for u, s, _ in LESSONS])
def test_idea_note_and_why_share_no_six_word_run(unit, sid, step):
    m = WHY.search(step)
    parts = {"idea": plain(field(step, "idea")), "note": plain(field(step, "note")), "why": plain(m.group(1) if m else "")}
    # A lesson may have no Quick check (Unit 9's Do it for real, 2026-12-08: its question is the Final check's), so no why.
    need = ("idea", "note") + (("why",) if "check: {" in step else ())
    assert all(parts[k] for k in need), f"{unit}#{sid}: a lesson without its {' or '.join(need)}"
    for a, b in (("idea", "note"), ("note", "why"), ("idea", "why")):
        if not (parts[a] and parts[b]):
            continue
        shared = runs(parts[a]) & runs(parts[b])
        assert not shared, f"{unit}#{sid}: {a} and {b} share {sorted(shared)}"


# Rule lines that used to sit in an end text, a note or a wrong pick, and said again what the idea or why says.
GONE = {
    "loop": ["because each call re-sends"],
    "guardrails": ["no prompt half"],
    "trace": ["Nothing in the code is broken"],
    "errors": ["You only find them by reading", "Random</b> picks find", "moves up the list", "Look for the <b>first</b>",
               "Think again. ${why}"],
    "tests": ["One run proves little: run it again", "if it ever comes back", "Use it only for what code can't read",
              "Steady so far", "It fails every time", "this is a flaky case", "Think again. ${why}"],
}


@pytest.mark.parametrize("unit", UNITS)
def test_the_rule_lines_that_repeated_the_takeaway_are_gone(unit):
    text = src(unit)
    for line in GONE.get(unit, []):
        assert line not in text, f"{unit}: still says {line!r}"


def test_the_approve_note_names_the_term_and_drops_the_band():
    note = field(dict(steps(LEARN / "guardrails.html"))["approve"], "note")
    assert "human in the loop" in note and "ls-band" not in note and "business.yaml" in note


def test_the_loop_limit_note_still_names_max_steps_for_kai():
    assert "<code>max_steps</code>" in field(dict(steps(LEARN / "loop.html"))["limit"], "note")


def test_end_texts_give_counts_on_every_branch():
    tests, guard, errors = src("tests"), src("guardrails"), src("errors")
    # The eval verdict: one line per branch, each a count and nothing more.
    for v in ['"One run so far."', '"Every run passed."', '"Every run failed."', '"Mixed results on the same case and prompt."']:
        assert v in tests, v
    # Running the rule test 3 times says whether the answers matched, on both branches.
    assert '"3 of 3 passed, the same answer every time"' in guard and '"Not the same every time"' in guard
    assert "with no model and no cost.</p>" in guard
    # Reading Maya's chat and drawing the sample both end in what this run counted.
    assert "messages in these three chats ended <code>answered</code> too." in errors and "of the ${o.length} messages in these three chats ended" in errors
    assert "chats picked at random ${none === 1 ? \"carries\" : \"carry\"} no mark, so the flags alone would never show you" in errors


def test_wrong_picks_ask_again_without_the_answer():
    assert '"Think again: where is the problem in this one?"' in src("errors")
    # 2026-12-10: Kinds of check became Fix or test?, where a wrong pick gets its own hint ("✗ Not quite." and a question
    # back), never the answer, in place of one "Think again" line pointing at the Good for column.
    assert '<b class="no">✗ Not quite.</b>' in src("tests")
