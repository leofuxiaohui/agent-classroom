"""Every unit's Intro shows a concept map in the Goal's place: its terms as boxes, the verbs that join them as arrows,
and each box opens the lesson that teaches it (COURSE_SOP B9). Unit 21 had the first. The map is data, `map:` in the unit,
in strict JSON, and lesson.js draws it (mapHtml), so these checks read the data: every lesson has a box, every box
opens a lesson that exists, and in each layout every box sits inside the picture, apart from the others, joined to
one. Lanes group the boxes of each way to search (keyword, vector), and a box opened from the map comes back to it
on Back. UAT.md rows 647 (Unit 21, scripts/uat/intro_map.py) and 649 (the rest, scripts/uat/intro_maps.py).
Run: uv run pytest -q tests/test_intro_map.py
"""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LEARN = ROOT / "web" / "learn"
JS = (LEARN / "lesson.js").read_text(encoding="utf-8")
UNITS = {int(n): f for n, f in re.findall(r'(\d+): \["(\w+)", "', JS[JS.index("const LESSONS"):JS.index("const link =")])}


def src(unit: str) -> str:
    return (LEARN / f"{unit}.html").read_text(encoding="utf-8")


def steps(html: str) -> list[str]:
    return re.findall(r'^      \{ id: "(\w+)"', html, re.M)


def the_map(unit: str) -> dict:
    m = re.search(r"\n    map: (\{.*?\n    \}),\n", src(unit), re.S)
    assert m, f"{unit}: no map: block"
    return json.loads(m.group(1))


MAPPED = [f.stem for f in sorted(LEARN.glob("*.html")) if "\n    map: {" in f.read_text(encoding="utf-8")]


def test_unit_21_has_a_map():
    assert "vectors" in MAPPED


def test_every_unit_with_a_page_has_a_map():
    """Every Intro shows its map (B9), after the owner asked for one on all of them; Unit 7 has no page here."""
    pages = [f for f in UNITS.values() if (LEARN / f"{f}.html").exists()]
    assert len(pages) == 24
    assert [f for f in pages if f not in MAPPED] == []


@pytest.mark.parametrize("unit", MAPPED)
def test_every_lesson_has_a_box_and_every_box_a_lesson(unit):
    M, ids = the_map(unit), steps(src(unit))
    taught = {n["at"] for n in M["nodes"].values() if "at" in n}
    assert set(ids) <= taught, f"{unit}: lessons with no box: {set(ids) - taught}"
    for k, n in M["nodes"].items():
        assert ("at" in n) != ("unit" in n), f"{k}: a box opens one lesson here (at) or one other unit (unit)"
        assert n["t"] and len(n["t"]) <= 22, f"{k}: a term, a few words at most"
        if "at" in n:
            assert n["at"] in ids, f"{k}: no lesson {n['at']!r} in {unit}"
        else:
            u, lesson = n["unit"]
            assert u in UNITS, f"{k}: no Unit {u}"
            assert not lesson or lesson in steps(src(UNITS[u])), f"{k}: no lesson {lesson!r} in Unit {u}"
        assert n.get("kind", "") in ("", "warn"), f"{k}: every box is in the flow (a rail beside it read as standalone)"


@pytest.mark.parametrize("unit", MAPPED)
@pytest.mark.parametrize("dev", ["laptop", "phone"])
def test_each_layout_places_every_box_apart_and_joins_it(unit, dev):
    M = the_map(unit)
    D = M[dev]
    W, H = D["size"]
    B = D["box"]
    assert set(B) == set(M["nodes"]), f"{dev}: every box has a place, and only the boxes"
    for k, (x, y, w, h) in B.items():
        assert 0 <= x and 0 <= y and x + w <= W and y + h <= H, f"{dev}: {k} leaves the picture"
        assert w >= 100 and h >= 38, f"{dev}: {k} is too small to read or press"
    keys = list(B)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            ax, ay, aw, ah = B[a]
            bx, by, bw, bh = B[b]
            gap = max(bx - (ax + aw), ax - (bx + bw), by - (ay + ah), ay - (by + bh))
            assert gap >= 10, f"{dev}: {a} and {b} touch or overlap"
    joined = set()
    for e in D["edges"]:
        a, b, say = e[:3]
        assert a in B and b in B and a != b, f"{dev}: {e} joins no boxes"
        assert len(say) <= 12, f"{dev}: {e}: an arrow says a verb, no more"
        for v in (e[3] if len(e) > 3 else []):
            assert 0 <= v[0] <= W and 0 <= v[1] <= H, f"{dev}: {e} bends outside the picture"
        joined |= {a, b}
    assert not set(B) - joined, f"{dev}: boxes with no arrow: {set(B) - joined}"


@pytest.mark.parametrize("unit", MAPPED)
@pytest.mark.parametrize("dev", ["laptop", "phone"])
def test_a_lane_holds_its_boxes_and_no_other(unit, dev):
    M = the_map(unit)
    D = M[dev]
    W, H = D["size"]
    lanes = D.get("lanes", {})
    # Every lane has a place, and only the lanes; the tall layout may leave them all out, where its two columns have no
    # room for a lane's name (Unit 19).
    assert set(lanes) == set(M.get("lanes", {})) or (dev == "phone" and not lanes), f"{dev}: every lane has a place, and only the lanes"
    for k, (x, y, w, h, *at) in lanes.items():
        L = M["lanes"][k]
        assert L["t"] and len(L["t"]) <= 16 and len(L["s"]) <= 22, f"{k}: a name and a few words"
        assert 0 <= x and 0 <= y and x + w <= W and y + h <= H, f"{dev}: lane {k} leaves the picture"
        assert set(at[0].split() if at else []) <= {"top", "bottom", "end"}, f"{dev}: lane {k}: its name goes top or bottom"
        name_top = "bottom" not in (at[0] if at else "")
        for b in L["has"]:
            bx, by, bw, bh = D["box"][b]
            assert bx >= x + 8 and bx + bw <= x + w - 8, f"{dev}: {b} sticks out of lane {k}"
            assert by >= y + (26 if name_top else 8) and by + bh <= y + h - (8 if name_top else 26), f"{dev}: {b} sits on lane {k}'s name"
        for b, (bx, by, bw, bh) in D["box"].items():
            if b not in L["has"]:
                assert bx >= x + w or bx + bw <= x or by >= y + h or by + bh <= y, f"{dev}: {b} is not in lane {k} but sits in it"


def test_both_layouts_show_the_same_ideas():
    for unit in MAPPED:
        M = the_map(unit)
        pairs = lambda dev: {(a, b) for a, b, *_ in M[dev]["edges"]}
        # The tall layout may draw an arrow the other way round, or skip one that goes without saying, but no new idea.
        assert len(pairs("phone") - pairs("laptop") - {(b, a) for a, b in pairs("laptop")}) <= 1, unit


def test_an_arrow_says_the_same_on_each_layout_and_adds_to_its_boxes():
    # An arrow's label reads as a sentence with its two boxes ("Terms add up to BM25 score"), so a phone's cut-down
    # "split" or "scored" reads wrong, and a label that repeats a box's name ("Terms scored by BM25 score") says nothing.
    # The laptop's map has no room on some short arrows: those stay blank on both.
    stem = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())[:5]
    for unit in MAPPED:
        M = the_map(unit)
        says = lambda dev: {frozenset((a, b)): say for a, b, say, *_ in M[dev]["edges"]}
        lap, ph = says("laptop"), says("phone")
        for pair in lap.keys() & ph.keys():
            assert lap[pair] == ph[pair], f"{unit}: {sorted(pair)} says {lap[pair]!r} on a laptop, {ph[pair]!r} on a phone"
        for a, b, say, *_ in M["laptop"]["edges"] + M["phone"]["edges"]:
            names = {stem(w) for k in (a, b) for w in M["nodes"][k]["t"].split() if len(w) > 3}
            assert not {stem(w) for w in say.split() if len(w) > 3} & names, f"{unit}: {a} {say!r} {b} repeats a box's name"


def test_the_map_takes_the_goals_place_only_where_a_unit_has_one():
    intro = JS[JS.index("const introHtml"):JS.index("function draw()")]
    assert '${L.map ? mapHtml() : L.can?.length ? `<section class="du-intro">${tag(window.icon("cap"), "Goal")}' in intro
    assert 'data-at="${i}"' in intro and 'href="/learn/${file}' in intro, "a box opens its lesson, or its unit"
    assert "stepDone(i)" in intro, "a box shows ✓ once its lesson is done"
    assert "map:" in (ROOT / "web" / "icons.js").read_text(encoding="utf-8")
    m = JS[JS.index("const mapHtml"):JS.index("const mapHtml") + 5000]
    assert 'tag(window.icon("map"), "Map")' in m, "the tag is the name alone: that a box opens its lesson goes without saying"
    assert 'tag(window.icon("cap"), "Goal")' in m, "the line under the map is the unit's Goal, tagged like the Map"
    assert "Lesson ${i + 1}" not in m and "i + 1" not in m, "no lesson numbers on the map: a done box gets a ✓ on its corner"
    assert '<i class="mp-ok"' in m and "inner(`Unit ${u}`)" in m, "a ✓ once done; a term from another unit keeps its unit's number"


def test_back_from_a_map_box_comes_back_to_the_map():
    # go() replaces the history entry (the tabs and the foot only turn the page), so a box keeps the Intro's entry
    # first, and Back to #intro or no hash at all draws the Intro again.
    assert 'b.dataset.node !== undefined) { history.pushState(null, "", location.href); go(+b.dataset.at); }' in JS
    assert 'intro = h === "intro" || !h' in JS and "if ((j >= 0 || intro) && j !== at) go(j);" in JS


def test_the_map_has_the_units_goal_under_it():
    for unit in MAPPED:
        can = the_map(unit)["can"]
        assert can and can[0].isupper() and can.endswith(".") and len(can) <= 110, unit


def test_the_map_is_as_wide_as_the_card_and_swaps_by_its_own_width():
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".du-map { max-width: none; container-type: inline-size; }" in css
    assert "@container (max-width: 639px) { .mp-box.laptop { display: none; } .mp-box.phone { display: block; } }" in css
    assert "font-size: min(15px, calc(13.5 * 100cqw / var(--w)))" in css, "text scales with the boxes and never grows past 15px"


def test_a_box_shows_its_name_and_tracing_it_says_what_it_is():
    # Thirteen boxes with a definition under each name read as 26 lines at once: a box shows its name, and pointing at
    # it (a phone's first tap; the second opens it) lights its arrows and puts its one line under the map.
    m = JS[JS.index("const mapHtml"):JS.index("const mapHtml") + 5000]
    assert "<small>" not in m, "a box shows its name only"
    assert '<p class="mp-def" aria-live="polite">${mapHint()}</p>' in m, "the line under the map, read out when it changes"
    assert '<g class="mp-ed" data-a="${a}" data-b="${b}">' in m, "each arrow knows the two boxes it joins"
    t = JS[JS.index("const trace = (n)"):JS.index("// \"Builds from Penny's spec\"")]
    assert "`<b>${esc(c.t)}</b>: ${esc(s)}`" in t, "the name and what it is, and nothing on what feeds it"
    assert 'matchMedia("(hover: none)")' in JS and "e.preventDefault(); e.stopPropagation(); trace(n);" in t, "a phone's first tap traces, the second opens"
    assert 'n?.matches(":focus-visible")' in t, "the keyboard traces too, a tap's focus does not"
    assert "traced = null;  // a redrawn map starts with no box traced" in JS
    for unit in MAPPED:
        for k, c in the_map(unit)["nodes"].items():
            # what it is, to someone who hasn't read the lesson: a phrase, not a hint ("E1 or E2?" said nothing of an air
            # fryer), one line on a laptop and two on a phone; and no "Penny" or "her", since a student can rename the agent
            assert c["s"] and len(c["s"]) <= 66, f"{unit}: {k}'s line is longer than the line under the map"
            assert len(c["s"].split()) >= 6, f"{unit}: {k}'s line {c['s']!r} is a hint, not what it is"
            assert not re.search(r"\b(Penny|she|her)\b", c["s"]), f"{unit}: {k}'s line names the agent, who may have been renamed"
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".mp-def { position: relative;" in css, "at rest the line stays under the map: stuck, the hint covered the map's middle"
    assert ".mp-box.tracing ~ .mp-def { position: sticky; bottom: calc(var(--du-foot-h, 0px) + 8px); pointer-events: none;" in css, \
        "while a box is traced on a tall map, the line stays in sight above the sticky footer, and lets the mouse through"
    assert "color: inherit; text-align: center;" in css and ".mp-t { display: flex; align-items: center; justify-content: center;" in css, "a box holds its name only, so the name sits in its middle"
    assert 'root.style.setProperty("--du-foot-h"' in JS and "footSize?.disconnect();" in JS, "each draw's footer is measured, the last one let go"
    assert ".mp-box.tracing .mp-n:not(.near) { opacity: 0.3; }" in css and "@media (prefers-reduced-motion: reduce) { .mp-n, .mp-ed, .mp-lane { transition: none; } }" in css


BARE = {"vectors"}  # Unit 21 keeps its six bare arrows and its shape: the owner's call (2026-12-15)


@pytest.mark.parametrize("unit", [u for u in MAPPED if u not in BARE])
def test_a_map_reads_at_a_glance(unit):
    # COURSE_SOP B10: a newcomer reads each arrow as a sentence (Chunks scored by Keyword search), so every one has a
    # verb, and reads the wide map top to bottom, so none points up there (a phone's two columns may need one).
    M = the_map(unit)
    for dev in ("laptop", "phone"):
        for a, b, say, *_ in M[dev]["edges"]:
            assert say.strip(), f"{unit} {dev}: {a} > {b} has no verb"
    mid = lambda k: M["laptop"]["box"][k][1] + M["laptop"]["box"][k][3] / 2
    up = [f"{a}>{b}" for a, b, *_ in M["laptop"]["edges"] if mid(b) < mid(a) - 1]
    assert not up, f"{unit}: on a laptop these arrows point up: {up}"


def test_a_box_from_another_unit_opens_the_lesson_its_own_map_names():
    # The four Agent loop boxes once opened Unit 5's Intro or the wrong lesson: where the home unit's map has a box of
    # the same name, the outside box opens that box's lesson (COURSE_SOP B10).
    by_n = {n: f for n, f in UNITS.items() if f in MAPPED}
    for unit in MAPPED:
        for k, c in the_map(unit)["nodes"].items():
            if "unit" not in c or c["unit"][0] not in by_n:
                continue
            home = {n["t"]: n.get("at") for n in the_map(by_n[c["unit"][0]])["nodes"].values() if "at" in n}
            if c["t"] in home:
                assert c["unit"][1] == home[c["t"]], f"{unit}.{k}: {c['t']} opens #{c['unit'][1]}, its own map opens #{home[c['t']]}"
