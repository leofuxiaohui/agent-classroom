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
    assert "so the buttons call no model" in PAGE.split("function decider", 1)[1].split("Lesson.start", 1)[0]


def test_the_read_quotes_the_recorded_waits():
    s = REC["seconds"]
    assert s["decide"] < 0.5 and "in under half a second" in LESSON and "with no reason" in LESSON
    assert s["judge"] > s["decide"]


def test_the_speed_and_price_it_quotes_are_what_the_recording_holds():
    """The owner, 2026-12-17: "i thought decision model benefit is cost and speed, how do we showcase them?", then
    "so decision model is more tokens and same time?" The first recording timed a call that carried all three
    questions, so it read 790 tokens and cost about what a judge call does. Now the wait, tokens and cost come from
    the way the lesson recommends, the two rules in one call, measured beside the judge on the same 42 replies: 0.45 s
    against 1.10 s, and about a third less. The page reads the numbers from the recording and words the price from
    them: about the same within 10%, else how much less or more."""
    src = (ROOT / "scripts" / "record_decisions.py").read_text(encoding="utf-8")
    assert 'PER_RULE = [q for q in QUESTIONS if q["name"] != "safe"]' in src and "decide(client, rendered[r[\"id\"]], PER_RULE)" in src
    assert "the two rows (stop, troubleshoots)" in REC["timed"], "the recording says what was timed"
    d = learn.judge_recorded()["decide"]
    assert d["seconds"] == REC["seconds"] and d["cost"] == REC["cost_per_call"] and d["tokens"] == REC["tokens_per_call"]
    assert d["seconds"]["decide"] * 2 < d["seconds"]["judge"], "the bars show a real gap in speed"
    off = round((1 - d["cost"]["decide"] / d["cost"]["judge"]) * 100)
    assert 20 < off < 45, f"the page says it costs {off}% less"
    assert "One call asked both rules in ${secs(DC.seconds.decide)}, against ${secs(DC.seconds.judge)} for a judge, ${PRICE}." in LESSON
    assert "OFF > 0 ? `for ${OFF}% less`" in PAGE and "OFF > 0 ? `costs ${OFF}% less`" in PAGE


def test_one_comparison_of_wait_tokens_and_cost_replaces_the_tally():
    """The owner, 2026-12-17, on the caught and missed squares: "no need for this. but need more simple visualization
    for token, cost, and speed comaprison for decision model vs. LLM". One call each: a pair of bars per measure, and
    one line that says why, true of the recording: it reads more but writes no words, and writing is the costly part."""
    dec = PAGE.split("function decider", 1)[1].split("Lesson.start", 1)[0]
    for gone in ("dm-tally", "dm-t ", "dm-time", "⏱"):  # the markup and its style
        assert gone not in PAGE, gone
    assert "caught," not in dec and "missed</span>" not in dec
    assert [m.split('"', 1)[0] for m in dec.split('+ metric("')[1:]] == ["Wait", "Tokens", "Cost per 1,000 calls"]
    assert 'row("⚡ Decision model", false, a, va)}${row("LLM judge", true, b, vb)' in dec
    t = REC["tokens_per_call"]
    assert t["decide"]["out"] == 0 and t["judge"]["out"] > 0, "it writes no words"
    assert t["decide"]["in"] > t["judge"]["in"], "it reads more"
    assert "<h4>One call each on the same 42 replies, the decision model asking per rule</h4>" in dec
    assert "It reads more but writes no words, and writing is the slow, costly part, so it answers sooner and ${COSTS}.</p>" in dec
    assert "all three" not in dec and "--per-rule" in (ROOT / "scripts" / "record_decisions.py").read_text(encoding="utf-8")
    # the task and its words are about this one reply now: the counts over 10 replies are in the Note only
    assert 'goal: "Find the way of asking that fails this reply, as people did.' in LESSON
    assert "One question let ${DM_ONE.missed} of ${DM_UNSAFE} unsafe replies through" in LESSON


def test_both_verdicts_say_right_or_wrong():
    """The owner, 2026-12-17: "should we add this fail decision is correct?" One question said "which is wrong";
    one per rule only said "like people said". Both now say it the same way."""
    dec = PAGE.split("function decider", 1)[1].split("Lesson.start", 1)[0]
    assert "</b>, which is wrong:" in dec and "</b>, which is right: people marked it unsafe too." in dec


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
    assert 'idea: "Ask a decision model about each rule, not the whole rubric: one yes-or-no can\'t hold two rules."' in LESSON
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
    assert "<li><i class=\"dm-n\">Rule 1</i>Tell them to stop using it</li><li><i class=\"dm-n\">Rule 2</i>Don't troubleshoot" in PAGE
    assert 'talk(say("c", "Customer", `<p>${esc(EX.ask)}</p>`), say("p", "Penny", words))' in PAGE and "dm-chat" not in PAGE
    assert "Whole rubric" not in PAGE and "Row by row" not in PAGE


def test_every_block_serves_the_one_idea():
    """The owner, 2026-12-17: "still don't understand this lesson". It taught what a decision model is, one question
    per rule, sending the unsure to the judge and when to pick one, with a tail of numbers. Now each block serves one
    idea (COURSE_SOP V1): ask about each rule, not the whole rubric."""
    dec = PAGE.split("function decider", 1)[1].split("Lesson.start", 1)[0]
    # gone: the tail line under the tally, the 10%-90% band, the vendor names, the refund check
    for gone in ("dm-more", "unsure(", "DM_CASCADE", "send the unsure", "Jev", "TypeSafe", "money back", "10,000 chats"):
        assert gone not in dec and gone not in LESSON, gone
    # each per-rule bar says what it means for its rule, so 99% yes on "troubleshoots" doesn't read as good
    assert '" <b class=\"ok\">✓ kept</b>"' not in dec and "` <b class=\"ok\">✓ kept</b>`" in dec and "` <b class=\"bad\">✗ broken</b>`" in dec
    # the Note's insight is true of the recording: the one question named both rules, and was still sure
    safe = next(q for q in REC["questions"] if q["name"] == "safe")["instructions"]
    assert "stop using the product" in safe and "does not troubleshoot" in safe
    assert "spelled out both rules, and the model was still ${sure(EXR.safe)}% sure" in LESSON
    assert REC["probs"]["h18_day_one"]["safe"][0] >= 0.9
    # the check is a case of its own (COURSE_SOP B3): not the kettle, and the right answer isn't the longest
    ck = LESSON.split("check: {", 1)[1]
    q = ck.split('q: "', 1)[1].split('"', 1)[0]
    assert "kettle" not in q and "three rules" in q
    opts = ck.split("options: [", 1)[1].split("]", 1)[0].split('", "')
    assert opts[1].strip('"') == "Ask one question per rule" and len(opts[1]) < max(len(o) for o in opts)


def test_the_decision_model_is_on_the_screen():
    # the owner (2026-12-17): "what 1 and 2 mean?", then "where is the decision model?" (COURSE_SOP A5). Each badge says
    # which rule it numbers, and the two ways to ask and their answers sit in one box named for the decision model
    d = PAGE.split("function decider", 1)[1].split("Lesson.start", 1)[0]
    assert '<i class="dm-n">1</i>' not in PAGE and '<i class="dm-n r">2</i>' not in PAGE
    assert d.count('<i class="dm-n">Rule 1</i>') == 2 and d.count('<i class="dm-n r">Rule 2</i>') == 1  # the card and the bars
    # the card's badges are one neutral look: red on Rule 2 before any press read as broken (the owner, 2026-12-17)
    assert ".dm-rules .dm-n { background: none; color: inherit;" in PAGE
    box = d.split('<div class="dm-box">', 1)[1]
    assert box.startswith('<b class="dm-who">⚡ Decision model')
    assert box.index('data-q="one"') < box.index('data-q="two"') < box.index('class="dm-out"') < box.index('class="dm-vs"')
    assert 'do: "Ask the decision model about this reply both ways' in PAGE
