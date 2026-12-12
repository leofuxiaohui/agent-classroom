"""A button that shows details hides them again (UAT row 383, COURSE_SOP D18): one fold in lesson.js, its label flipping
from "Show … ▾" to "Hide … ▴", with aria-expanded. A gate still opens only on the first click (that's what counts as
trying), and after that the student folds it as often as they like. A reload starts it shut."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEARN = ROOT / "web" / "learn"
LESSON = (LEARN / "lesson.js").read_text(encoding="utf-8")
ERR = (LEARN / "errors.html").read_text(encoding="utf-8")
VOICE = (LEARN / "voice.html").read_text(encoding="utf-8")


def test_one_fold_helper_flips_the_label_and_aria_expanded():
    assert "const foldBtn = (target, show, hide" in LESSON and "const foldText = (open, show, hide)" in LESSON
    assert 'aria-expanded="${open}"' in LESSON and '${open ? "▴" : "▾"}' in LESSON
    h = LESSON[LESSON.index('closest("[data-fold]")'):][:500]
    assert "p.hidden = !open" in h and 'setAttribute("aria-expanded", String(open))' in h
    assert "foldBtn, foldText" in LESSON[LESSON.index("window.Lesson = {"):]


def test_unit_9s_button_folds():  # Show our notes went with Group & count
    assert 'Lesson.foldBtn("#ea-wl .ea-v", "Read the three chats", "Hide what went wrong"' in ERR
    assert 'closest(".ls-row").hidden = true' not in ERR, "the button no longer goes away"


def test_voice_checks_fold_and_the_button_stays_on():
    assert "data-run ${ran ? \"disabled\"" not in VOICE
    assert 'Lesson.foldText(open, ran ? "Show the checks" : "Run the checks", "Hide the checks")' in VOICE
    assert "ran = true; open = !open;" in VOICE


def test_show_me_how_folds_after_the_first_look_and_still_counts_it():
    d = LESSON[LESSON.index("function drawTask("):LESSON.index("// ---- XP:")]
    assert 'foldBtn("#du-how", "Show me how", "Hide how"' in d and 'id="du-how"${open ? "" : " hidden"}' in d
    assert "state.shown = true;" in d and "drawTask(current.L, current.step, true);" in d


def test_no_page_has_a_reveal_button_that_goes_away():
    # The old one-way shapes: a button that hides its own row, or turns grey for good, after showing something.
    for f in sorted(LEARN.glob("*.html")):
        s = f.read_text(encoding="utf-8")
        assert not re.search(r'closest\(".ls-row"\)\.hidden = true', s), f.name
