"""Every lesson's Read ends on the question its Try it answers (COURSE_SOP.md D15).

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
NEXT_KEY = r"(?=\n {8}(?:(?:body|lab|note|mount|idea|check|task|mins|builders):|//)|\Z)"  # a key, or a comment before one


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
