"""The Your work box (2026-12-08, UAT.md row 513): the cold read of Unit 9's Do it for real stopped on two words in it.

Its link read as a raw /review?set=first_week, and its button said Check again before the student had checked a thing.
workshop/progress.py writes plain text with localhost links (scripts/check.py prints it in the terminal too), so the
page names each link by its page. The page checks your work when it opens, so its button says Check my work until
it's pressed, then Check again."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LESSON = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
PROGRESS = (ROOT / "workshop" / "progress.py").read_text(encoding="utf-8")


def pages(src):
    m = re.search(r"const WORK_PAGE = (\{[^}]*\});", src)
    assert m, "no WORK_PAGE map"
    return dict(re.findall(r'"(/[a-z]+)": "([^"]+)"', m.group(1)))


def test_every_link_a_check_gives_has_a_page_name():
    sent = set(re.findall(r"http://localhost:8800(/[a-z]+)", PROGRESS))
    assert sent, "progress.py sends no links: the test reads the wrong file"
    missing = sent - pages(LESSON).keys()
    assert not missing, f"lesson.js shows these as raw paths: {sorted(missing)}"
    assert pages(LESSON)["/review"] == "Review" and pages(LESSON)["/desk"] == "the Help desk"


def test_the_link_shows_the_name_not_the_path():
    # A #part goes too: /agent#sw-prompt showed as a raw path (Prompt tuner, UAT row 616)
    assert '<a href="${path}">${WORK_PAGE[path.split(/[?#]/)[0]] || shown}</a>' in LESSON
    assert '<a href="${path}">${shown}</a>' not in LESSON


def test_a_line_never_names_a_page_then_links_it_in_brackets():
    """The link is shown as the page's name, so "Ask Penny in the store (http://localhost:8800/shop)" read "in the store
    (the store)" (UAT row 616). Write "Open http://localhost:8800/shop and ...": it reads "Open the store and ..."."""
    twice = [m.group(0) for path, name in pages(LESSON).items()
             for m in re.finditer(rf"{re.escape(name)} \(http://localhost:8800{path}[^)]*\)", PROGRESS, re.I)]
    assert not twice, twice


def test_the_button_says_check_my_work_until_pressed():
    work = LESSON[LESSON.index("const workHtml = (w) =>"):LESSON.index("// A Try it that calls the model says so")]
    assert "data-recheck>Check my work</button>" in work and "Check again" not in work
    check = LESSON[LESSON.index("function checkWork(b)"):LESSON.index("// Share a finished unit")]
    assert 'if (b) b.textContent = "Check again";' in check
