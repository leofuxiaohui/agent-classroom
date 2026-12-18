"""Each unit opens on its POV: a moment at Copper Pot (Riley's pan, Maya's kettle, Friday's prompt) told to you, the
person running Penny, in a few short sentences. It's `pov:` on the unit, drawn on the Intro under the title in a box
tagged POV like a Try it, and ends on the question the unit answers (the Goal under it says what you'll be able to do); no lesson has one, so Lesson 1 starts on the idea. UAT.md rows 136 and 211 walk through it.
Run: uv run pytest -q tests/test_scenes.py
"""
import re
from pathlib import Path

from workshop import learn

ROOT = Path(__file__).resolve().parents[1]


def scene(unit: str) -> str:
    src = (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")
    head = src.split("    steps: [", 1)[0]
    m = re.search(r"\n    pov: `([^`]*)`,\n", head)
    assert m, f"{unit}: the unit has its POV, pov: `...`, on the Intro"
    return re.sub(r"<[^>]+>|\$\{[^}]+\}", "Penny", m.group(1))


def test_every_unit_opens_on_a_short_scene():
    for unit, _ in learn.UNITS:
        words = len(scene(unit).split())
        sentences = len(re.findall(r"[.?!:](?:”|\))?(?:\s|$)", scene(unit)))
        assert 20 <= words <= 50 and sentences <= 5, f"{unit}: {words} words; a scene is short"


def test_the_numbers_in_them_are_the_course_s_own():
    # Real orders and real pilot numbers, so a scene never says something the unit then contradicts.
    assert "CP-1006" in scene("memory") and "CP-1007" in scene("tools") and "CP-1003" in scene("guardrails")
    assert "153 chats" in scene("errors") and "Friday" in scene("change")
    # Monitoring's median is read from the pilot data: it typed "2.6 seconds", v1's alone, for a week of 2.4 s (2026-12-04).
    watch = (ROOT / "web" / "learn" / "watch.html").read_text(encoding="utf-8")
    assert "half of Penny's turns took under ${secs(T.p50_ms)}" in watch and "2.6 seconds" not in watch
    # Releases asks you to guess what broke, then shows the checks: its scene keeps the numbers back.
    assert "4.8" not in scene("change") and "2.7" not in scene("change")


def test_every_name_a_pov_fills_in_is_defined_on_its_page():
    # scene() reads every ${...} as "Penny", so it can't see a name the page never defines: Unit 6's new POV named the
    # store with ${esc(store)} on a page that had only bot, and the Intro threw "store is not defined" (2026-12-17).
    for unit, _ in learn.UNITS:
        src = (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")
        m = re.search(r"\n    pov: `([^`]*)`,\n", src.split("    steps: [", 1)[0])
        for name in re.findall(r"\$\{esc\((\w+)\)\}", m.group(1)):
            assert re.search(rf"\bconst [^;]*\b{name} = ", src), f"{unit}: its POV fills in {name}, which the page never defines"


def test_each_scene_is_told_to_you():
    # POV: you're the one at the store. Customers stay "they", so "you" is never Riley.
    for unit, _ in learn.UNITS:
        assert re.search(r"\b(?:you|your|you're|you'd)\b", scene(unit), re.I), f"{unit}: tell the moment to you"


def test_only_the_intro_has_the_box():
    # The POV sits on the Intro, where the unit starts. In a lesson it read like a second Intro.
    for unit, _ in learn.UNITS:
        src = (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")
        assert 'class="ls-scene"' not in src, f"{unit}: the POV is pov: on the unit, not a box in a lesson"
    js = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    intro = js[js.index("const introHtml"):][:1500]
    assert intro.index('class="du-title"') < intro.index('<div class="ls-scene">') < intro.index('<p>${linked(L.pov') \
        < intro.index('class="du-intro"'), "the Intro draws the POV under the title, before the Goal"


def test_the_tag_looks_like_the_other_blocks():
    # The POV is labelled the way Try it and Quick check are: a du-lbl tag, an icon chip and the name, in sky blue.
    js = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    assert 'tag(window.icon("eye"), \'<abbr title="Point of view">POV</abbr>\')' in js, "a screen reader says what POV means"
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".ls-scene {" in css and ".ls-scene > .du-lbl {" in css and ".ls-scene > .du-lbl i {" in css
    assert ".ls-scene::before" not in css + (ROOT / "web" / "skins.css").read_text(encoding="utf-8"), "one tag, not two"
    assert ".ls-scene > .du-lbl {" in (ROOT / "web" / "skins.css").read_text(encoding="utf-8"), "the skins colour the tag"


def test_each_pov_is_a_hook():
    # The POV sets up the unit and leaves the answer to it: it ends on the question the unit answers (value ends on
    # what rides on the answer).
    for unit, _ in learn.UNITS:
        s = scene(unit)
        assert s.endswith("?") or unit == "value", f"{unit}: end on the question the unit answers: {s[-60:]!r}"
