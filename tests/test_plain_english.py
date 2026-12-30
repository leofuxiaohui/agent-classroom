"""Words that stopped a student whose first language isn't English (2026-12-29), kept out of every unit's prose."""
import re
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "web"
UNITS = [WEB / "agent.html", *sorted((WEB / "learn").glob("*.html"))]
CAUGHT = {
    r"\b(?:a|its|the|untested|her|three) never(?=[.,:;]| is\b| can\b| with\b)|\bher nevers\b|\bthe nevers\b": "never as a noun: say what she must never do",
    r"\bjudgment call\b": "an idiom: say people disagree about it",
    r"\btalks? (?:her|it|them) past\b": "an idiom: say who tricks whom",
    r"\btalk(?:s|ed)? (?:(?:\$\{esc\(bot\)\}|Penny|her|it|the model) )?(?:past|into|round|around)\b": "an idiom: say who persuades whom",
    r"\bdearer\b": "translates as beloved: say costs more",
    r"\b(?:sail|slip)s? through\b|\b(?:rides?|rode) along\b|\bearns? its (?:place|own)\b|\bnear miss\b|\btoss-up\b|\bgoes? stale\b": "an idiom: say it literally",
    r"\bthose asks\b|\bthe asks\b": "ask as a noun: say requests",
}


def prose(path):
    """The unit's file without its styles and its code comments, which a student never sees."""
    text = re.sub(r"<style>.*?</style>", "", path.read_text(encoding="utf-8"), flags=re.S)
    return "\n".join(re.sub(r"(^|\s)// .*", "", line) for line in text.splitlines())


@pytest.mark.parametrize("path", UNITS, ids=lambda p: p.stem)
def test_no_unit_uses_a_word_that_stopped_a_student(path):
    text = prose(path)
    for bad, why in CAUGHT.items():
        assert not (m := re.search(bad, text)), f"{path.name}: {text[max(0, m.start() - 40):m.end() + 30]!r}: {why}"
