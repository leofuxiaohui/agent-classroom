"""Each lesson's Takeaway idea, its note and its quick check's why do one job each.

The idea is the rule in one line, the note says why it holds and where else it applies, and the check's why gives a
new reason for the right answer. When two of them share a run of words, one is saying the other again. The same guard
runs per unit in tests/test_overlap_units_*.py; this one covers every unit, so a new lesson gets it too.
"""
import re

from test_lesson_content import FILES, field, steps

RUN = 6  # words in a row that two of the three may not share


def plain(s):
    s = (s or "").strip().rstrip(",").strip()
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\$\{[^}]*\}", " ", s)


def why(step):
    m = re.search(r'why:\s*("(?:[^"\\]|\\.)*"|`[^`]*`)', step, re.S)
    return m.group(1) if m else ""


def runs(s):
    w = re.findall(r"[a-z0-9']+", s.lower())
    return {" ".join(w[i:i + RUN]) for i in range(len(w) - RUN + 1)}


def test_idea_note_and_why_share_no_run_of_words():
    bad = []
    for path in FILES:
        for sid, st in steps(path):
            parts = {"idea": plain(field(st, "idea")), "note": plain(field(st, "note")), "why": plain(why(st))}
            for a, b in (("idea", "note"), ("note", "why"), ("idea", "why")):
                shared = runs(parts[a]) & runs(parts[b])
                if shared:
                    bad.append(f"{path.stem}#{sid}: {a} and {b} share “{sorted(shared)[0]}”")
    assert not bad, "\n".join(bad)


def test_the_guard_sees_every_lesson():
    found = sum(1 for p in FILES for _ in steps(p))
    assert found >= 100, found
