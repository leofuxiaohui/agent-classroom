"""A link from one unit to a lesson in another (/learn/vectors#search) opens that lesson, so it must name one that exists.

The "How it works (for builders)" folds send students who want more to the optional lesson that goes deeper, as
"Unit 21, lesson 1: How word search ranks": the unit's number, the lesson's place and its title must all be right.
Run: uv run pytest -q tests/test_lesson_deep_links.py
"""
import re
from pathlib import Path

LEARN = Path(__file__).resolve().parent.parent / "web" / "learn"
LINK = re.compile(r'<a href="/learn/([a-z]+)#([a-z0-9]+)">Unit (\d+), lesson (\d+): ([^<]+)</a>')


def text(unit):
    return (LEARN / f"{unit}.html").read_text(encoding="utf-8")


def lessons(unit):
    """[(id, title without its emoji)] in order."""
    steps = text(unit)[text(unit).index("steps: ["):]
    return [(i, s.split(" ", 1)[1]) for i, s in re.findall(r'^      \{ id: "([a-z0-9]+)", short: "([^"]+)"', steps, re.M)]


def heading(unit, lid):
    """The title a lesson opens under, without its emoji (its short name when it has no title of its own)."""
    m = re.search(rf'^      \{{ id: "{lid}", short: "([^"]+)"(?:, title: "([^"]+)")?', text(unit), re.M)
    return (m.group(2) or m.group(1)).split(" ", 1)[1]


def test_every_link_to_a_lesson_names_one_that_exists():
    links = [(f.name, u, i) for f in sorted(LEARN.glob("*.html"))
             for u, i in re.findall(r'href="/learn/([a-z]+)#([a-z0-9]+)"', f.read_text(encoding="utf-8"))]
    assert len(links) >= 8
    for page, unit, lesson in links:
        assert lesson in [i for i, _ in lessons(unit)], f"{page} links to /learn/{unit}#{lesson}, which is no lesson"


def test_each_named_lesson_link_has_the_right_unit_place_and_title():
    found = [(f.name, *m) for f in sorted(LEARN.glob("*.html")) for m in LINK.findall(f.read_text(encoding="utf-8"))]
    assert len(found) >= 7
    for page, unit, lid, n, k, title in found:
        assert f'id: "{unit}", n: {n},' in text(unit), f"{page}: {unit} isn't Unit {n}"
        ls = lessons(unit)
        place = [i for i, _ in ls].index(lid) + 1
        assert place == int(k), f"{page}: {unit}#{lid} is lesson {place}, not {k}"
        # the link says what the lesson is headed when it opens: its title (Framework names is headed What frameworks call it)
        head = heading(unit, lid)
        assert head == title, f"{page}: {unit}#{lid} is headed “{head}”, not “{title}”"


# Each fold whose topic an optional lesson goes deeper on points to it (the folds with no such lesson don't).
FOLDS = {"knowledge": ["vectors#search", "vectors#search"], "loop": ["fix#loop", "beyond#names"],
         "guardrails": ["fix#rules"], "tests": ["prove#red"], "tools": ["connect#inputs"]}


def test_the_builders_folds_point_to_the_optional_lesson_that_goes_deeper():
    for unit, want in FOLDS.items():
        got = [f"{u}#{i}" for u, i, *_ in LINK.findall(text(unit))]
        assert sorted(got) == sorted(want), (unit, got)
    vectors = text("vectors")  # word search (BM25) opens Unit 21, before search by meaning
    assert "BM25" in vectors[vectors.index('{ id: "search"'):vectors.index('{ id: "numbers"')]
    assert "Vector search" in vectors[vectors.index('{ id: "search"'):vectors.index('{ id: "numbers"')]


# "(Unit 6, lesson 7)" and "(lesson 3)" in a unit's words are ${link(6, "Unit 6, lesson 7", "approve")}: they open the very
# lesson meant, and say which one, so a student can go straight to it. A plain "Unit 6" (auto-linked to the unit) is for
# the unit as a whole: "the Pilot units, starting with Unit 8".
UNITS = {int(k): f for k, f in re.findall(r'(\d+): \["([a-z]+)"', (LEARN / "lesson.js").read_text(encoding="utf-8").split("const LESSONS = ", 1)[1].split(";", 1)[0])}
REF = re.compile(r"\$\{link\((\d+), \"([^\"]+)\", \"([a-z0-9]+)\"\)\}")


def test_every_unit_or_lesson_in_brackets_is_a_link_to_its_lesson():
    bare = [(f.name, n, m.group(0)) for f in sorted(LEARN.glob("*.html"))
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1) if not line.strip().startswith("//")
            for m in re.finditer(r"\((?:<a\b[^>]*>)?(?:Unit|lesson) \d+(?:</a>)?\)", line)]
    assert not bare, f"link these to their lesson with ${{link(N, \"Unit N, lesson M\", \"id\")}}: {bare}"


def test_each_lesson_link_names_a_lesson_that_exists_in_the_right_place():
    found = [(f.stem, *m) for f in sorted(LEARN.glob("*.html")) for m in REF.findall(f.read_text(encoding="utf-8"))]
    assert len(found) >= 55
    for page, k, word, lid in found:
        unit = UNITS[int(k)]
        ids = [i for i, _ in lessons(unit)]
        assert lid in ids, f"{page}: {word} links to {unit}#{lid}, which is no lesson"
        if word.startswith("lesson "):
            assert unit == page, f"{page}: “{word}” is a lesson of this unit, so it links here, not to {unit}"
            assert ids.index(lid) + 1 == int(word.split()[1]), f"{page}: {unit}#{lid} is lesson {ids.index(lid) + 1}, not {word}"
        else:
            assert word == f"Unit {k}, lesson {ids.index(lid) + 1}", f"{page}: link({k}, …, \"{lid}\") reads “{word}”, not Unit {k}, lesson {ids.index(lid) + 1}"


def words(f):
    """A page without its CSS and JS comments: those name lessons for the next builder, not the student."""
    s = re.sub(r"/\*[\s\S]*?\*/", "", f.read_text(encoding="utf-8"))
    return "\n".join(line for line in s.splitlines() if not line.strip().startswith("//"))


def test_a_unit_named_with_one_of_its_lessons_links_that_lesson():
    """“Unit 16, Rules in code” or “Unit 10's “Fail, then pass” lesson” means one lesson: link it, don't send the student to the unit."""
    names = {k: [n for _, n in lessons(u)] for k, u in UNITS.items() if (LEARN / f"{u}.html").exists()}
    plain = [(f.name, m.group(0)) for f in sorted(LEARN.glob("*.html")) for k, ns in names.items() for n in ns
             for m in re.finditer(rf"(?<![\w\"])Unit {k}(?:'s)?,? (?:in )?[“\"]?{re.escape(n)}", words(f))]
    assert not plain, f"link these to the lesson: {plain}"
    for page, said in (("loop", ("in Unit 6,", "in Unit 8.", "from Unit 2,")), ("change", ("Unit 10's",)), ("launch", ("lessons 1 and 3",))):
        assert not [w for w in said if w in text(page)], f"{page} still names a lesson by its unit: {said}"


def test_a_link_to_another_lesson_of_this_unit_turns_the_lesson_in_place():
    js = (LEARN / "lesson.js").read_text(encoding="utf-8")
    assert 'const link = (k, text = `Unit ${k}`, lesson = "")' in js and '${lesson ? `#${lesson}` : ""}' in js
    turn = js[js.index('addEventListener("hashchange"'):][:420]
    assert "st.id === h)" in turn and "if ((j >= 0 || intro) && j !== at) go(j);" in turn
