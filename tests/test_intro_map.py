"""A unit's Intro can show a concept map in the Goal's place: its terms as boxes, the verbs that join them as arrows,
and each box opens the lesson that teaches it (COURSE_SOP B9). Unit 21 has one. The map is data, `map:` in the unit,
in strict JSON, and lesson.js draws it (mapHtml), so these checks read the data: every lesson has a box, every box
opens a lesson that exists, and in each layout every box sits inside the picture, apart from the others, joined to
one. Lanes group the boxes of each way to search (keyword, vector), and a box opened from the map comes back to it
on Back. UAT.md row 647, scripts/uat/intro_map.py.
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


@pytest.mark.parametrize("unit", MAPPED)
def test_every_lesson_has_a_box_and_every_box_a_lesson(unit):
    M, ids = the_map(unit), steps(src(unit))
    taught = {n["at"] for n in M["nodes"].values() if "at" in n}
    assert set(ids) <= taught, f"{unit}: lessons with no box: {set(ids) - taught}"
    for k, n in M["nodes"].items():
        assert ("at" in n) != ("unit" in n), f"{k}: a box opens one lesson here (at) or one other unit (unit)"
        assert n["t"] and len(n["t"]) <= 22 and len(n.get("s", "")) <= 34, f"{k}: a term and a few words, no more"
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
    assert set(lanes) == set(M.get("lanes", {})), f"{dev}: every lane has a place, and only the lanes"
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


def test_the_map_takes_the_goals_place_only_where_a_unit_has_one():
    intro = JS[JS.index("const introHtml"):JS.index("function draw()")]
    assert '${L.map ? mapHtml() : L.can?.length ? `<section class="du-intro">${tag(window.icon("cap"), "Goal")}' in intro
    assert 'data-at="${i}"' in intro and 'href="/learn/${file}' in intro, "a box opens its lesson, or its unit"
    assert "stepDone(i)" in intro, "a box shows ✓ once its lesson is done"
    assert "map:" in (ROOT / "web" / "icons.js").read_text(encoding="utf-8")
    m = JS[JS.index("const mapHtml"):JS.index("const mapHtml") + 4000]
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
