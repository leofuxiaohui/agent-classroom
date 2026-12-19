"""Your progress (/you) and a shorter course map (UAT row 615, the owner, 2026-12-13).

Learn (/units) is the map only: your path, Continue and the units. Your level, your mistakes, the badges, Penny's
evals, the hard cases and the story moved to /you, the You tab's first page. On the map the hero's kicker goes when it
only repeats its button, a row says where you were or its minutes (not both), and Grow folds on a laptop when it's
not on your path. The sidebar calls the map Roadmap (Course map until UAT row 616), your team's Kai and Penny are links, and a redrawn face gets
a new address so a browser that kept the old one (with the headset) fetches the new one.
Run: uv run pytest -q tests/test_you_page.py
"""
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server
from workshop import coach

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
UNITS = (WEB / "units.html").read_text(encoding="utf-8")
YOU = (WEB / "you.html").read_text(encoding="utf-8")
client = TestClient(server.app)


def test_you_is_its_own_page_and_the_you_tabs_first():
    page = client.get("/you").text
    for part in ('id="me"', 'id="story"', 'id="mistakes"', 'id="shelf"', 'id="bosses"', 'id="eval-score"', "whoswho.js", "window.PATH"):
        assert part in page, part
    assert "<title>Your progress" in page and 'class="you"' in page
    assert ("You", [("/you", "Progress"), ("/certificate", "Certificate"), ("/glossary", "Glossary")]) in server.NAV
    assert [t for t in server.tabs() if t[0] == "You"][0][2] == ["/you", "/certificate", "/glossary"]
    r = client.get("/scorecard", follow_redirects=False)
    assert r.status_code == 301 and r.headers["location"] == "/you"
    assert '<a class="side-xp" id="side-xp" href="/you"' in page  # the sidebar's level card opens it
    assert "/you" in coach.PAGES and "badges" in coach.PAGES["/you"] and "badges" not in coach.PAGES["/units"]


def test_the_map_is_only_the_map():
    page = client.get("/units").text
    for part in ('id="me"', 'id="story"', 'id="mistakes"', 'id="shelf"', 'id="bosses"', 'id="eval-score"', "whoswho.js"):
        assert part not in page, part
    assert 'id="un-next"' in page and 'id="un-list"' in page
    assert "function me(" not in UNITS and "whosWho(" not in UNITS and "badgeUp(" not in UNITS


def test_the_sidebar_and_a_lesson_call_it_roadmap():
    nav = dict(server.NAV)
    assert nav["Learn"] == [("/units", "Roadmap")]
    side = client.get("/agent").text
    a = re.search(r'<a href="/units"[^>]*>(.*?)</a>', side, re.S).group(1)
    assert "Roadmap" in a and "All units" not in a and "Course map" not in a
    lesson = (WEB / "learn" / "lesson.js").read_text(encoding="utf-8")
    assert "All units" not in lesson and "Course map" not in lesson and ">Roadmap</a>" in lesson


def test_the_heros_kicker_goes_when_it_only_repeats_the_button():
    assert 'const PLAIN = ["Continue", "Start here", "Next up"];' in UNITS
    assert 'const said = PLAIN.includes(top) ? "" : `<small>' in UNITS and "${said}" in UNITS
    # A milestone still says itself: "AI Explorer done · Advanced next", "Every unit done".
    xp = (WEB / "xp.js").read_text(encoding="utf-8")
    for kick in ('"Continue"', '"Next up"', '"Start here"'):
        assert kick in xp, kick


def test_grow_folds_on_a_laptop_when_its_not_on_your_path():
    assert 'const fold = key === "grow" && pathKey() !== "engineer" && !mine && !ls.some((l) => isDone(l.id) || ring(l.id) > 0);' in UNITS
    assert 'class="un-fold" aria-expanded="false" aria-controls="un-${key}"' in UNITS and "not on your path<b>Show them</b>" in UNITS
    assert 'e.target.closest(".un-group, .un-fold")' in UNITS  # one handler opens a group and the fold
    assert ".un-fold:focus-visible" in UNITS and ".un-fold, .un-fold b { font-size: 13px; }" in UNITS


def test_the_hard_cases_are_rows_and_the_evals_one_line_before_unit_10():
    assert "What it needs" not in YOU and "#bosses .sc-boss" in YOU
    note = server.EVAL_NOTE
    assert "<b>Penny's evals</b> · her score shows here once you run them in" in note and 'href="/learn/tests"' in note
    css = (WEB / "style.css").read_text(encoding="utf-8")
    assert ".sc-evals.later { background: none; border: 0; padding: 0;" in css and ".sc-evals.later h2 { display: none; }" in css


def test_your_team_links_kai_and_penny():
    assert 'const GO = { kai: ["button", "Ask Kai"], penny: ["a", "See her on the Agent page"] };' in YOU
    assert "' href=\"/agent\"'" in YOU and "' type=\"button\" data-kai'" in YOU
    assert "window.Kai?.open" in YOU
    kai = (WEB / "kai.js").read_text(encoding="utf-8")
    assert "open: () => { if (!S.open) show(true); }," in kai


def test_a_redrawn_face_gets_a_new_address():
    faces = (WEB / "faces.js").read_text(encoding="utf-8")
    assert "const FACE_V = 2;" in faces
    assert 'return `/static/art/${file}${/^you(?:-[a-z]+)*\\.svg$/.test(file) ? `?v=${FACE_V}` : ""}`;' in faces  # (your photo comes first)
    assert "(\\?v=\\d+)?$/" in faces and '${m[3] || ""}' in faces  # a skin swap keeps the tag (web/skin.js)
    assert "window.artSrc(`${file}.svg`)" in faces and "window.artSrc(window.skinArt(name))" in YOU


def test_see_your_badges_lands_on_the_badges_once_the_shelf_is_filled():
    # The browser jumps to #badges-h before /api/progress fills the shelf, when the page is too short to bring the
    # heading up (a phone landed with it half way down), so the page goes there again once, after the first fill.
    assert "let card = null, landed = false, failed = false;" in YOU
    assert 'if (!landed) { landed = true; const at = location.hash ? document.getElementById(location.hash.slice(1)) : null; at?.scrollIntoView({ block: "start" }); }' in YOU


def test_the_left_column_fits_rileys_orders_and_six_badges():
    # 340px put Riley's orders on a line of their own in Who's who (row 297); 350px fits them and the shelf's six across
    assert "@media (min-width: 1180px) { .yo .sc-wrap { grid-template-columns: 350px minmax(0, 1fr); } }" in YOU


def test_every_badge_is_on_one_shelf_and_each_kind_is_a_button():
    """UAT row 680 (the owner, 2026-12-16: "no need for path focused and hide other path, we can just show them all"):
    one count, all 25 on one shelf, and a button per kind that counts it and, pressed, shows only it. Until then your
    path's badges came first, a key named the shapes, and the rest folded under one button (row 616)."""
    assert "<b>${card.earned} of ${card.total}</b> earned" in YOU and "on your path" not in YOU
    for gone in ('id="more"', 'id="shelf-more"', "onPath", "learn.path", "moreOpen", "sc-legend"):
        assert gone not in YOU, gone
    assert '<div class="sc-kinds" id="legend" role="group" aria-label="Show one kind of badge"></div>' in YOU
    for kind, words in (("work", "Your work, checked"), ("challenge", "Code challenges"), ("boss", "Hard cases")):
        assert f'["{kind}", "{words}"' in YOU
    assert 'data-kind="${k}" aria-pressed="false"' in YOU and 'data-kind="${kindOf(b)}"' in YOU
    assert 'pathLength="100" stroke-dasharray="${pct} 100"' in YOU, "a kind's shape is drawn round as far as you've got"
    assert "kind = kind === b.dataset.kind ? null : b.dataset.kind" in YOU, "pressed again, it shows them all"
    assert ".sc-shelf .sc-badge[hidden] { display: none; }" in YOU, "style.css's display: flex would show a hidden badge"
    assert "const todo = left[0]" in YOU, "Next badge is the first one not earned, whatever your path"


def test_the_four_new_badges_each_have_a_your_work_block():
    from workshop import learn, story
    for day, (unit, lesson) in {10: ("prompt", "playground"), 11: ("tools", "doer"), 12: ("trace", "one"), 13: ("tests", "draft")}.items():
        assert learn.WORK[day] == (unit, lesson) and story.DAYS[day]["giver"] == "kai"
        page = (WEB / "learn" / f"{unit}.html").read_text(encoding="utf-8")
        assert f"work: {{ day: {day} }}" in page and unit not in learn.OPTIONAL, unit
