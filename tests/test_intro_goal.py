"""A unit's Intro is its POV and its Goal, and a link with no lesson in it opens there.

The lead, the paragraph that summed up the unit under the POV, gave the lessons away (Unit 9's habit, Unit 10's
"regression test"), so it's off the page. It stays as `lead:` for Kai's index (workshop/coach.py), and any word only
it explained now comes up in a lesson. "By the end you can" is the Goal: a box like Try it and Quick check, as wide
as the POV, tagged with a cap chip in fuchsia (violet is the builders box; a tick would read as done). And /learn/<unit> with no #lesson opens the Intro even after you've started, so a unit always
begins on its question; the Continue card links to the exact lesson. UAT.md row 214.
Run: uv run pytest -q tests/test_intro_goal.py
"""
import re
from pathlib import Path

from workshop import learn

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
INTRO = JS[JS.index("const introHtml"):JS.index("function draw()")]


def src(unit: str) -> str:
    return (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")


def test_the_intro_draws_no_lead():
    assert "ls-lead" not in JS and "L.lead" not in INTRO, "the Intro is the POV and the Goal: no lead paragraph"
    assert ".ls-lead" not in (ROOT / "web" / "style.css").read_text(encoding="utf-8"), "no style left for it"


def test_kai_still_reads_the_lead():
    # Off the page, but Kai's index keeps the unit's one-line summary.
    assert '_field(head, "lead")' in (ROOT / "workshop" / "coach.py").read_text(encoding="utf-8")
    for unit, _ in learn.UNITS:
        assert re.search(r"\n    lead: [`\"]", src(unit)), f"{unit}: keep lead: for Kai"


def test_the_goal_is_tagged_like_the_other_blocks():
    assert '<section class="du-intro">${tag(window.icon("cap"), "Goal")}<ul class="du-goals">' in INTRO
    assert "By the end you can" not in JS, "the old heading is gone"
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".du-intro > .du-lbl {" in css and ".du-intro > .du-lbl i {" in css and ".du-intro h2" not in css
    skins = (ROOT / "web" / "skins.css").read_text(encoding="utf-8")
    assert ".du-intro > .du-lbl {" in skins, "the skins colour it too"


def test_the_goal_is_a_box_as_wide_as_the_pov():
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    rule = lambda sheet, sel: re.search(re.escape(sel) + r" \{([^}]*)\}", sheet).group(1)
    goal, pov = rule(css, ".du-intro"), rule(css, ".ls-scene")
    width = lambda r: re.search(r"max-width: ([^;]+);", r).group(1)
    assert width(goal) == width(pov) == "680px", "the Goal lines up with the POV"
    assert "border:" in goal and "padding:" in goal and "border-box" in goal, "a box, like Try it and Quick check"
    skins = (ROOT / "web" / "skins.css").read_text(encoding="utf-8")
    assert re.search(r":where\(\[data-skin\]\) \.du-intro \{[^}]*border: var\(--o-mid\)[^}]*box-shadow", skins), "Cream paper: lines and a shadow, like Try it"
    assert ':where([data-skin="soft"]) .du-intro {' in skins, "Soft flat: a light border, like its Try it"
    assert "#8b5cf6" not in goal and "var(--violet)" not in rule(skins, ":where([data-skin]) .du-intro > .du-lbl i"), "violet is the builders box"


def test_words_only_the_lead_explained_come_up_in_a_lesson():
    lessons = lambda u: src(u)[src(u).index("\n    steps: ["):]
    assert "<b>eval case</b>" in lessons("tests") and "<b>regression test</b>" in lessons("tests")
    assert "<b>pilot</b>" in lessons("trace")
    assert "large language model" in lessons("prompt")
    assert 'href="/learn/host"' in lessons("launch"), "Launch still points to hosting, a Grow unit"


def test_a_link_with_no_lesson_opens_the_intro():
    at = re.search(r"let at = (.*?);\n", JS).group(1)
    assert at.startswith('h === "intro" || !h ? -1'), "no hash: the Intro, even once you've started"
    assert "seen.size" not in at


def test_the_goals_answer_the_pov_without_the_answer():
    # The Goal says what you'll be able to do. It doesn't state what the unit is there to show.
    gone = {"watch": "p95 matters more", "value": "containment makes her look better", "errors": "mixes random chats with flagged",
            "memory": "what the code sends again", "loop": "max_steps"}
    for unit, words in gone.items():
        can = re.search(r"\n    can:\s*\[(.*?)\],\n", src(unit), re.S).group(1)
        assert words not in can, f"{unit}: the Goal gives away {words!r}"


def test_pov_goal_try_it_and_quick_check_share_one_edge():
    """In the skins the four boxes (and the end screen's What to remember) have one edge: a 2px line, 18px corners, a short shadow in a pale tint of the box's
    own color. A saturated shadow (the Goal's first #c026d3) shouts louder than Try it's. The POV's words are plain
    weight, like the Goal's and the Takeaway's, and in Soft flat it has a light line like the others."""
    skins = (ROOT / "web" / "skins.css").read_text(encoding="utf-8")
    rule = lambda sel: re.search(re.escape(sel) + r" \{([^}]*)\}", skins).group(1)
    tint = {"--try-sd": "#bfeee5", "--check-sd": "#ffe7a3"}  # Cream paper's values
    for box in (".ls-scene", ".du-intro", ".du-try", ".du-check", ".du-keep", ".du-answers"):
        r = rule(":where([data-skin]) " + box)
        assert "border: var(--o-mid)" in r and "border-radius: 18px" in r, box
        shade = re.search(r"box-shadow: var\(--sd\) var\(--sd\) 0 ([^;]+);", r).group(1).strip()
        shade = tint.get(shade.removeprefix("var(").removesuffix(")"), shade)
        rgb = [int(shade[i:i + 2], 16) for i in (1, 3, 5)]
        assert min(rgb) >= 160, f"{box}'s shadow {shade} is a pale tint, like Try it's"
        soft = rule(f':where([data-skin="soft"]) {box}')
        assert re.search(r"border: 2px solid #[0-9a-f]{6}", soft) and "box-shadow: none" in soft, f"Soft flat: {box} has a light line"
    assert "font-weight: 400" in rule(":where([data-skin]) .ls-scene"), "the POV's words are plain weight"
