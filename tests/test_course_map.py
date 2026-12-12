"""Learn (/units) is the course map on every screen: Continue on top, the five groups as one line, then a short
"How to learn this course". A wide screen used to skip it and jump straight into your unit, so a laptop never saw
the map. The facts in the guide come from the docs and the code, so these check them against their sources.
Run: uv run pytest -q tests/test_course_map.py
"""
import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server
from workshop import learn

ROOT = Path(__file__).resolve().parents[1]
SRC = (ROOT / "web" / "units.html").read_text(encoding="utf-8")
WORKSHOP = (ROOT / "WORKSHOP.md").read_text(encoding="utf-8")
LESSON_JS = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")


def page() -> str:
    return TestClient(server.app).get("/units").text


def path_data(html: str) -> dict:
    return json.loads(re.search(r"<script>window\.PATH = (\{.*?\});</script>", html).group(1))


def test_a_wide_screen_stays_on_the_map():
    assert "location.replace" not in SRC and "location.href =" not in SRC
    assert 'matchMedia("(min-width: 861px)")' in SRC and 'addEventListener("change", draw)' in SRC  # redrawn, not sent away


def test_continue_comes_from_the_same_place_as_the_sidebars():
    assert "XP?.next?.()" in SRC  # web/xp.js picks it for the sidebar's Continue card too, so the two agree
    assert SRC.index('id="un-next"') < SRC.index('id="un-list"') < SRC.index('id="un-guide-h"')
    assert '"Continue"' in SRC and "`Start with Unit ${" in SRC and 'role="progressbar"' in SRC


def test_the_map_has_every_unit_the_sidebar_has_in_its_group():
    html = page()
    side = re.findall(r'data-lesson="([a-z_]+)"', html)
    units = path_data(html)["lessons"]
    assert [u["id"] for u in units] == side and len(side) == 25
    # The groups, in the sidebar's order, each with its key from workshop/learn.py.
    keys = re.findall(r'^\s*\["([a-z]+)", "([A-Za-z]+)", "[a-z]+", "', SRC.split("const GROUPS = [")[1].split("];")[0], re.M)
    assert [k for k, _ in keys] == list(learn.UNIT_GROUPS.values())
    assert [name for _, name in keys] == list(learn.UNIT_GROUPS)
    for group, key in learn.UNIT_GROUPS.items():
        nav = [h.rsplit("/", 1)[-1] for h, _ in dict(server.NAV)[group]]
        assert [u["id"] for u in units if u["unit"] == key] == nav, group
    # The units come from window.PATH, never typed into the page.
    script = SRC.split("<script>")[1]
    for _, href, name in server._units():
        if name not in learn.UNIT_GROUPS:  # "Launch" is a group and a unit
            assert f'"{name}"' not in script and href not in script, f"{name} is typed into units.html"
    assert "P.lessons.filter((l) => l.unit === key)" in SRC


def test_each_unit_shows_done_current_its_star_and_minutes():
    assert "learn.done.${id}" in SRC and 'aria-current="step"' in SRC
    assert "un-star" in SRC and "l.core" in SRC
    assert "learn.mins.${l.id}" in SRC and "l.mins" in SRC
    assert 'key === "grow" ? " un-opt"' in SRC and "border-style: dashed" in SRC  # Grow is optional, so it's dashed
    assert 'href="${adv ? "/certificate?tier=advanced" : "/certificate"}"' in SRC  # both certificates are on the line


def test_the_guide_is_there_and_says_what_the_docs_say():
    guide = SRC.split('<section class="un-guide"')[1].split("</section>")[0]
    assert "How to learn this course" in guide and len(re.findall(r'<li class="un-tip">', guide)) == 4
    # How a unit works: the same blocks, in the same order, as lesson.js; the final check's pass mark.
    flow = re.sub(r"<[^>]+>", "", re.search(r'<p class="un-flow">(.*?)</p>', guide).group(1))
    assert flow == "Read→Try it→Takeaway→Quick check"
    assert "Pass it (2 in 3 right)" in LESSON_JS and "Get 2 in 3 right" in guide
    # Each card is short: a title, a line or two, one action. The core path card gives the time and points at the stars;
    # the full list is in the docs (and the glossary it links to).
    text = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).strip()
    tips = re.findall(r'<li class="un-tip">(.*?)</li>', guide, re.S)
    assert [text(re.search(r"<h3>(.*?)</h3>", t).group(1)) for t in tips] == ["A unit is one idea", "Short on time?", "Your work, checked", "Stuck? Ask Kai"]
    assert all(len(text(t).replace("→", " ").split()) <= 32 for t in tips), [len(text(t).split()) for t in tips]
    assert "core path takes about 2 hours" in text(guide) and 'href="/glossary#core-path"' in guide
    core = "about 2 hours: Unit 0, a few starred lessons from Units 1 to 6, the Agent page, Unit 8's first lesson, then Units 9 and 15."
    assert core in WORKSHOP
    # "a few starred lessons": each Build unit stars some of its lessons, not all of them, and not only the first.
    assert all(isinstance(learn.CORE[k], list) for k, _ in learn.LESSONS)
    assert any(learn.CORE[k] != [1] for k, _ in learn.LESSONS)
    assert core in (ROOT / "README.md").read_text(encoding="utf-8")
    # Your own work, Kai, and the two certificates. No missions or days: the work is in the lessons.
    assert "Your work" in guide and "Your work" in WORKSHOP
    assert not re.search(r"\b(missions?|Day \d)\b", re.sub(r"<[^>]+>", " ", guide), re.I), "the guide has no missions or days"
    assert "add up to about 11 hours" in WORKSHOP and 'id="un-hours"' in guide
    assert "Kai is your coach" in guide and 'id="un-kai"' in guide
    assert 'getElementById("kai-open")?.click()' in SRC
    assert "Units 0 to 15" in guide and "after all 25" in guide and len(server._units()) == 25
    assert not re.search(r"\bSteps?\b", re.sub(r"<[^>]+>", " ", guide)), "a step is only a step of the agent's loop"
