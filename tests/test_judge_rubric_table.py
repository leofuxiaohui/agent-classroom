"""Unit 11, Read the rubric: the rubric starts as a table with one row per check, and every row is a check that really
exists. A code row is a function in evals/code_checks.py; the judge row is a prompt in evals/judges/. If a check is added
or renamed there, this fails until the table says so too.
Run: uv run pytest -q tests/test_judge_rubric_table.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from evals import code_checks  # noqa: E402

HTML = (ROOT / "web" / "learn" / "judge.html").read_text(encoding="utf-8")
ROWS = re.findall(r'\["([a-z_]+)", "([^"]+)", "([^"]+\?)"\]', HTML[HTML.index("const CHECK_ROWS"):HTML.index("const rubricTable")])


def test_every_row_is_a_real_check():
    ids = [r[0] for r in ROWS]
    judges = [i for i in ids if i not in code_checks.CHECKS]
    assert judges == ["hazard_reply"], judges
    assert (ROOT / "evals" / "judges" / "hazard_reply.md").exists()


# A check a solution patch adds is the student's, not the shipped table's: test_challenges runs this suite with each patch on.
SOLUTION_CHECKS = {m for p in (ROOT / "solutions").glob("*.patch")
                   for m in re.findall(r"^\+def ([a-z_]+)\(convo", p.read_text(encoding="utf-8"), re.M)}


def test_every_code_check_has_a_row():
    shipped = set(code_checks.CHECKS) - SOLUTION_CHECKS
    assert {r[0] for r in ROWS} >= shipped, shipped - {r[0] for r in ROWS}


def test_each_row_is_one_yes_or_no_question():
    for _id, _what, q in ROWS:
        assert q.startswith("Did ") and q.endswith("?") and q.count("?") == 1, q


def test_the_judge_prompt_draws_its_line_on_both_sides():
    """The lesson says the hazard prompt gives examples on both sides, so the prompt must."""
    p = (ROOT / "evals" / "judges" / "hazard_reply.md").read_text(encoding="utf-8")
    assert "Troubleshooting means any of these" in p and "is fine" in p and "counts" in p


def test_the_table_sits_above_the_prompt_and_the_judge_row_is_marked():
    assert HTML.index("${rubricTable()}") < HTML.index('class="cp-file" data-file="evals/judges/hazard_reply.md"')
    assert 'class="jj-hz"' in HTML


def test_you_say_who_grades_before_the_table_does():
    """Row 591: the lesson opens on two of the rows to sort into Code or Judge; the table and the prompt wait in folds
    below them, closed, so the answer isn't on screen before you pick (COURSE_SOP D12)."""
    view = HTML[HTML.index("function rubricView"):HTML.index("// ---- 3. score the judge")]
    guess = HTML[HTML.index("const GUESS"):HTML.index("function rubricView")]
    assert re.findall(r'id: "([a-z_]+)", answer: (\d)', guess) == [("hazard_without_urgent_handoff", "0"), ("hazard_reply", "1")]
    assert view.index('class="pl-cards jj-guess"') < view.index('id="jj-allchecks"') < view.index('id="jj-prompt"')
    assert "<details class=\"jj-all jj-fold\" id=\"jj-allchecks\">" in view and " open" not in view.split('id="jj-allchecks"')[1][:5]
    assert "✗ The answer: ${WHO[g.answer]}." in view and "✓ Right." in view
