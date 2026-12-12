"""Unit 17's Simulated customers lesson (prove#simulate): where it sits, that it reads the recorded file and that the
numbers it quotes are the ones in that file. No model calls."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROVE = (ROOT / "web" / "learn" / "prove.html").read_text(encoding="utf-8")
REC = json.loads((ROOT / "evals" / "judges" / "customer_realism.recorded.json").read_text(encoding="utf-8"))


def step() -> str:
    start = PROVE.index('id: "simulate"')
    return PROVE[start:PROVE.index('id: "model"', start)]


def test_it_is_the_third_lesson_of_the_unit():
    ids = re.findall(r'^\s{6}\{ id: "([\w-]+)"', PROVE.split("steps: [", 1)[1].split("quiz: [")[0], re.M)
    assert ids == ["red", "break", "simulate", "model", "bosses"], ids


def test_it_reads_the_recorded_file_and_calls_no_model():
    s = step()
    assert "/api/learn/simulate/recorded" in s
    assert "no model calls" in s
    assert "/api/chat" not in s and "/api/learn/ask" not in s


def test_it_says_who_plays_whom_and_who_is_tested():
    """COURSE_SOP I16: three cards before the first chat, each chat line names its side, and the fix says the agent didn't change."""
    s = step()
    assert 'class="sm-cast"' in s and "Simulated customer" in s and "the one being tested" in s and "Judge" in s
    assert "real reply" in s
    assert "prompt stays as it is" in s
    assert 'done: "The simulated customer pushes back now"' in s
    assert "fewer is a harder test" not in s and "Made-up" not in s and "made-up" not in s


def test_the_numbers_it_quotes_are_the_recorded_ones():
    d, f, r = REC["versions"]["default"], REC["versions"]["fixed"], REC["real"]
    note = re.search(r"note: `(.*?)`,\n", step(), re.S).group(1)
    assert f"{d['gave_up']} of {d['chats']} chats" in note
    assert f"{r['gave_up']} of {r['chats']}" in note
    assert f"{f['gave_up']} of {f['chats']}" in note
    assert d["by_persona"]["Rushed"]["gave_up"] == d["gave_up"], "the note says they were all Rushed ones"


def test_the_recorded_file_holds_no_keys():
    text = json.dumps(REC)
    assert not re.search(r"sk-[A-Za-z0-9]{10,}|api[_-]?key", text, re.I)


def test_the_task_is_one_check_on_the_last_press():
    s = step()
    assert s.count('stage: "judged"') == 1 and s.count('stage: "fixed"') == 1
    assert len(re.findall(r"e\.kind === \"simulate\"", s)) == 1


def test_no_workshop_company_or_presenter_is_named():
    low = re.sub(r"\btalk\b", "", step().lower())
    for word in ("conference", "presenter", "keynote", "workshop", "webinar"):
        assert word not in low, word
