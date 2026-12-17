"""Two certificates, like a course with levels: Basic for Units 0 to 15, Advanced for all 25 (adding the nine Grow
units: Penny's code, Tests and CI, Deploy, APIs and MCP, Voice, Vector search, Skills,
Observability and Beyond one agent). The page is web/certificate.html; no browser here, so these read the code. UAT.md rows 37
and 89 walk through it by hand.
Run: uv run pytest -q tests/test_certificates.py
"""
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server
from workshop import learn

ROOT = Path(__file__).resolve().parents[1]
CERT = (ROOT / "web" / "certificate.html").read_text(encoding="utf-8")
LESSON = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
XP = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")


def test_basic_is_units_0_to_15_and_advanced_adds_the_grow_units():
    units = server._units()
    grow = [n for n, (g, _, _) in enumerate(units) if g == "grow"]
    assert grow == list(range(16, 25)) and {h.rsplit("/", 1)[-1] for _, h, _ in units[16:]} == learn.OPTIONAL
    assert "units: core," in CERT and "units: all," in CERT  # Basic: the sidebar's units less data-optional; Advanced: every one


def test_each_level_has_its_own_seal_date_and_id():
    basic = CERT.split("basic: {", 1)[1].split("advanced: {", 1)[0]
    adv = CERT.split("advanced: {", 1)[1].split("};", 1)[0]
    # Basic keeps the date key and ID it always had, so a certificate already earned doesn't change.
    assert 'dateKey: "learn.cert.date"' in basic and 'pre: "AW"' in basic and 'salt: ""' in basic
    assert 'dateKey: "learn.cert.adv.date"' in adv and 'pre: "AWA"' in adv and 'salt: "|advanced"' in adv
    assert 'seal: "cap"' in basic and 'seal: "trophy"' in adv
    assert ".ct-paper.basic {" in CERT, "Basic has its own colors"


def test_the_page_shows_both_levels_and_opens_on_one():
    assert 'role="tablist"' in CERT and 'role="tab"' in CERT and "aria-selected" in CERT
    assert 'get("tier")' in CERT and 'searchParams.set("tier"' in CERT, "?tier=advanced opens on Advanced, and picking one updates it"
    assert 'earned(TIERS.advanced) ? "advanced" : "basic"' in CERT, "with no ?tier, the highest you've earned"
    assert "ct-tiers" in CERT.split("@media print", 1)[1], "the cards don't print"
    assert "optional" not in re.sub(r"<!--.*?-->", "", CERT, flags=re.S).replace("data-optional", "").replace("l.optional", "").replace("optional:", ""), \
        "the page says Advanced, not optional"


def test_the_bosses_stay_off_the_paper():
    # they're a game score: the progress page shows them, the certificate never needs them
    assert "boss" not in CERT.split("<script>", 1)[1]


def test_the_end_of_a_unit_and_the_continue_card_know_both_levels():
    assert "basicDone()" in LESSON and "advancedDone()" in LESSON and "allDone" not in LESSON
    assert 'href="/certificate?tier=advanced"' in LESSON and "get your Basic certificate" in LESSON
    nxt = XP.split("function next()", 1)[1].split("function cont()", 1)[0]
    assert "Get your Basic certificate" in nxt and "Get your Advanced certificate" in nxt
    assert 'localStorage.getItem("learn.cert.date")' in nxt and "Advanced · Next up" in nxt, "after Basic, Continue goes on to Unit 16"
    last = (ROOT / "web" / "learn" / "beyond.html").read_text(encoding="utf-8")
    assert 'next: { href: "/certificate?tier=advanced"' in last, "the last unit leads to Advanced"
    observe = (ROOT / "web" / "learn" / "observe.html").read_text(encoding="utf-8")
    assert 'next: { href: "/learn/beyond"' in observe, "Observability leads on to Beyond one agent"
    skills = (ROOT / "web" / "learn" / "skills.html").read_text(encoding="utf-8")
    assert 'next: { href: "/learn/observe"' in skills, "Skills leads on to Observability"
    voice = (ROOT / "web" / "learn" / "voice.html").read_text(encoding="utf-8")
    assert 'next: { href: "/learn/vectors"' in voice, "Voice leads on to Vector search"
    vectors = (ROOT / "web" / "learn" / "vectors.html").read_text(encoding="utf-8")
    assert 'next: { href: "/learn/skills"' in vectors, "Vector search leads on to Skills"


def test_the_sidebar_tags_the_grow_units_advanced():
    # One tag on their heading, not one on each unit: three in a row said the same thing and made two titles wrap.
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert '.side nav h2:has(+ a[data-optional])::after { content: "Advanced";' in css
    assert "a[data-optional]::after" not in css
    page = TestClient(server.app).get("/certificate").text
    assert page.count(" data-optional") == 9 and "Your certificates" in page
