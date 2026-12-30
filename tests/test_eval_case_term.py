"""One name for one idea (COURSE_SOP C1): the course calls a recorded chat plus its checks an "eval case", the name on
Review's "Turn into an eval case" button. Unit 10's labels said bare "case" ("Trace to case", "Your case", "A case is...")
while its lead said "eval case" and its title said "tests", so a student met three names for one thing. Titles, ideas, check questions and task labels say "eval case". A hard case is the name of the three launch-night eval
cases (C16), and Unit 17 says so where it names them."""
import re
from pathlib import Path

LEARN = Path(__file__).resolve().parents[1] / "web" / "learn"
EVAL_UNITS = ["tests", "change", "prove", "observe", "watch"]  # the units where "case" means an eval case
FIELDS = re.compile(r'\b(short|title|idea|q|label): ("[^"]*"|`[^`]*`)')
BARE = re.compile(r"(?<!eval )(?<![Hh]ard[ -])(?<!by )\b[Cc]ases?\b(?! by case)")  # a hard case is a kind of eval case (C16)


def text(unit):
    return (LEARN / f"{unit}.html").read_text(encoding="utf-8")


def test_titles_ideas_checks_and_labels_say_eval_case():
    bare = [f"{u}: {f} {s[:80]}" for u in EVAL_UNITS for f, s in FIELDS.findall(text(u)) if BARE.search(s)]
    assert not bare, "say “eval case”, not bare “case”, where the term stands alone:\n" + "\n".join(bare)


def test_unit_10_names_the_card_and_the_other_name_once():
    t = text("tests")
    assert '"📋 Anatomy of an eval"' in t and "Trace to case" not in t
    assert '<div class="ls-lab">Your eval case</div>' in t and 'idea: "An eval case is the customer' in t
    # Review of Units 0 to 15 (2026-12-07): the lead gave three names (eval case, test case, regression test). It
    # keeps one; the regression test is named in Trace to eval case's Note.
    assert "test case" not in t and "becomes a small <b>eval case</b>: a recorded conversation" in t
    assert "a <b>regression test</b>, which goes red if that bug ever comes back" in t and "regression test</b> for an agent" not in t


def test_fix_or_test_never_calls_an_eval_case_an_expectation():
    """Kinds of check called it "An expectation in an eval case", and its table row "Expectation": a third name for the
    thing the unit had just built (2026-12-04 review). Fix or test? (2026-12-10) keeps the one name: its third question
    says "write an eval", and the checks inside one are never an "expectation" kind."""
    t = text("judge")  # the lesson opens Unit 11 since 2026-12-11
    assert '["design", "Change the design"]' in t and "<b>Yes, sometimes: write an eval.</b>" in t
    assert not re.search(r"<b>Expectation</b>|An expectation in", t)


def test_unit_17_says_the_hard_cases_are_eval_cases():
    assert "The three <b>hard cases</b> from Unit 14 are eval cases kept back for launch:" in text("prove")
