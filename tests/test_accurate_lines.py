"""COURSE_SOP A6: a rule of thumb isn't said as a law, and what holds for Penny is said as Penny's.
An outside review (2026-12-10) caught these lines; each test keeps one from coming back."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def test_a_test_never_seen_fail_proves_little_not_nothing():
    for path in ("web/learn/tests.html", "web/learn/prove.html", "workshop/story.py", "GLOSSARY.md"):
        text = read(path)
        assert "never seen fail proves nothing" not in text and "seen fail proves nothing" not in text, path
    assert "proves little" in read("web/learn/tests.html") + read("web/learn/prove.html")


def test_time_in_model_calls_is_said_as_pennys():
    trace = read("web/learn/trace.html")
    assert "In Penny's traces model calls take nearly all the time" in trace


def test_an_agent_picks_its_next_step():
    assert "An agent picks a step, looks at the result, then picks the next one, until the job is done." in read("web/learn/plan.html")


def test_fine_tuning_is_not_said_to_teach_only_tone():
    vectors = read("web/learn/vectors.html")
    assert "Fine-tuning teaches tone" not in vectors and "Fine-tuning shapes how she answers" in vectors
