"""Kai, inside the lesson (web/learn/ask.js): select words and ask (A), ask about a trace's step (E), and words Kai
can explain (F). The Agent page (Unit 7) gets the selection pill alone. The browser half is scripts/uat/kai_here.py (UAT rows 391 to 393); these hold the rules.

What a student asks about goes to Kai as context with the question, as a code peek's code does, so Kai's prompt
(workshop/kai.md) doesn't change and needs no new benchmark.
"""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server

ROOT = Path(__file__).resolve().parent.parent
ASK = (ROOT / "web" / "learn" / "ask.js").read_text(encoding="utf-8")
KAI = (ROOT / "web" / "kai.js").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def client():
    return TestClient(server.app)


def terms(html):
    return json.loads(re.search(r"window\.UNIT_TERMS = (\[.*?\]);</script>", html).group(1).replace("<\\/", "</"))


def test_a_unit_page_and_the_agent_page_load_it_and_no_other_page_does(client):
    html = client.get("/learn/memory").text
    assert re.search(r'<script src="/static/learn/ask\.js[^"]*" defer>', html) and "window.UNIT_TERMS = " in html
    assert re.search(r'<script src="/static/learn/ask\.js[^"]*" defer>', client.get("/agent").text), "Unit 7, the Agent page"
    for path in ("/traces", "/units", "/shop"):
        assert "learn/ask.js" not in client.get(path).text, path
    assert 'if (!document.body.classList.contains("learn") && !AGENT) return;' in ASK, "the course's lessons and the Agent page only"
    # The Agent page: the pill over its parts (.ag-main, not the test bench), never its final check, and nothing else.
    assert 'document.querySelector(AGENT ? ".ag-main" : ".du-card")' in ASK and "#quiz" in re.search(r'const NOT = "([^"]+)"', ASK).group(1)
    assert "if (AGENT) return;" in ASK


def test_terms_are_words_already_met_and_never_plain_ones(client):
    """F: a unit's page gets the glossary words from it and the units before it, and only words its lessons use."""
    units = [u[1] for u in server._units()]
    for slug in ("memory", "trace", "vectors"):
        here = units.index(f"/learn/{slug}")
        page = (ROOT / "web" / "learn" / f"{slug}.html").read_text(encoding="utf-8").lower()
        got = terms(client.get(f"/learn/{slug}").text)
        assert got, slug
        for t in got:
            assert (t["n"] is None or t["n"] <= here) and t["now"] == (t["n"] == here), (slug, t)
            assert t["word"].lower() not in server.PLAIN_WORDS and t["word"].lower() in page, (slug, t["word"])
            assert 20 < len(t["meaning"]) <= 240, (slug, t["word"], t["meaning"])
    assert all(t["now"] or t["n"] is None for t in terms(client.get("/learn/plan").text))
    # A setup and code word (git, JSON, server) has no unit: every unit's page can dot it (launch#gate's Try it says git).
    assert any(t["word"] == "Git" and t["n"] is None and not t["now"] for t in terms(client.get("/learn/launch").text))
    assert {"agent", "tool", "prompt", "llm", "loop"} <= server.PLAIN_WORDS


def test_token_and_trace_are_dotted_but_take_no_rarer_words_slot(client):
    """The jargon pass (2026-12-17): token and trace were plain words, so no lesson explained them on a tap. Now they're
    dotted from their unit on (1 and 8), marked often, and ask.js dots them only where a rarer word leaves room: dotting
    them first took Span off the lesson about spans (COURSE_SOP C13)."""
    assert {"token", "trace"} <= server.OFTEN_WORDS and not server.OFTEN_WORDS & server.PLAIN_WORDS
    got = {t["word"]: t for t in terms(client.get("/learn/observe").text)}
    assert got["Trace"]["often"] and got["Token"]["often"] and not got["Span"]["often"]
    loop = (ROOT / "web" / "learn" / "loop.html").read_text(encoding="utf-8")
    assert " trace" in loop and "Trace" not in {t["word"] for t in terms(client.get("/learn/loop").text)}  # Unit 8's word
    assert "const KINDS = [(t) => !t.often, (t) => t.often];" in ASK and ASK.count("for (const kind of KINDS)") == 2


def test_the_read_dots_only_an_earlier_units_words_and_three_at_most():
    """The Read comes before the Try it: a word this unit teaches would give the lesson away there. The Try it is dotted
    too (a sort card says git), three words at most of its own, and again each time it redraws."""
    assert "MOST = 3" in ASK and 'const TRY = \'[data-blk="Try it"]\';' in ASK
    assert "left -= mark(read, (t) => taught(t) && kind(t), used, left)" in ASK and "mark(t, (w) => taught(w) && kind(w), used, MOST - had)" in ASK
    assert "left -= mark(note, kind, used, left)" in ASK, "the Takeaway may dot this unit's words, in what the Read left"
    assert "for (const t of tries) if (have < MOST)" in ASK, "a redrawn Try it is dotted again"
    assert "A setup and code word" in ASK and "w.length > 1" in ASK, "API, CRM, SDK match only in capitals"
    for skip in (".ls-say", ".ls-chat", "[tabindex]:not([tabindex='-1'])"):
        assert skip in ASK.split("SKIP = ")[1].split(";")[0], skip
    for skip in ("a", "code", "pre", "button", "h2", ".ls-from", "blockquote", ".ls-quoted"):  # a quoted chunk is the guide's words
        assert skip in [x.strip() for x in re.search(r'SKIP = "([^"]+)"', ASK).group(1).split(",")], skip


def test_a_sentence_is_cut_at_a_sentence_end():
    text = "A chunk is a short piece of an article. Penny searches chunks, not whole pages. " * 6
    out = server._sentences(text, 200)
    assert out.endswith(".") and len(out) <= 200 and out.count(".") >= 2


def test_nothing_in_a_check_and_a_step_gets_kais_face_alone():
    """A: no pill over the quick check, the foot or a button (a learner chose to keep checks out, 2026-12-03). E: the
    open step gets Kai's round face, named for what it does; a reply gets no button (select its words instead)."""
    for sel in (".du-check", ".du-foot", "button", "input, textarea"):
        assert sel in re.search(r'const NOT = "([^"]+)"', ASK).group(1), sel
    assert 'class="ka-ask ka-round" data-ka-on="span" aria-label="Ask Kai about this step"' in ASK
    assert "Ask Kai about this reply" not in ASK and 'data-ka-on="reply"' not in ASK and "JUDGED" not in ASK
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".du-card .wf:has(.wf-row.open) .wf-row { padding-right: 40px; }" in css, "a gutter, so no bar or time runs under it"
    assert "position: absolute; right: 6px;" in css[css.index(".ka-ask.ka-round {"):][:300], "no line of its own"
    assert "row.offsetTop + (row.offsetHeight - b.offsetHeight) / 2" in ASK and "new ResizeObserver(" in ASK, "centered on the open row"


def test_kai_takes_a_quote_and_context():
    """window.Kai.ask(text, {quote, context}) sends the context with the question and shows the quote over it;
    Kai.quote(words) puts the words over the box for a question you type. The chat never shows the context."""
    assert "quote: (words, opts = {}) =>" in KAI and 'opts.quote || ""' in KAI
    assert 'content: e.context ? `${e.text}\\n\\n${e.context}` : e.text' in KAI
    assert '<blockquote class="kai-quote">${esc(e.quote)}</blockquote>' in KAI
    assert "window.Kai?.quote(words, { context })" in ASK
    # A quote over an empty box still sends: it asks what the words mean (the send button used to do nothing).
    assert "if (!text && !attached && quoted) text = ABOUT;" in KAI and 'const ABOUT = "What does this mean?";' in KAI
    for q in ("Explain this more simply.", "Give me an example of this.", "What happened in this step, and why does it matter?",
              "and how does it fit this lesson?"):
        assert q in ASK, q


def test_kais_prompt_is_unchanged_by_this():
    """The asks are context, not prompt: kai.md still names no unit and says nothing of quotes."""
    kai_md = (ROOT / "workshop" / "kai.md").read_text(encoding="utf-8")
    assert "selected these words" not in kai_md and "ask.js" not in kai_md


def test_bugs_the_uat_found_stay_fixed():
    """UAT rows 391 to 393 caught these. The pill ran off the card over the side nav; the popover said "Chunk", the
    glossary's spelling, where the page says "chunk"; and a triple-click on a whole line (a Takeaway's last bullet, a Try
    it's line, Penny's reply) showed no pill, since its range ends at the start of what comes next (the check, a button),
    so the pill now judges the first and last text the selection holds."""
    assert "const card = root().getBoundingClientRect();" in ASK and "Math.max(8, card.left + 12)" in ASK
    assert "${esc(btn.textContent)}" in ASK and "word = plain(popFor.textContent)" in ASK
    assert "const [a, b] = ends(r);" in ASK and "if (!n.textContent.slice(from, to).trim()) continue;" in ASK
    assert "previousElementSibling;\n    while" not in ASK
