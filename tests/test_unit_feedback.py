"""The unit end screen: How was this unit? (a face, chips for that face, a line), no Worth another look box, a confetti
shower for the big moments only, and a ✓ on Fix mistakes once every mistake is fixed (UAT rows 374 to 377,
scripts/uat/unit_feedback.py checks them in a browser).
"""
import json
import re
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from workshop import feedback, learn

ROOT = Path(__file__).resolve().parent.parent
ENGINE = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
XP = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
CERT = (ROOT / "web" / "certificate.html").read_text(encoding="utf-8")


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(feedback, "FILE", tmp_path / "feedback.json")
    return TestClient(server.app)


def post(c, **body):
    return c.post("/api/learn/feedback", json={"unit": "prompt", "face": 3, **body})


def test_a_face_alone_is_an_answer(client):
    r = post(client)
    assert r.status_code == 200 and r.json()["face"] == 3 and r.json()["chips"] == [] and r.json()["text"] == ""
    saved = json.loads(feedback.FILE.read_text(encoding="utf-8"))
    assert saved["prompt"]["face"] == 3 and saved["prompt"]["at"]


def test_the_latest_answer_wins_and_chips_keep_the_card_order(client):
    post(client, face=3, chips=["Clear"])
    r = post(client, face=1, chips=["Too long", "Confusing", "Too long"], text="  Lesson 3\n  lost me  ")
    assert r.json()["chips"] == ["Confusing", "Too long"] and r.json()["text"] == "Lesson 3 lost me"
    assert list(json.loads(feedback.FILE.read_text(encoding="utf-8"))) == ["prompt"]


def test_chips_belong_to_their_face(client):
    # A happy face says what worked; the other two what got in the way.
    assert post(client, face=3, chips=["Too long"]).status_code == 400
    assert post(client, face=2, chips=["Clear"]).status_code == 400
    assert post(client, face=2, chips=["A typo or bug"]).status_code == 200


@pytest.mark.parametrize("body", [{"unit": "nope"}, {"face": 0}, {"face": 4}, {"unit": "agent"}])
def test_a_bad_answer_is_refused(client, body):
    # Unit 7 is the Agent page, which has no end screen.
    assert post(client, **body).status_code == 400
    assert not feedback.FILE.exists()


def test_text_is_capped(client):
    assert len(post(client, text="x" * 900).json()["text"]) == feedback.MAX_TEXT
    assert post(client, text="x" * 2001).status_code == 422


def test_the_chip_sets():
    assert feedback.GOOD == ["Clear", "The Try it", "The quick checks", "Ask Kai", "Right pace"]
    assert feedback.BAD == ["Confusing", "Too long", "Too basic", "Too hard", "Try it didn't work", "A typo or bug"]
    assert feedback.PROMPTS == {"good": "What worked? Pick any.", "bad": "What got in the way? Pick any."}


def test_the_feedback_page_lists_answers_escaped(client):
    assert "No answers yet" in client.get("/feedback").text
    post(client, unit="tools", face=1, chips=["Too hard"], text="<script>alert(1)</script>")
    post(client, unit="prompt", face=3, chips=["Clear"])
    page = client.get("/feedback").text
    assert "<script>alert(1)</script>" not in page and "&lt;script&gt;" in page
    assert page.index("Unit 1 · LLM") < page.index("Unit 4 · ")  # course order
    assert "❤️ 1 · Loved it" in page and "👎 1 · Not really" in page and "👌 0 · It was OK" in page
    assert client.get("/api/learn/feedback").json()["units"][0]["unit"] == "prompt"


def test_the_lesson_page_gets_the_chips_and_learn_doesnt_link_the_owners_page(client):
    assert 'href="/feedback"' not in client.get("/units").text  # opened by its address (the owner, 2026-12-13)
    page = client.get("/learn/prompt").text
    sets = json.loads(re.search(r"window\.UNIT_FEEDBACK = (\{.*?\});</script>", page).group(1))
    assert sets["good"] == feedback.GOOD and sets["bad"] == feedback.BAD and sets["faces"]["2"] == "It was OK"
    assert sets["emoji"] == {"1": "👎", "2": "👌", "3": "❤️"}


@pytest.mark.private
def test_one_list_of_emoji_for_the_card_the_page_and_course_next():
    """A learner picked 👎 👌 ❤️ over the faces 😕 😐 😄 (a red heart for Loved it). They live in workshop/feedback.py;
    lesson.js takes them from the page, and course_next.py spells the same ones."""
    assert feedback.EMOJI == {1: "👎", 2: "👌", 3: "❤️"}
    assert "const FACE = FB.emoji;" in ENGINE
    # COURSE_SOP.md (section 2 and the Review log's "Feedback 👌 Too long") and UAT row 374 spell the faces too.
    for path in ("web/learn/lesson.js", "COURSE_SOP.md", "UAT.md", "scripts/course_next.py", "scripts/uat/unit_feedback.py"):
        text = (ROOT / path).read_text(encoding="utf-8")
        assert not any(old in text for old in ("😕", "😐", "😄")), path
    sys.path.insert(0, str(ROOT / "scripts"))
    import course_next
    assert course_next.FACES == {n: f"{feedback.EMOJI[n]} {feedback.FACES[n]}" for n in (1, 2, 3)}


def test_the_store_is_never_committed():
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "data/feedback.json" in ignored and "data/feedback.tmp" in ignored


def test_the_card_sits_under_the_way_on():
    end = ENGINE[ENGINE.index("function endHtml()"):ENGINE.index("function checkWork(")]
    assert end.index("du-next") < end.index("${feedbackHtml()}") < end.index("du-output")
    assert end.index("du-plan") < end.index("${feedbackHtml()}")  # a miss: after the lessons to read again
    card = ENGINE[ENGINE.index("function feedbackHtml()"):ENGINE.index("function fbPost(")]
    for words in ("How was this unit?", "data-fb-face", "data-fb-chip", "data-fb-send", "data-fb-change", "Thanks!"):
        assert words in card
    assert '"Which lesson, and what happened?" : "Anything else? (optional)"' in ENGINE
    assert 'if (b.closest("section.du-fb")) return fbAct(b);' in ENGINE  # not the answer bar's div.du-fb (row 386)
    assert "fbPost(next)" in ENGINE  # a face saves at once


def test_worth_another_look_is_gone_and_each_final_miss_names_its_lesson():
    assert "du-review" not in ENGINE and "Worth another look" not in ENGINE and ".du-review" not in CSS
    review = ENGINE[ENGINE.index("function reviewHtml()"):ENGINE.index("// Where \"Continue\" goes")]
    assert "r.at < 0 && lessonFor(r.q) >= 0" in review and "Read ${esc(bare(" in review


def test_fix_mistakes_wears_a_tick_once_every_mistake_is_fixed():
    pill = ENGINE[ENGINE.index('<li class="fix '):ENGINE.index('<li class="quiz ')]
    assert 'kind(at) !== "fix" && fixed() === F ? "✓" : window.icon("retry")' in pill
    assert ".du-steps li.fix.done:not(.on) button { color: #0f766e;" in CSS  # teal, like a done lesson


def test_the_shower_is_for_big_moments_only():
    rain = XP[XP.index("function rain(into)"):XP.index("function levelUp(")]
    assert "if (calm() ||" in rain  # never with reduce motion
    assert "length: 160" in rain and "LIFE = 3000" in rain and "Math.min(window.devicePixelRatio || 1, 2)" in rain
    assert "localStorage.getItem(k)) return false" in rain  # once each
    assert ".du-rain { position: fixed; inset: 0;" in CSS and "pointer-events: none" in CSS[CSS.index(".du-rain {"):][:200]
    assert ".lvup > .du-rain { z-index: 0; }" in CSS and ".lvup-card { position: relative; z-index: 1;" in CSS
    assert "rainOnce(`lv.${up.n}`, box)" in XP
    assert "if (won && quizGot() === Q) window.XP.rainOnce?.(`perfect.${L.id}`)" in ENGINE
    assert "window.XP?.rainOnce?.(`cert.${t.key}`)" in CERT
    # A plain pass keeps the small burst by the trophy, and nothing else rains.
    assert ENGINE.count("rainOnce") == 1 and "burst(trophy, 36)" in ENGINE


def test_every_unit_with_an_end_screen_takes_feedback():
    assert {k for k, _ in learn.UNITS} == {k for k, _ in learn.UNITS if (ROOT / "web" / "learn" / f"{k}.html").exists()}


@pytest.mark.skipif(not hasattr(time, "tzset"), reason="Windows can't switch the clock's time zone mid-run (no time.tzset)")
def test_the_page_dates_an_answer_on_this_laptops_clock(monkeypatch):
    monkeypatch.setenv("TZ", "America/Los_Angeles")
    import time
    time.tzset()
    try:
        assert server._local_day("2026-12-03T02:30:00+00:00") == "2026-12-02"  # 6:30 pm the evening before
        assert server._local_day("bad") == "bad"
    finally:
        monkeypatch.delenv("TZ"); time.tzset()


# ---- What do you do? on Unit 0's end card ----------------------------------------------------------------------

def role(c, **body):
    return c.post("/api/learn/role", json=body)


def test_the_roles_are_one_list_and_live_beside_the_units():
    assert feedback.ROLES == ["Developer", "FDE", "Architect", "Presales", "Product manager", "UX designer",
                              "Researcher", "Customer support", "Marketing", "Founder or owner", "Student",
                              "Something else"]  # the owner's list and order, by kind, 2026-12-17
    assert feedback.OTHER == feedback.ROLES[-1] and len(feedback.ROLES) % 3 == 0  # an even grid, three to a row
    assert set(feedback.SPELLED) <= set(feedback.ROLES) and feedback.SPELLED["FDE"] == "Forward deployed engineer"
    units = dict(learn.UNITS)
    assert feedback.ROLE_UNIT in units and feedback.ROLE_KEY not in units  # its key can't be taken for a unit's


def test_a_pick_is_kept_and_the_latest_wins(client):
    assert role(client, role="Developer").json()["role"] == "Developer"
    r = role(client, role="Student", text="ignored")
    assert r.status_code == 200 and r.json()["text"] == ""  # words only go with Something else
    saved = json.loads(feedback.FILE.read_text(encoding="utf-8"))
    assert saved["role"]["role"] == "Student" and saved["role"]["at"]
    assert feedback.roles()["count"]["Student"] == 1 and sum(feedback.roles()["count"].values()) == 1
    assert feedback.rows() == []  # a role isn't a unit's answer


@pytest.mark.parametrize("body", [{"role": "CEO"}, {"role": ""}, {"role": "developer"}])
def test_a_role_off_the_list_is_refused(client, body):
    assert role(client, **body).status_code == 400 and not feedback.FILE.exists()


def test_something_elses_words_are_masked_then_cut_to_size(client):
    said = role(client, role="Something else", text="Ops lead, write me at sam.lee@example.com").json()["text"]
    assert "@" not in said and "[EMAIL]" in said and len(said) <= feedback.ROLE_TEXT
    said = role(client, role="Something else", text="Call 415-555-0134 ok").json()["text"]
    assert "555" not in said and "[PHONE]" in said
    # a long email is masked whole before the cut, so no piece of it is kept
    said = role(client, role="Something else", text="x" * 30 + " someone.long@example.org").json()["text"]
    assert "someone" not in said and len(said) <= feedback.ROLE_TEXT
    assert role(client, role="Something else", text="y" * 201).status_code == 422


def test_unit_0s_page_alone_gets_the_roles(client):
    def sets(unit):
        page = client.get(f"/learn/{unit}").text
        return json.loads(re.search(r"window\.UNIT_FEEDBACK = (\{.*?\});</script>", page).group(1))
    plan = sets(feedback.ROLE_UNIT)
    assert plan["roles"] == feedback.ROLES and plan["other"] == "Something else" and plan["roleMax"] == feedback.ROLE_TEXT
    assert plan["roleSay"] == {"FDE": "Forward deployed engineer"}
    other = sets("prompt")
    assert other["roles"] == [] and other["roleSay"] == {}


def test_the_feedback_page_counts_the_roles_escaped(client):
    assert "What they do" not in client.get("/feedback").text  # nothing said yet: no empty block
    role(client, role="Something else", text="<b>Ops</b>")
    page = client.get("/feedback").text
    assert "What they do" in page and "Something else · 1" in page and "Developer · 0" in page
    assert "<b>Ops</b>" not in page and "&lt;b&gt;Ops&lt;/b&gt;" in page
    assert client.get("/api/learn/feedback").json()["roles"]["other"] == ["<b>Ops</b>"]


def test_the_card_draws_the_grid_and_its_box():
    assert "function whoHtml()" in ENGINE and "${whoHtml()}</section>" in ENGINE  # in the open card and the folded one
    assert 'maxlength="${FB.roleMax || 40}"' in ENGINE and '"/api/learn/role"' in ENGINE
    assert re.search(r"\.du-who-grid \{[^}]*grid-template-columns: repeat\(3, minmax\(0, 1fr\)\)", CSS)
    assert 'title="${esc(SAY[r])}" aria-label="${esc(SAY[r])}"' in ENGINE  # FDE says its full name on hover and aloud
    assert "ROLES.includes(w.role) ? w : {}" in ENGINE  # a pick from the older list reads as none
    assert re.search(r"\.du-who-grid button \{[^}]*min-height: 44px", CSS)
    assert re.search(r"\.du-who-other input \{[^}]*font-size: 16px", CSS)  # 16 px or more: iOS doesn't zoom in on it


def test_every_role_has_its_own_line_icon_and_a_pick_shows_a_check():
    """Line icons in the home page's hand, not emoji (the owner, 2026-12-17): one per tile, each its own, hidden from a
    screen reader, in the muted text color; a picked tile draws the check in its icon's place, so nothing grows."""
    block = ENGINE[ENGINE.index("const WHO_ICON = {"):ENGINE.index("}, WHO_CHECK")]
    icons = dict(re.findall(r'^\s*"([^"]+)": \'(<[^\']+>)\',$', block, re.M))
    assert list(icons) == feedback.ROLES  # the same names, in the same order: a renamed tile needs its icon
    assert len(set(icons.values())) == len(icons)  # no two tiles share a picture
    assert "WHO_CHECK = '<path d=\"m5 12 4 4L19 6\"/>'" in ENGINE  # the home page's i-check
    assert '<svg class="du-who-ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' in ENGINE
    assert "${whoIco(w.role === r ? WHO_CHECK : WHO_ICON[r])}<span>${esc(r)}</span>" in ENGINE  # the icon first
    assert re.search(r"\.du-who-ico \{[^}]*stroke: currentColor;[^}]*color: var\(--muted\)", CSS)
    assert '.du-who-grid button[aria-pressed="true"] .du-who-ico { color: inherit; }' in CSS
    assert '.du-who-grid button[aria-pressed="true"]::before' not in CSS  # the check is the icon now, not a second mark


def test_the_grid_stays_even_on_a_phone():
    """A two-line label on a phone made its row taller than the rest, and a tapped tile kept its hover line
    (UAT row 714)."""
    assert re.search(r"\.du-who-grid \{[^}]*grid-auto-rows: 1fr", CSS)
    assert "@media (hover: hover) { .du-who-grid button:hover" in CSS
    assert not re.search(r"^\.du-who-grid button:hover", CSS, re.M)


def test_no_name_runs_into_its_tiles_edge_on_a_phone():
    """With an icon in front, Researcher ran 10 px into its tile's padding on a phone (390) and every tile did on a
    narrower one (UAT row 714): the grid's own width picks a smaller label, then the icon over the name."""
    assert re.search(r"\.du-who-grid \{[^}]*container-type: inline-size", CSS)
    assert "@container (max-width: 352px) { .du-who-grid button { gap: 4px; padding: 6px 4px; font-size: 12.5px; }" in CSS
    assert "@container (max-width: 317px) { .du-who-grid button { flex-direction: column;" in CSS
