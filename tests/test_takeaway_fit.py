"""Every lesson's Takeaway is quick to read: a bold idea, then up to three short bullets.

The idea is the one line to remember; the note under it is up to three bullets (top-level <li>s, which
web/learn/lesson.js turns into one list): what the Try it showed, why it holds, where it applies. A figure or table
that teaches may sit with them. At most one link to another lesson, so the Takeaway points one way. On a laptop the
idea keeps to two lines and the bullets to three: UAT row 353 (scripts/uat/takeaways_fit.py) measures that in a browser.
Run: uv run pytest -q tests/test_takeaway_fit.py
"""
import re

from test_lesson_content import FILES, field, steps

FIG = r"<(figure|table|div|ol)\b[\s\S]*?</\1>"  # a figure, a table, a flow or a list that teaches, kept whole


def plain(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>|\$\{(?:[^{}]|\{[^{}]*\})*\}", " ", s or "")).strip()


def note_of(st):
    raw = (field(st, "note") or "").strip().rstrip(",").strip()
    return raw[1:-1].strip() if raw[:1] in "`\"" else raw


def every():
    for path in FILES:
        for sid, st in steps(path):
            yield f"{path.stem}#{sid}", st


def test_every_note_is_bullets():
    bad = []
    for where, st in every():
        note = note_of(st)
        if not note:
            continue
        rest = re.sub(FIG, "", note)
        items = re.findall(r"<li>[\s\S]*?</li>", rest)
        loose = plain(re.sub(r"<li>[\s\S]*?</li>", "", rest))
        if not items or len(items) > 3 or loose:
            bad.append(f"{where}: {len(items)} bullets{', and loose words: ' + loose[:60] if loose else ''}")
    assert not bad, "A note is 1 to 3 bullets, <li>…</li>, nothing loose between them:\n" + "\n".join(bad)


def test_an_idea_is_short_and_a_bullet_is_one_thought():
    bad = []
    for where, st in every():
        idea = plain(field(st, "idea"))
        if len(idea.split()) > 24:
            bad.append(f"{where}: the idea is {len(idea.split())} words")
        for li in re.findall(r"<li>([\s\S]*?)</li>", re.sub(FIG, "", note_of(st))):
            if len(plain(li).split()) > 32:
                bad.append(f"{where}: a bullet is {len(plain(li).split())} words")
    assert not bad, "An idea is 24 words or fewer, a bullet 32 or fewer:\n" + "\n".join(bad)


def test_a_takeaway_links_at_most_once():
    bad = []
    for where, st in every():
        both = f"{field(st, 'idea') or ''} {note_of(st)}"
        # ${link(…)}, an <a>, or a bare "Unit 6", which lesson.js linked() turns into a link too
        n = len(re.findall(r"\$\{link\(", both)) + len(re.findall(r"<a\b", both)) + len(re.findall(r"\bUnit \d+\b", plain(both)))
        if n > 1:
            bad.append(f"{where}: {n} links")
    assert not bad, "A Takeaway points one way, with at most one link:\n" + "\n".join(bad)


def test_the_guard_sees_every_lesson():
    assert sum(1 for _ in every()) >= 100


def test_the_figures_that_teach_stay():
    """Two Takeaways keep a figure the words can't replace: the RAG stages in order, and where each of a cart's two
    guards sits. The models side by side moved into prove#model's Try it, with your run as a row. A flow that only
    redraws its idea (knowledge#tool) stays out."""
    notes = {where: note_of(st) for where, st in every()}
    assert "${flow(RAG)}" in notes["knowledge#unread"]
    assert "${flow([" in notes["tools#changes"] and "check_<wbr>cart_<wbr>item()" in notes["tools#changes"]
    assert "<table" not in notes["prove#model"]
    assert "flow(" not in notes["knowledge#tool"]
    for where in ("knowledge#unread", "tools#changes"):  # after the bullets, so the words come first
        assert notes[where].index("<li>") < notes[where].index("${flow("), where
