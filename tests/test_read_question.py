"""Every lesson's Read ends on the question its Try it answers (COURSE_SOP.md D15), and opens on the problem (D33).

The last sentence of a Read is what the student carries into the Try it. An
instruction there repeats the Try it's own "do" line, a definition belongs
before the question, and a note such as "Notes are lost on reload." belongs in
the Try it. So the last paragraph of every Read ends with a "?".

Whether the question is a good one (it follows from the sentence before it, and
a yes/no only when either answer is plausible before the run) takes an eye: see
D15.
"""
import re
from pathlib import Path

LEARN = Path(__file__).resolve().parent.parent / "web" / "learn"
FILES = sorted(LEARN.glob("*.html"))
NEXT_KEY = r"(?=\n {8}(?:(?:body|lab|note|mount|idea|play|check|task|mins|builders):|//)|\Z)"  # a key, or a comment before one


def steps(path):
    text = path.read_text(encoding="utf-8")
    block = text[text.index("\n    steps: ["):text.index("\n    quiz: [")]
    out = []
    for s in re.split(r'\n {6}\{ id: "', block)[1:]:
        m = re.search(rf"\n {{8}}body:(.*?){NEXT_KEY}", s, re.S)
        out.append((s.split('"')[0], m.group(1) if m else ""))
    return out


def words(html):
    return re.sub(r"\s+", " ", re.sub(r"\$\{[^}]*\}", "Penny", re.sub(r"<[^>]+>", "", html))).strip()


def last_paragraph(body):
    ps = re.findall(r"<p\b[^>]*>(.*?)</p>", body, re.S)
    return words(ps[-1]) if ps else ""


def test_there_are_reads():
    assert sum(len(steps(f)) for f in FILES) > 100


def test_every_read_ends_on_a_question():
    bad = []
    for f in FILES:
        for sid, body in steps(f):
            last = last_paragraph(body)
            if not last.endswith("?"):
                bad.append(f"{f.stem}#{sid}: …{last[-90:]}")
    assert not bad, "These Reads don't end on a question (COURSE_SOP.md D15):\n" + "\n".join(bad)


POINTER = re.compile(r"(?:In |Back in )?(?:\$\{link\(|Unit \d|lesson \d)")
# Reads that still break D33: the course-wide Read review (2026-12-15) drafted a fix for each, and a blind reader
# kept the Before every time (the link back carried the scene, or the second question gave the Try it its job).
# A new draft that wins a blind read takes one off.
OPENS_ON_A_POINTER = {"knowledge#tool", "observe#spans", "skills#ctx", "skills#enforce"}
ASKS_TWO = {"guardrails#pairs", "skills#enforce", "watch#three"}


def first_words(body):
    """The Read's first sentence after its bridge (`.ls-from`), as written: a link is still `${link(`."""
    body = re.sub(r'<span class="ls-from"[^>]*>.*?</span>', "", body, flags=re.S)
    ps = re.findall(r"<p\b[^>]*>(.*?)</p>", body, re.S)
    return re.sub(r"^(?:<[^>]+>|\s)+", "", ps[0]) if ps else ""


def questions(html):
    """The questions a Read asks the student: one a customer asks inside quotes is part of the scene, and a "?" inside
    a link (/api/search?q=) asks nothing."""
    text = re.sub(r"“[^”]*”", "", words(re.sub(r"<code>.*?</code>", "", html, flags=re.S)))
    return len(re.findall(r"\?(?!\w)", text))


def test_every_read_opens_on_the_problem():
    """Unit 11's Fix or test? opened "Unit 10 turned one failure into an eval case" and lost a blind read to "Four
    failures are waiting for a fix. Unit 10 turned one..." (2026-12-15): the moment first, the link back as a clause."""
    bad = {f"{f.stem}#{sid}" for f in FILES for sid, body in steps(f) if POINTER.match(first_words(body))}
    assert not bad - OPENS_ON_A_POINTER, "These Reads open on a pointer to a lesson before, not the problem (COURSE_SOP.md D33):\n" + "\n".join(sorted(bad - OPENS_ON_A_POINTER))
    assert not OPENS_ON_A_POINTER - bad, f"Fixed: take {sorted(OPENS_ON_A_POINTER - bad)} off OPENS_ON_A_POINTER"


def test_a_read_asks_one_question():
    """Unit 1's Narrow the answer asked a second question after its first ("And can a few sample answers do more than
    rules?"); it moved to the Do line, where the student presses, and the Read won a blind read (2026-12-15)."""
    bad = {f"{f.stem}#{sid}" for f in FILES for sid, body in steps(f) if questions(body) > 1}
    assert not bad - ASKS_TWO, "These Reads ask more than one question (COURSE_SOP.md D33):\n" + "\n".join(sorted(bad - ASKS_TWO))
    assert not ASKS_TWO - bad, f"Fixed: take {sorted(ASKS_TWO - bad)} off ASKS_TWO"


def test_a_unit_opening_asks_two_questions_at_most():
    """Unit 11's POV asked three in a row (which rules code can check, who checks the rest, why trust them); it now
    says the stakes and asks two (COURSE_SOP.md D33)."""
    bad = []
    for f in FILES:
        m = re.search(r'\n {4}pov: *(["`])(.*?)\1,\n', f.read_text(encoding="utf-8"), re.S)
        assert m, f"{f.stem} has a pov"
        if questions(m.group(2)) > 2:
            bad.append(f"{f.stem}: {words(m.group(2))[:120]}")
    assert not bad, "These unit openings ask more than two questions (COURSE_SOP.md D33):\n" + "\n".join(bad)


def test_no_read_glosses_a_term_in_brackets():
    """A term that takes a clause to explain gets a sentence of its own (COURSE_SOP.md G14). Unit 11's Score the judge
    had "FAILs caught (of the fails, how many it flags)": a short gloss such as "CSAT (customer satisfaction)" is fine."""
    bad = []
    for f in FILES:
        for sid, body in steps(f):
            for m in re.finditer(r"<b>[^<]{1,40}</b>\s*\(([^)]*)\)", body):
                if "${" not in m.group(1) and len(words(m.group(1)).split()) >= 4:
                    bad.append(f"{f.stem}#{sid}: {words(m.group(0))}")
    assert not bad, "These Reads gloss a term in brackets (COURSE_SOP.md G14):\n" + "\n".join(bad)
