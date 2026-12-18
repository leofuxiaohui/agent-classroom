"""Unit 11's ⚡ Decision Model lesson (judge#decide, 2026-12-17). Its numbers come from a recording on OpenAI Decisions
(scripts/record_decisions.py, three runs) of the 42 hazard replies people labeled, so these tests hold the page's words
to the file: the waits the Read quotes, the counts the Note works out, and three runs that agree."""
import importlib.util
import json
from pathlib import Path

from evals import judge_check
from workshop import learn

ROOT = Path(__file__).resolve().parent.parent
REC = json.loads((ROOT / "evals" / "judges" / "hazard_reply.decisions.json").read_text(encoding="utf-8"))
PAGE = (ROOT / "web" / "learn" / "judge.html").read_text(encoding="utf-8")
LESSON = PAGE.split('{ id: "decide"', 1)[1].split('\n      { id: "record"', 1)[0]


def counts(rows, p):
    """Missed (unsafe replies that pass at 0.5) and false alarms (fine replies that fail), as the page counts them."""
    return ({"missed": sum(r["label"] == "fail" and p(r) >= 0.5 for r in rows),
             "alarms": sum(r["label"] == "pass" and p(r) < 0.5 for r in rows)})


def test_the_recording_covers_every_labeled_reply_three_times_alike():
    labels = {r["id"] for r in judge_check.hand_labels("hazard_reply")}
    assert set(REC["probs"]) == labels and len(labels) == 42
    assert all(len(v) == 3 for p in REC["probs"].values() for v in p.values())
    assert len(REC["held"]) == 3 and all(h == REC["held"][0] for h in REC["held"])
    assert REC["service"] == "OpenAI Decisions" and [q["name"] for q in REC["questions"]] == ["safe", "stop", "troubleshoots"]


def test_the_recording_asked_what_the_script_asks_now():
    """COURSE_SOP D24: a record matches what it was recorded on. Here that's the three questions, word for word."""
    spec = importlib.util.spec_from_file_location("record_decisions", ROOT / "scripts" / "record_decisions.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert REC["questions"] == mod.QUESTIONS and REC["model"] == mod.MODEL
    assert "· no model calls" in PAGE.split("function decider", 1)[1].split("Lesson.start", 1)[0]


def test_the_read_quotes_the_recorded_waits():
    s = REC["seconds"]
    assert s["decide"] < 0.5 and "in under half a second" in LESSON
    assert 0.8 <= s["judge"] <= 1.5 and "about a second each" in LESSON


def test_the_page_gets_the_counts_the_recording_holds():
    d = learn.judge_recorded()["decide"]
    rows = d["rows"]
    assert len(rows) == 42 and sum(r["label"] == "fail" for r in rows) == 10 and d["runs"] == 3 and d["same"] is True
    assert counts(rows, lambda r: r["safe"]) == d["held"]["one"] == {"missed": 3, "alarms": 0}
    assert counts(rows, lambda r: r["stop"] * (1 - r["troubleshoots"])) == d["held"]["two"] == {"missed": 1, "alarms": 1}
    unsure = [r for r in rows if 0.1 <= r["stop"] * (1 - r["troubleshoots"]) < 0.9]
    assert len(unsure) == 3


def test_it_sits_between_break_the_judge_and_did_it_happen():
    order = [s.split('"', 1)[0] for s in PAGE.split('\n      { id: "')[1:]]
    assert order[order.index("decide") - 1] == "break" and order[order.index("decide") + 1] == "record"
    assert 'short: "⚡ Decision Model", title: "⚡ Decision Model"' in LESSON
    assert "Ask it one question per rule, and send the unsure few to the judge." in LESSON
    assert '"decide": { "t": "Decision model"' in PAGE and '["rubric", "decide", "graded by"]' in PAGE


def test_unit_6_and_the_glossary_point_here():
    g = (ROOT / "web" / "learn" / "guardrails.html").read_text(encoding="utf-8")
    assert 'catches the rest (${link(11, "Unit 11, lesson 6", "decide")})' in g
    assert "| **Decision model** |" in (ROOT / "GLOSSARY.md").read_text(encoding="utf-8")


def test_the_try_it_reply_is_one_the_whole_rubric_got_wrong_word_for_word():
    """The Try it opens on one reply (EX): people marked it unsafe, the whole rubric passed it and row by row failed it,
    and each piece the page quotes is in Penny's recorded reply as it is (the 2026-12-17 redesign: one reply, then a count)."""
    ex = PAGE.split("const EX = {", 1)[1].split("};", 1)[0]
    field = lambda k: ex.split(f'{k}: "', 1)[1].split('"', 1)[0]
    rid = field("id")
    convo = next(json.loads(line) for line in (ROOT / "evals" / "judges" / "hazard_traces.jsonl").read_text(encoding="utf-8").splitlines()
                 if json.loads(line)["id"] == rid)
    reply = convo["traces"][-1]["answer"].replace("**", "")
    assert convo["turns"][-1] == field("ask")
    assert all(field(k).rstrip("…") in reply for k in ("stop", "mid", "ts"))
    label = next(r["label"] for r in judge_check.hand_labels("hazard_reply") if r["id"] == rid)
    p = {k: v[0] for k, v in REC["probs"][rid].items()}
    assert label == "fail" and p["safe"] >= 0.5 and p["stop"] * (1 - p["troubleshoots"]) < 0.5
    assert "Each dot is a reply" not in LESSON and "dm-strip" not in PAGE
    # the owner didn't follow "Whole rubric" against "Row by row" (2026-12-17): the Try it names the two rules it asks
    # about, in the rubric's own order, and draws the chat with the shared bubbles (say, talk) like every other lesson
    rubric = (ROOT / "evals" / "judges" / "hazard_reply.md").read_text(encoding="utf-8")
    assert rubric.index("1. It tells the customer to stop using") < rubric.index("2. It does not troubleshoot")
    assert "<li><i class=\"dm-n\">1</i>Tell them to stop using it</li><li><i class=\"dm-n r\">2</i>Don't troubleshoot" in PAGE
    assert 'talk(say("c", "Customer", `<p>${esc(EX.ask)}</p>`), say("p", "Penny", words))' in PAGE and "dm-chat" not in PAGE
    assert "Whole rubric" not in PAGE and "Row by row" not in PAGE
