"""Learn (/units) is the course map, and /you is your progress (UAT row 615); /learn, the old Path, goes to the map
and /scorecard, the old Progress, to /you. Your own work is checked inside the lessons: each piece (workshop/learn.py's WORK and CHALLENGE) has a
"Your work" block in the lesson that asks for it, and nowhere else: in its Try it, or for a challenge in Units 16
to 23, in its builders fold (builders: { challenge: { day: N, text } }, COURSE_SOP I1). UAT.md row 213 walks through it.
Run: uv run pytest -q tests/test_path.py
"""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from workshop import free_tools, learn, story

ROOT = Path(__file__).resolve().parents[1]
client = TestClient(server.app)
ORDER = [k for k, _ in learn.PLAN + learn.LESSONS] + ["agent"] + [k for k, _ in learn.AFTER_LAUNCH + learn.LAUNCH + learn.GROW]  # Units 0 to 24


def work_blocks() -> dict[tuple[int, str], tuple[str, str]]:
    """Every work: { day: N[, part: "challenge"] } and challenge: { day: N, text } in web/learn/, as
    (day, part) -> (unit, the lesson it sits in)."""
    found = {}
    for f in sorted((ROOT / "web" / "learn").glob("*.html")):
        src = f.read_text(encoding="utf-8")
        for m in re.finditer(r'work: \{ day: (\d+)(?:, part: "(challenge)")? \}|(challenge): \{ day: (\d+), text', src):
            lesson = re.findall(r'\{ id: "([a-z_]+)", short:', src[: m.start()])[-1]
            key = (int(m.group(1) or m.group(4)), m.group(2) or m.group(3) or "work")
            assert key not in found, f"{key} is checked twice: {found[key]} and {(f.stem, lesson)}"
            found[key] = (f.stem, lesson)
    return found


@pytest.mark.parametrize("old,new", [("/learn", "/units"), ("/scorecard", "/you")])
def test_the_old_pages_go_to_learn(old, new):
    r = client.get(old, follow_redirects=False)
    assert r.status_code == 301 and r.headers["location"] == new


@pytest.mark.parametrize("path,source", [("/reel", "instagram"), ("/ig", "instagram"), ("/xhs", "rednote"),
                                         ("/x", "x"), ("/li", "linkedin"), ("/yt", "youtube"),
                                         ("/tt", "tiktok"), ("/tk", "tiktok"), ("/tiktok", "tiktok"), ("/rd", "reddit"), ("/reddit", "reddit"),
                                         ("/th", "threads"), ("/threads", "threads")])
def test_a_profile_short_link_opens_home_tagged_with_its_channel(path, source):
    r = client.get(path, follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"] == f"/?utm_source={source}"
    assert client.get(path).status_code == 200  # the home page it lands on


@pytest.mark.parametrize("tool", list(free_tools.MODULES))
def test_a_tool_has_a_short_link_for_each_channel(tool):
    for channel, source in (("yt", "youtube"), ("x", "x"), ("xhs", "rednote")):
        r = client.get(f"/tools/{tool}/{channel}", follow_redirects=False)
        assert r.status_code == 302 and r.headers["location"] == f"/tools/{tool}?utm_source={source}"
    assert client.get(f"/tools/{tool}/yt").status_code == 200  # the tool it lands on


@pytest.mark.parametrize("path", ["/tools/rag/nope", "/tools/nope/yt"])
def test_a_short_link_to_nothing_is_a_404(path):
    assert client.get(path, follow_redirects=False).status_code == 404


def test_the_roi_embed_is_not_taken_for_a_short_link():
    assert client.get("/tools/roi/embed", follow_redirects=False).status_code == 200


def test_learn_lists_25_units_and_marks_the_optional_ones():
    r = client.get("/units")
    assert r.status_code == 200
    data = json.loads(re.search(r"window\.PATH = (.*?);</script>", r.text).group(1))
    assert [l["id"] for l in data["lessons"]] == ORDER
    assert [l["n"] for l in data["lessons"]] == list(range(0, 25))
    assert {l["id"] for l in data["lessons"] if l["optional"]} == {"fix", "prove", "host", "connect", "voice", "vectors", "skills", "observe", "beyond"} == learn.OPTIONAL
    assert len(data["bosses"]) == 3 and "days" not in data
    assert 'id="side-cont"' in r.text and "XP.cont()" in r.text  # the Continue card in the sidebar


def test_every_piece_of_work_is_in_the_lesson_that_asks_for_it():
    blocks = work_blocks()
    want = {**{(d, "work"): u for d, u in learn.WORK.items()}, **{(d, "challenge"): u for d, u in learn.CHALLENGE.items()}}
    assert blocks == want
    assert set(learn.WORK) == set(story.DAYS), "every check in scripts/check.py has a lesson"


def test_each_badge_links_to_its_lesson():
    data = json.loads(re.search(r"window\.PATH = (.*?);</script>", client.get("/units").text).group(1))
    for key, at in data["work"].items():
        page = client.get(f"/learn/{at['unit']}")
        assert page.status_code == 200 and f'{{ id: "{at["lesson"]}", short:' in page.text, key
    assert {k for k in data["work"] if k.startswith("boss-")} == {f"boss-{b}" for b in story.BOSSES}


def test_no_page_says_mission_or_day():
    for f in (ROOT / "web").rglob("*.html"):
        text = re.sub(r"<!--.*?-->", "", f.read_text(encoding="utf-8"), flags=re.S)
        text = re.sub(r'data-part="mission"|part: "mission"|mission-\d|mission_\d', "", text)
        assert not re.search(r"\b[Mm]issions?\b", text), f"{f.name} still says mission"
        # No day numbers, not even on a pov: the units aren't in the story's order, so Day 4 came before Day 1.
        assert not re.search(r"\bDay \d\b", text), f"{f.name} still says Day N"


def test_the_certificate_page_loads_and_both_are_in_the_sidebar():
    r = client.get("/certificate")
    assert r.status_code == 200 and "Certificate of completion" in r.text and "AI Agent Builder" in r.text
    assert 'href="/units"' in r.text and 'href="/certificate"' in r.text
