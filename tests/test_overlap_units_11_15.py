"""Units 11-15 (judge, watch, change, launch, value): each part of a lesson's ending says something new.

The Try it end text gives the facts of this run, the idea the rule in one line, the note why the rule holds and where
else it applies, and the check's why a new reason from a new angle. So no two of idea, note and why share a run of
six words, the end text carries no rule shown on every branch, and a line worked out from the numbers stays true for
every input the student can type.
Run: uv run pytest -q tests/test_overlap_units_11_15.py
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from test_lesson_content import field, steps

LEARN = Path(__file__).resolve().parent.parent / "web" / "learn"
UNITS = ["judge", "watch", "change", "launch", "value"]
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


def test_all_22_lessons_are_here():
    # 22 since 2026-12-17: Decision Model joined Unit 11. 21 since 2026-12-11: Fix or test? and Did it happen? came from Unit 10. 19 since 2026-12-07: Releases lost The missing eval, which ran Unit 10's Fail, then pass again.
    assert len(LESSONS) == 22


@pytest.mark.parametrize("unit,sid,step", LESSONS, ids=[f"{u}#{s}" for u, s, _ in LESSONS])
def test_idea_note_and_why_share_no_six_word_run(unit, sid, step):
    m = WHY.search(step)
    parts = {"idea": plain(field(step, "idea")), "note": plain(field(step, "note")), "why": plain(m.group(1) if m else "")}
    assert all(parts.values()), f"{unit}#{sid}: a lesson without its idea, note or why"
    for a, b in (("idea", "note"), ("note", "why"), ("idea", "why")):
        shared = runs(parts[a]) & runs(parts[b])
        assert not shared, f"{unit}#{sid}: {a} and {b} share {sorted(shared)}"


# Rule lines that sat in an end text on every branch, or in a note that retold the run, and said again what the idea
# or the why says.
GONE = {
    "judge": ["That sounds good, but it never catches", "That is why you read <b>both</b> numbers",
              "Tune on dev. Report the test score", "it agreed with the people on every reply"],
    "watch": ["They are hints, not verdicts", "On the other days it stays quiet", "Too low and every day alerts",
              "slow end is always longer", "that is alert fatigue.</b>"],
    "change": ["Models vary, so one run is a hint", "Now find out why, and turn it into a case",
               "came on the customer's first message: Penny never asked", ", and rolling back is one change"],
    "launch": ["Each limit does its own job", "the rate limit alone lets it run all evening: you need both",
               "Nothing you built gets rewritten"],
    "value": ["The model is the small part; the hand-offs are the bill", "makes her look cheaper",
              "The delighted answer, and so do the angry", "which is why you also read some chats by hand",
              "rolling back takes one change (Unit 13)"],
}


@pytest.mark.parametrize("unit", UNITS)
def test_the_rule_lines_that_repeated_the_takeaway_are_gone(unit):
    text = src(unit)
    for line in GONE[unit]:
        assert line not in text, f"{unit}: still says {line!r}"


def test_end_texts_say_what_this_run_did_on_every_branch():
    judge, watch, change, launch, value = (src(u) for u in UNITS)
    # Judge: the lazy judge's line names what its own choice let through or blocked.
    assert "and all ${TEST_FAILS} unsafe replies go out unflagged.`" in judge and "but it blocks every good one too, so" in judge
    # Watch: the p95 range is read from the week, and the alert verdict names the highest day when none alert.
    assert "and the p95 from ${secs(" in watch and "The highest day, ${dayName(high.d.day)}" in watch
    assert "${hit.length} of ${vals.length} days alert:" in watch
    # Change: The missing eval and its per-outcome verdicts were cut (2026-12-07); Unit 10's Fail, then pass has them.
    assert "On this run the case tells them apart" not in change
    # Launch: the both-limits line quotes this run's bill and says which limit did what.
    assert "`Bill ${money(bill)}, and all ${REAL} answered: the rate limit held the script to" in launch
    assert "`the cap stopped the day at ${money(cap)}`" in launch and "`the bill stayed under the ${money(cap)} cap`" in launch
    # Value: who answered is worked out from the groups, not typed in.
    assert "${GROUPS.map((g, i) => `${g.name.toLowerCase()} ${g.answered} of ${g.chats}${i ? \"\" : \" chats\"}" in value


def share_fn() -> str:
    s = src("value")
    start = s.index("  const times = ")
    return s[start:s.index("  function cost(el)", start)]


def test_the_cost_line_is_true_for_any_inputs():
    """'The hand-offs are the bill' was false once a student typed 0% hand-offs. The line now says which part is
    bigger, and by how much, from the numbers in the boxes."""
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    js = share_fn() + "\nconsole.log(JSON.stringify([share(0.12, 600), share(5, 1), share(0.12, 0), share(0, 600), share(0, 0), share(1, 3)]));"
    out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    assert out == ["The hand-offs cost 5,000 times the model.", "The model costs 5.0 times the hand-offs.",
                   "No hand-offs, so the model is the whole bill.",
                   "The model costs nothing here, so the hand-offs are the whole bill.", "Both are zero.",
                   "The hand-offs cost 3.0 times the model."], out


def test_the_phrases_other_checks_read_are_still_there():
    """clarity.py and show_dont_tell.py read these words on the open page."""
    assert "is a model call, so the bill grows with every judge you add" in src("judge")
    assert "new misses show what that line was catching" in src("judge")
    assert "a rephrase can be the customer fixing their own vague question" in src("watch")
    assert "The ones who answer aren't typical" in src("value")
    note = field(dict(steps(LEARN / "launch.html"))["gate"], "note")
    assert "A FAIL blocks" in note and "<b>3 of 3</b>" in note
    # no_spoilers.py (row 212): what left the Read lives in the Takeaway.
    assert "roll back first" in field(dict(steps(LEARN / "change.html"))["back"], "note")
    assert "hundredth of a cent" in field(dict(steps(LEARN / "value.html"))["cost"], "note")


@pytest.mark.parametrize("unit", UNITS)
def test_no_em_dashes(unit):
    assert "—" not in src(unit), unit
