"""The locked certificate is the goal and your status in one picture: the certificate you're working toward, veiled,
with a ring where its seal goes and a stamp per unit (done, up next, to do), and your name on it as you type. The page
is web/certificate.html; no browser here, so these read the code, like tests/test_certificates.py.
Run: uv run pytest -q tests/test_certificate_goal.py
"""
from pathlib import Path

from fastapi.testclient import TestClient

import server

ROOT = Path(__file__).resolve().parents[1]
CERT = (ROOT / "web" / "certificate.html").read_text(encoding="utf-8")
LOCKED = CERT.split("function locked(t) {", 1)[1].split("function paper(t) {", 1)[0]
PAPER = CERT.split("function paper(t) {", 1)[1].split("function show()", 1)[0]


def test_the_locked_view_is_the_certificate_veiled_not_a_checklist_under_it():
    assert 'class="ct-paper ct-ghost ${t.cls}"' in LOCKED, "the same paper, in the level's colors"
    assert ".ct-ghost .ct-veil {" in CERT and "blur(" in CERT.split(".ct-ghost .ct-veil {", 1)[1].split("}", 1)[0]
    assert "${t.title}" in LOCKED and "${t.did}" in LOCKED, "you see what you'll get"
    assert 'class="ct-stamps"' in LOCKED and "t.units.map(stamp)" in LOCKED, "the units are on the paper, as stamps"
    assert "ct-grid" not in CERT and "ct-u" not in CERT.replace("ct-up", ""), "no separate chip grid any more"
    assert 'class="ct-lock"' in LOCKED and "stroke-dashoffset" in LOCKED, "a ring with the drawn lock, where the seal goes"


def test_each_stamp_shows_done_up_next_or_to_do_and_opens_its_unit():
    assert '"done" : l === nxt ? "now" : "todo"' in LOCKED and "Up next" in LOCKED
    assert 'href="${esc(l.href)}"' in LOCKED
    assert '", done" : ", to do"' in LOCKED, "a screen reader hears the state too"
    assert "it's yours." in LOCKED and "${todo.length} to go" in LOCKED


def test_status_shows_for_both_levels():
    assert "${t.label}: ${done} of ${t.units.length} units done" in LOCKED  # the heading, for Basic and Advanced
    assert '${done} of ${t.units.length}</b>' in LOCKED, "under the ring"
    assert 't.key === "advanced" && l.optional ? " plus" : ""' in LOCKED, "on Advanced, Units 16 to 18 are the extra stamps"
    assert '.ct-st.plus small::after { content: " · Advanced"' in CERT
    assert "earned(TIERS.basic)" in LOCKED and 'data-go="advanced"' in LOCKED, "Basic points on to Advanced"
    page = TestClient(server.app).get("/certificate?tier=advanced")
    assert page.status_code == 200 and "AI Agent Builder" in page.text


def test_you_can_type_your_name_before_you_finish_and_it_stays_in_this_browser():
    assert "Name on your certificate" in LOCKED and "Saved in this browser only." in LOCKED
    assert 'id="ct-name"' in LOCKED and 'localStorage.setItem("learn.name", e.target.value)' in LOCKED
    assert 'localStorage.getItem("learn.name")' in LOCKED and "nm.textContent = e.target.value" in LOCKED, "it shows on the paper at once"
    assert "textContent" in LOCKED.split('addEventListener("input"', 1)[1], "set as text, never as HTML"
    # the same key the earned certificate reads, so the name you typed early is there when you've earned it
    assert 'localStorage.getItem("learn.name")' in PAPER and 'localStorage.setItem("learn.name", e.target.value)' in PAPER
    assert "searchParams.set(\"name\"" not in CERT and "?name=" not in CERT, "your name never goes in a URL"
    # the date and the ID wait for the end: the locked view saves neither
    assert "dateKey" not in LOCKED and "setItem(t.dateKey" in PAPER


def test_the_earned_path_is_unchanged():
    assert "if (earned(t)) paper(t); else locked(t);" in CERT
    assert "Your name, as it should appear" in PAPER and 'id="ct-print"' in PAPER and 'id="ct-share"' in PAPER
    assert '<article class="ct-paper ${t.cls}">' in PAPER and 'class="ct-seal"' in PAPER and "ct-ghost" not in PAPER
    assert '<ul class="ct-chips" aria-label="Skills">' in PAPER and "<small>Certificate ID</small>${esc(id(name))}" in PAPER
    assert ".ct-form, .ct-note, .ct-head, .ct-tiers, .ct-up" in CERT.split("@media print", 1)[1]


def test_the_blank_name_line_takes_you_to_the_field_and_nothing_prints_without_a_name():
    # The name line on the paper looks like where you write. A click there focuses the field above, in both views,
    # and an empty one reads "Your name" in faint italics, not a bare line.
    assert "data-to-name" in LOCKED and 'box.querySelector("#ct-name").focus()' in LOCKED
    assert "data-to-name" in PAPER and '${esc(name) || "Your name"}' in PAPER and '" empty"' in PAPER
    assert 'placeholder="Type your name"' in PAPER and 'placeholder="Type your name"' in LOCKED
    assert ".ct-paper .ct-name.empty {" in CERT and ".ct-paper .ct-name[data-to-name] { cursor: text; }" in CERT
    # Print and Share check for a name first: a status line says what to do, and the field gets the focus.
    assert 'class="ct-need" role="status" hidden' in PAPER
    assert 'if (named()) window.print();' in PAPER and "if (!named()) return;" in PAPER
    assert "prefers-reduced-motion: reduce" in PAPER, "the scroll to the field jumps when you've asked for less motion"


def test_the_paper_is_for_whoever_sees_it_posted_and_the_course_signs_it():
    # no game score (level, XP, stress tests) and no demo store: those read as a fail, or as someone else's brand
    for gone in ("lv.xp", "Level ${lv.n}", "stress tests", "/api/progress", "Copper Pot"):
        assert gone not in CERT.split("<script>", 1)[1], gone
    assert CERT.count("<p>This certifies that</p>") == 2 and CERT.count('<span class="nw">Agent Classroom</span><span class="ct-kdot"> · </span><span class="nw">Certificate of completion</span>') == 2
    assert CERT.count('<b>Capstone project</b> · ${esc(t.cap)}') == 2, "Penny is one capstone line, locked or earned"
    assert "window.face" not in CERT, "no coach's face on the paper: the course signs it"
    assert CERT.count("<b>Agent Classroom</b><small>Issued by the course</small>") == 2
