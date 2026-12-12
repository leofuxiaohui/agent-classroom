"""A merged or cut lesson leaves its old id in the unit's `moved`, so an old link opens the lesson it became
(COURSE_SOP B7). Every redirect must land on a lesson that exists, and its old id must be gone."""
import pathlib
import re

LEARN = pathlib.Path(__file__).resolve().parent.parent / "web" / "learn"


def units():
    for p in sorted(LEARN.glob("*.html")):
        t = p.read_text(encoding="utf-8")
        m = re.search(r"moved:\s*\{([^}]*)\}", t)
        if m:
            ids = set(re.findall(r'\{\s*id:\s*"([\w-]+)",\s*short:', t))
            yield p.stem, dict(re.findall(r'(\w+):\s*"([\w-]+)"', m.group(1))), ids


def test_some_units_redirect():
    names = {u for u, _, _ in units()}
    assert {"tools", "guardrails"} <= names, names


def test_each_redirect_lands_on_a_lesson():
    for unit, moved, ids in units():
        assert ids, f"{unit}: no lessons found"
        for old, new in moved.items():
            assert new in ids, f"{unit}: #{old} redirects to #{new}, which isn't a lesson"
            assert old not in ids, f"{unit}: #{old} is still a lesson, so the redirect hides it"
