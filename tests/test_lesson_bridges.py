"""A lesson that builds straight on the one before can open on what that lesson gave you: a bridge.

Most Reads don't need one: a recap that only repeats the lesson before makes the Read longer and the question later,
so the bridge is there only when this lesson's scene picks up from it (2026-12-01: Reads keep to four lines). When it
is, it's the first sentence of the Read, in <span class="ls-from">: it names what you just made, saw or found, in
that lesson's own words, and then the Read goes on to what this lesson adds. It looks like the rest of the Read (the
class has no style); the span is there so this test can find it. It names no lesson by number, because lessons move
(Unit 0's did), and it gives away nothing this lesson's Try it or check asks.
Run: uv run pytest -q tests/test_lesson_bridges.py
"""
import re
from pathlib import Path

import pytest

LEARN = Path(__file__).resolve().parent.parent / "web" / "learn"
FILES = sorted(LEARN.glob("*.html"))
NEXT_KEY = r"(?=\n {8}(?:(?:body|lab|note|mount|idea|play|check|task|mins|builders):|//)|\Z)"  # a key, or a comment before one
BRIDGE = re.compile(r'^\s*\(\)\s*=>\s*`<p><span class="ls-from">(.*?)</span>', re.S)  # a plain Read: no POV box


def steps(path: Path) -> list[tuple[str, str]]:
    text = path.read_text(encoding="utf-8")
    block = text[text.index("\n    steps: ["):text.index("\n    quiz: [")]
    out = []
    for s in re.split(r'\n {6}\{ id: "', block)[1:]:
        m = re.search(rf"\n {{8}}body:(.*?){NEXT_KEY}", s, re.S)
        out.append((s.split('"')[0], m.group(1) if m else ""))
    return out


def words(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\$\{[^}]*\}", "Penny", re.sub(r"<[^>]+>", "", html))).strip()


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_a_bridge_when_there_is_one_is_short_and_comes_first(path):
    found = steps(path)
    assert len(found) >= 2, path.name
    first_id, first = found[0]
    assert 'class="ls-from"' not in first, f"{path.name}, {first_id}: the first lesson follows the Intro, not a lesson"
    for sid, body in found[1:]:
        if 'class="ls-from"' not in body:
            continue
        m = BRIDGE.match(body)
        assert m, f"{path.name}, {sid}: a bridge opens the Read: <span class=\"ls-from\">what the lesson before gave you</span>"
        line = words(m.group(1))
        assert 3 <= len(line.split()) <= 24, f"{path.name}, {sid}: one short sentence, not {len(line.split())} words: {line!r}"
        assert line[-1] in ".:", f"{path.name}, {sid}: the bridge is a whole sentence: {line!r}"
        assert not re.search(r"\b(?:lesson \d|last lesson|previous lesson|lesson before|you learned)\b", line, re.I), \
            f"{path.name}, {sid}: say what it gave you, not which lesson it was: {line!r}"
        assert body.count('class="ls-from"') == 1, f"{path.name}, {sid}: one bridge per Read"


def test_the_engine_says_what_a_bridge_is():
    js = (LEARN / "lesson.js").read_text(encoding="utf-8")
    assert "ls-from" in js[:js.index("(() => {")], "the top of lesson.js describes the bridge with the other blocks"
