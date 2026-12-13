"""Roadmap (All units until UAT row 615, Course map until row 616) in the laptop sidebar (UAT row 186): a way to the course map from every page, with a count of units done."""
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server
from workshop import coach, learn

ROOT = Path(__file__).resolve().parent.parent
client = TestClient(server.app)


def side(path: str) -> str:
    page = client.get(path).text
    return page[page.index('<aside class="side">'):page.index("</aside>")]


def test_every_workshop_page_links_to_the_course_map_above_the_units():
    for path in ("/learn/knowledge", "/agent", "/crm", "/scorecard", "/traces", "/glossary"):
        s = side(path)
        learn_at, plan_at = s.index("<h2>Learn</h2>"), s.index("<h2>Plan</h2>")
        assert learn_at < s.index('<a href="/units"') < plan_at, path
        assert s.index("<h2>The business</h2>") < learn_at, path


def test_the_link_is_marked_on_the_map_itself_and_not_a_unit():
    s = side("/units")
    a = re.search(r'<a href="/units"([^>]*)>(.*?)</a>', s).groups()
    assert 'aria-current="page"' in a[0] and "data-lesson" not in a[0]  # not counted as a unit by XP.lessons
    assert "Roadmap" in a[1] and "All units" not in a[1] and "Course map" not in a[1] and 'id="side-units"' in a[1] and 'class="side-n side-all"' in a[1]
    required = sum(1 for _, h, _ in server._units() if h.rsplit("/", 1)[-1] not in learn.OPTIONAL)
    assert required == 16 and f">{required} units · ★ core path</small>" in a[1]  # before the script counts


def test_the_count_is_the_same_as_progress():
    js = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
    assert 'getElementById("side-units")' in js and ".side [data-lesson]:not([data-optional])" in js
    assert "req.every(isOn) ? every : req" in js and "done · ★ core path" in js
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".side-n.side-all {" in css


def test_the_phone_keeps_its_learn_tab_and_kai_knows_the_page():
    assert [t for t in server.tabs() if t[0] == "Learn"][0][2][0] == "/units"
    assert "(/units)" in coach.site_map(server.NAV) and "/units" in coach.PAGES
