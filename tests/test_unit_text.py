"""scripts/unit_text.py gives copy-lint a unit's prose (COURSE_SOP.md C5): the lesson strings, and no JS code."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from unit_text import unit_text  # noqa: E402


def test_unit_text_has_the_lesson_prose_and_no_code():
    text = unit_text("memory")
    assert "Memory isn't in the model: the code resends the chat, so each turn costs a bit more." in text
    assert "Pin the ones that matter, like a name or an order number" in text  # a Note bullet, tags stripped
    assert len(text.split()) > 1000
    for code in ("=>", "const ", "function", "{", "};", "<li>", "</"):
        assert code not in text, code


def test_every_unit_gives_prose():
    for page in sorted((ROOT / "web" / "learn").glob("*.html")):
        if page.stem in {"index"}:
            continue
        assert len(unit_text(page.stem).split()) > 50, page.name


def test_nested_template_strings_keep_their_code_out():
    """launch.html picks its Note with a ternary inside a template literal; each line comes out alone."""
    text = unit_text("launch")
    assert "The cap saves the bill, but the script spent it before your customers woke up, so the chat is off for them all day. Tick the rate limit too." in text.splitlines()
    assert "!rate" not in text and "!cap" not in text


def test_no_count_reads_as_a_unit_number():
    """COURSE_SOP C18: "this unit's 20" (its 20 test questions) read as Unit 20 to the owner."""
    import re
    for page in sorted((ROOT / "web" / "learn").glob("*.html")):
        if page.stem in {"index"}:
            continue
        hits = re.findall(r"\b(?:unit|lesson)'s \d", unit_text(page.stem), re.I)
        assert not hits, (page.name, hits)
