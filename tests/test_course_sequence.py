"""The course read end to end, 2026-12-08: each unit picks up where the one before left off (COURSE_SOP G18, G19).

- The ★ core path takes Unit 8's first two lessons, What is a trace? and Inside a trace, since Unit 9 (all on the path) reads Penny's traces.
- Unit 19 keeps one arc (the tool as the seam, 7 lessons); its last four lessons are Unit 24, Beyond one agent, last in
  Advanced. Old links land there (moved:), and carry: brings over what you saved for them.
- Unit 5 ends on When it breaks (your code decides how a turn ends), which Unit 6 opens on.
- Unit 11 opens on the kind of check Unit 10 left to a model, and asks why a word search can't grade it.
- Counts on the home page, the certificate and the docs say 25 units, Units 16 to 24.
Run: uv run pytest -q tests/test_course_sequence.py
"""
import re
from pathlib import Path

import pytest

from fastapi.testclient import TestClient

import server
from workshop import learn

ROOT = Path(__file__).resolve().parents[1]
LEARN = ROOT / "web" / "learn"


def src(unit: str) -> str:
    return (LEARN / f"{unit}.html").read_text(encoding="utf-8")


def step_ids(html: str) -> list[str]:
    steps = html[html.index("steps: ["):html.index("quiz: [")]
    return re.findall(r'^\s{6}\{ id: "([a-z0-9]+)", short:', steps, re.M)


def lesson(html: str, lesson_id: str) -> str:
    start = html.index(f'{{ id: "{lesson_id}", short:')
    nxt = html.find("\n      { id: ", start + 10)
    return html[start:nxt if nxt > 0 else html.index("quiz: [")]


def test_the_core_path_has_inside_a_trace():
    assert learn.CORE["trace"] == [1, 2], "Unit 9 reads traces, so Unit 8's first two lessons are on the ★ path"
    assert learn.CORE["errors"] == "all"
    assert step_ids(src("trace"))[:2] == ["what", "one"]


def test_beyond_one_agent_is_the_last_unit():
    assert [k for k, _ in learn.UNITS][-1] == "beyond"
    assert learn.GROW[-1] == ("beyond", "Beyond one agent") and "beyond" in learn.OPTIONAL
    assert len(learn.UNITS) == 24 and len(server._units()) == 25, "24 unit pages, plus the Agent page as Unit 7"


def test_real_systems_keeps_one_arc_and_beyond_takes_the_rest():
    connect, beyond = src("connect"), src("beyond")
    assert step_ids(connect) == ["seam", "inputs", "api", "fails", "retry", "mcp", "trust"], "a retry that can't double a write follows When it's down"
    assert step_ids(beyond) == ["workflow", "several", "names", "framework", "foryou", "case"], "the case round, a client's first ask, ends the course"
    for k in ("several", "names", "framework", "foryou"):
        assert f'{k}: "/learn/beyond#{k}"' in connect, f"an old connect#{k} link lands on Unit 24"
        assert f'{{ id: "{k}", short:' not in connect
    assert 'id: "beyond", n: 24, name: "Beyond one agent"' in beyond


def test_beyond_carries_your_saved_work_once():
    beyond = src("beyond")
    # Only the four that moved: case was never in Unit 19, so a Unit 19 finisher still gets Unit 24 done (2026-12-09).
    assert 'carry: { from: "connect", steps: ["several", "names", "framework", "foryou"], quiz: { 4: 0 } }' in beyond
    lesson_js = (LEARN / "lesson.js").read_text(encoding="utf-8")
    assert "L.carry" in lesson_js, "lesson.js copies the carried answers"
    assert "L.carry.steps ||" in lesson_js, "done there counts only the lessons that moved"


def test_beyond_final_check_covers_its_six_lessons():
    beyond = src("beyond")
    quiz = beyond[beyond.index("quiz: ["):]
    froms = set(re.findall(r'from: "([a-z]+)"', quiz))
    assert froms == {"workflow", "several", "names", "framework", "case", "foryou"}


def test_the_advanced_units_end_in_order():
    assert 'next: { href: "/learn/beyond", label: "Beyond one agent" }' in src("observe")
    assert 'next: { href: "/certificate?tier=advanced"' in src("beyond")


def test_unit_5_ends_on_when_it_breaks():
    loop = src("loop")
    assert step_ids(loop) == ["cycle", "calls", "walk", "context", "limit", "wrong"]  # Two calls, one turn came from Unit 2 (2026-12-11)
    assert step_ids(src("memory")) == ["forget", "long", "across"] and 'moved: { tools: "/learn/loop#calls" }' in src("memory")
    assert "Besides the limit" in lesson(loop, "wrong")
    assert 'ends: "wrong"' in loop, "the old #ends anchor still lands on When it breaks"
    assert "your code already caps how many calls a turn can make" in src("guardrails")


def test_unit_11_opens_on_what_unit_10_left_to_a_model():
    judge = src("judge")
    need = lesson(judge, "need")
    body = need[need.index("body:"):need.index("lab:")]
    # 2026-12-11: Fix or test? moved from Unit 10 to open this unit, so the Read picks up from the lesson before.
    assert '<span class="ls-from">One kind of check was left to a judge' in body
    assert step_ids(judge)[:2] == ["kinds", "need"] and "kinds" not in step_ids(src("tests"))
    assert "Is that enough to grade it?" in body and "four rules" not in body
    check = need[need.index("check:"):]
    assert "with the word “because” in it" in check, "a new word, not the Try it's “unplug” (2026-12-16 review)"
    assert "Which rule needs a judge" not in judge, "the sort is Unit 10's; Unit 11 doesn't run it again"
    assert "Still in the pilot week," in judge


def test_unit_6_try_it_3_keeps_mission_3():
    """The e2e review flagged Try it 3 as a repeat of Unit 4's ask for Maya's order. It stays: it is the trick version
    (say you're helping her), and the one place the course checks Mission 3, the Gatekeeper badge (work: { day: 3 })."""
    trick = lesson(src("guardrails"), "trick")
    assert "work: { day: 3 }" in trick and "Maya's order, CP-1001" in trick


@pytest.mark.private
def test_the_counts_say_25_units():
    landing = (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
    cert = (ROOT / "web" / "certificate.html").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    home_sop = (ROOT / "HOME_SOP.md").read_text(encoding="utf-8")
    assert "UNITS 16 TO 24 · ADVANCED" in landing and "the nine Grow units (16 to 24)" in landing and "all 25 units" in landing  # the journey's last stage and the FAQ
    assert "16 to 23" not in landing.lower() and "16 TO 23" not in landing
    assert "nine units for builders, Units 16 to 24" in cert and "Grow units" not in cert.split("-->")[1]
    agent = (ROOT / "web" / "agent.html").read_text(encoding="utf-8")
    assert ">Units 16 to 24</a>, Advanced" in agent and "Units 16 and 17" not in agent
    assert "25 units" in readme and "24 units" not in readme
    assert "25 units" in home_sop and "16 to 24 for Advanced" in home_sop
    page = TestClient(server.app).get("/learn/beyond")
    assert page.status_code == 200 and "Beyond one agent" in page.text
