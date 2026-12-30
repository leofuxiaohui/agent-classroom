"""scripts/unit_text.py gives copy-lint a unit's prose (COURSE_SOP.md C5): the lesson strings, and no JS code."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from unit_text import unit_text  # noqa: E402


def test_unit_text_has_the_lesson_prose_and_no_code():
    text = unit_text("memory")
    assert "Memory isn't in the model: the code resends the chat, so each turn costs a bit more." in text
    assert "Always send the ones that matter, like a name or an order number" in text  # a Note bullet, tags stripped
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
    assert "The cap protects the bill, but the script used up the cap before your customers woke up, so the chat is off for them all day. Tick the rate limit too." in text.splitlines()
    assert "!rate" not in text and "!cap" not in text


def test_no_count_reads_as_a_unit_number():
    """COURSE_SOP C18: "this unit's 20" (its 20 test questions) read as Unit 20 to the owner."""
    import re
    for page in sorted((ROOT / "web" / "learn").glob("*.html")):
        if page.stem in {"index"}:
            continue
        hits = re.findall(r"\b(?:unit|lesson)'s \d", unit_text(page.stem), re.I)
        assert not hits, (page.name, hits)


def test_a_final_check_why_names_only_its_own_lesson():
    """COURSE_SOP A3: Unit 21's Final check 3 (from: "measure") said "In Rerank, then measure, keywords missed 5",
    but those 5 misses are Measure, then switch's table. A why that names a lesson of its unit names its from: lesson."""
    import re
    for page in sorted((ROOT / "web" / "learn").glob("*.html")):
        s = page.read_text(encoding="utf-8")
        titles = {m[0]: re.sub(r"^\W+\s*", "", m[1]).strip()
                  for m in re.findall(r'\{\s*id: "(\w+)",\s*short:[^\n]*?title: "([^"]+)"', s)}
        for part in s.split("{ q:")[1:]:
            src, why = re.search(r'from: "(\w+)"', part[:2000]), re.search(r'why: ["`]([^"`]*)["`]', part[:3000])
            if not src or not why:
                continue
            wrong = [t for lid, t in titles.items() if lid != src[1] and len(t) > 6 and t in why[1]]
            assert not wrong, (page.name, src[1], wrong)
