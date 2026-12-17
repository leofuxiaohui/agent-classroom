"""The Glossary page (/glossary): GLOSSARY.md's table, searchable, each word linked to the unit that teaches it.
The page reads the doc, so the two can't drift; these check the parse, the links and the wiring.
Run: uv run pytest -q tests/test_glossary.py
"""
import re
from pathlib import Path

from fastapi.testclient import TestClient

import server

ROOT = Path(__file__).resolve().parents[1]
DOC = (ROOT / "GLOSSARY.md").read_text(encoding="utf-8")
PAGE = (ROOT / "web" / "glossary.html").read_text(encoding="utf-8")


def test_every_row_of_the_doc_is_a_word_on_the_page():
    rows = [l for l in DOC.splitlines() if l.startswith("| **")]
    words = server._glossary()
    assert len(words) == len(rows) >= 100
    assert len({w["id"] for w in words}) == len(words), "two words share an id, so a #link would be ambiguous"


def test_every_unit_named_is_a_real_unit_and_leaves_the_sentence():
    units = server._units()
    for w in server._glossary():
        if w["unit"]:
            n = w["unit"]["n"]
            assert w["unit"]["href"] == units[n][1] and w["unit"]["name"] == units[n][2]
            assert f"(Unit {n})" not in w["meaning"], f"{w['word']}: the chip says the unit, the sentence needn't"
    taught = {w["unit"]["n"] for w in server._glossary() if w["unit"]}
    assert taught >= set(range(1, 16)) - {7}, "every core unit teaches at least one word (Unit 7 is the Agent page)"


def test_the_doc_points_at_units_not_days():
    assert not re.search(r"\(Day \d", DOC), "the course is in units now"


def test_meanings_are_html_without_markdown_left_over():
    for w in server._glossary():
        assert "`" not in w["meaning"] and "**" not in w["meaning"], w["word"]
        assert "localhost:8800" not in w["meaning"], "a page on the site is a relative link"


def test_the_page_is_in_the_sidebar_and_serves():
    you = dict(server.NAV)["You"]
    assert ("/glossary", "Glossary") in you
    r = TestClient(server.app).get("/glossary")
    assert r.status_code == 200 and "window.GLOSS" in r.text and 'id="gl-q"' in r.text


def test_search_a_unit_and_ask_kai():
    assert 'searchParams.set("q"' in PAGE and 'searchParams.set("unit"' in PAGE, "a search is a link you can share"
    assert "Setup and code words" in PAGE
    assert "window.Kai?.ask(" in PAGE and 'getElementById("kai-open")' in PAGE
    assert 'part.startsWith("<") ? part' in PAGE, "the highlight never lands inside a tag"


# A word a student who doesn't code may not know. Each one the course uses has a glossary row, so a lesson dots it and
# a tap explains it (COURSE_SOP C13). A new term on a lesson goes here and gets its row in GLOSSARY.md.
JARGON = ["git", "commit", "json", "api", "sdk", "crm", "server", "endpoint", "environment variable", "script", "python",
          "regex", "ticket", "system prompt", "zero-shot", "a/b test", "unit test", "false positive", "false negative",
          "alert fatigue", "median", "dashboard", "resolution rate", "containment", "rag", "uptime", "streaming",
          "vector database", "embedding model", "decision model", "reranker", "metadata", "twilio", ".env",
          "idempotency key", "oauth", "structured output", "zero data retention", "otlp", "ci", "token", "trace"]


def test_every_term_the_course_uses_has_a_glossary_row_that_can_be_dotted():
    """The learner asked why git, on Unit 14's sort card, had no dotted line to tap (2026-12-06)."""
    text = " ".join(re.sub(r"<[^>]+>", " ", p.read_text(encoding="utf-8")) for p in (ROOT / "web" / "learn").glob("*.html"))
    rows = {w["word"].lower() for w in server._glossary()}
    used = [j for j in JARGON if re.search(rf"(?<![\w/.-]){re.escape(j)}(?:e?s)?(?![\w-])", text, re.I)]
    assert len(used) >= 25, used
    missing = [j for j in used if j not in rows]
    assert not missing, f"used on a lesson with no GLOSSARY.md row: {missing}"
    assert not [j for j in used if j in server.PLAIN_WORDS], "a term in PLAIN_WORDS is never dotted"
