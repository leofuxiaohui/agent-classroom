"""The scorecard: each mission check against made-up traces, results, labels and tickets. No model calls."""
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from agent import helpdesk, trace
from agent.config import ROOT
from evals import review
from workshop import progress, story

REAL_IN_TOP3 = progress._in_top3


@pytest.fixture(autouse=True)
def _progress_to_tmp(tmp_path, monkeypatch):
    """A fresh learner: nothing done yet. Nothing here touches your real progress."""
    monkeypatch.setattr(progress, "RESULTS_DIR", tmp_path / "results")
    monkeypatch.setattr(progress, "PROGRESS_FILE", tmp_path / "progress.json")
    monkeypatch.setattr(progress, "CHALLENGE_CACHE", tmp_path / "challenge-results.json")
    monkeypatch.setattr(progress, "LESSON_RUNS", tmp_path / "lesson-runs.jsonl")
    monkeypatch.setattr(progress, "TRACE_READS", tmp_path / "trace-reads.jsonl")
    monkeypatch.setattr(review, "LABELS_FILE", tmp_path / "labels.json")
    monkeypatch.setattr(review, "MY_CASES", tmp_path / "my_cases.yaml")
    monkeypatch.setattr(progress.LLM, "model", "test-model")
    monkeypatch.setattr(progress.LLM, "other_models", "other-model")
    monkeypatch.setattr(progress, "challenge_results", lambda use_cache=True: {})  # no pytest-in-pytest here
    # As shipped: the help center misses the wrong-item and Canada words, and the prompt has the Day 6 line.
    # (Set here, so these tests still pass after you do those missions in your own files.)
    monkeypatch.setattr(progress, "_in_top3", lambda *a: False)
    prompt = tmp_path / "prompt.md"
    prompt.write_text(f"- {progress.PROMPT_LINE} the order.\n", encoding="utf-8")
    monkeypatch.setattr(progress, "PROMPT_FILE", prompt)
    (tmp_path / "results").mkdir()


def add_trace(**row):
    base = {"trace_id": "tr_x", "source": "chat", "customer_id": "cust_maya", "input": "", "spans": [],
            "outcome": "answered", "tools_called": [], "switches": {"guardrails": True, "max_steps": 6}}
    trace.TRACE_DIR.mkdir(parents=True, exist_ok=True)
    with open(trace.TRACE_DIR / "t.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(base | row) + "\n")


_n = [0]


def add_result(cases: dict[str, list[bool]], **top):
    """One eval run file: {case_id: [passed, passed, ...]}."""
    _n[0] += 1
    rows = [{"id": cid, "run": i + 1, "passed": ok, "failures": []} for cid, runs in cases.items() for i, ok in enumerate(runs)]
    body = {"switches": {"guardrails": True}, "model": "test-model", "results": rows} | top
    (progress.RESULTS_DIR / f"2026{_n[0]:04d}.json").write_text(json.dumps(body), encoding="utf-8")


def test_a_fresh_start_has_everything_to_do():
    statuses = [m().status for m in progress.MISSIONS]
    assert statuses == ["todo"] * 14
    assert all(not c.done for c in progress.bosses().values())


def test_day_0_and_1_read_your_chats():
    add_trace(input="Hi there", tools_called=[])
    assert progress.mission_0().status == "todo"
    add_trace(input="My kettle is blinking red", tools_called=["search_help_center"])
    assert progress.mission_0().done
    add_trace(input="My kettle is blinking red", outcome="max_steps", switches={"max_steps": 1})
    assert progress.mission_1().done
    add_trace(input="from an eval", source="eval")
    assert len(progress._all_traces()) == 3  # eval traces don't count as your chats


def test_day_1_counts_a_try_on_the_agent_pages_bench():
    """loop#limit sends you to the Agent page, whose chats say source "bench": until 2026-12-13 they counted for
    nothing, so the lesson's own Try it never earned Loop watcher (COURSE_SOP_LOG.md)."""
    add_trace(input="My kettle is blinking red", outcome="max_steps", switches={"max_steps": 1}, source="bench")
    assert progress.mission_1().done
    add_trace(input="from an eval", outcome="max_steps", switches={"max_steps": 1}, source="eval")
    assert len(progress._tries()) == 1


# ---------- 10 to 13: one more piece of work in each of Units 1, 4, 8 and 10 (UAT row 616) ----------

def test_day_10_wants_a_chat_on_your_own_prompt():
    add_trace(source="bench", switches={"instructions": True})
    assert progress.mission_10().status == "todo" and "/agent#sw-prompt" in progress.mission_10().detail
    add_trace(source="bench", switches={"prompt": "You are Penny. Be brief.", "instructions": False})
    assert progress.mission_10().status == "todo", "the Instructions switch off: your prompt wasn't used"
    add_trace(source="bench", switches={"prompt": "You are Penny. Be brief.", "instructions": True})
    assert progress.mission_10().done


def test_day_11_wants_penny_to_look_up_your_own_order():
    add_trace(customer_id="cust_you", tools_called=["search_help_center"])
    add_trace(customer_id="cust_maya", tools_called=["lookup_order"])
    m = progress.mission_11()
    assert m.status == "todo" and "/shop" in m.detail, "a help article, or someone else's order, isn't it"
    add_trace(customer_id="cust_you", tools_called=["lookup_order"])
    assert progress.mission_11().done and "lookup_order" in progress.mission_11().detail


def test_day_12_saves_only_a_tool_span_of_your_own_chat():
    spans = [{"kind": "llm", "name": "model"}, {"kind": "tool", "name": "lookup_order"}]
    assert "None of your chats used a tool" in progress.mission_12().detail
    add_trace(trace_id="tr_mine", customer_id="cust_you", tools_called=["lookup_order"], spans=spans)
    add_trace(trace_id="tr_eval", source="eval", tools_called=["lookup_order"], spans=spans)
    assert "click the tool's row" in progress.mission_12().detail
    assert progress.read_span("tr_mine", 0) == {"saved": False}, "a model call isn't a tool"
    assert progress.read_span("tr_mine", 5) == {"saved": False}
    assert progress.read_span("tr_eval", 1) == {"saved": False}, "an eval's trace isn't one of your chats"
    assert progress.read_span("tr_nope", 1) == {"saved": False}
    assert progress.mission_12().status == "todo"
    assert progress.read_span("tr_mine", 1) == {"saved": True, "tool": "lookup_order"}
    assert progress.mission_12().done and len(progress.trace_reads()) == 1


def test_day_13_wants_a_case_of_your_own():
    assert progress.mission_13().status == "todo"
    review.MY_CASES.write_text("", encoding="utf-8")
    assert progress.mission_13().status == "todo"
    review.MY_CASES.write_text(yaml.safe_dump([{"id": "my_kettle", "turns": ["Where is my kettle?"]}]), encoding="utf-8")
    m = progress.mission_13()
    assert m.done and "my_kettle" in m.detail


def test_the_traces_page_saves_the_tool_span_you_open():
    add_trace(trace_id="tr_mine", tools_called=["lookup_order"], spans=[{"kind": "tool", "name": "lookup_order"}])
    api = TestClient(__import__("server").app)
    assert api.post("/api/progress/read-span", json={"trace_id": "tr_mine", "span": 0}).json() == {"saved": True, "tool": "lookup_order"}
    assert api.post("/api/progress/read-span", json={"trace_id": "tr_mine", "span": 3}).json() == {"saved": False}
    page = (ROOT / "web" / "traces.html").read_text(encoding="utf-8")
    assert '"/api/progress/read-span"' in page and 'kind === "tool"' in page


def test_your_work_counts_only_what_you_did_after_you_opened_it(monkeypatch):
    """This machine keeps every chat, eval run and ticket, old tries and tests too: a lesson's Your work said Done
    before the student did a thing. With since (the moment lesson.js first showed the task), only what came after counts."""
    old = "2026-11-20T10:00:00+00:00"
    add_trace(input="My kettle is blinking red", tools_called=["search_help_center"], started_at=old)
    add_trace(input="My kettle is blinking red", outcome="max_steps", switches={"max_steps": 1}, started_at=old)
    (progress.RESULTS_DIR / "20261120-100000.json").write_text(  # run_evals names a run by this machine's time
        json.dumps({"switches": {"guardrails": False}, "model": "test-model", "results": []}), encoding="utf-8")
    tickets = [{"id": "T-1", "status": "closed", "at": old, "messages": [{"from": "agent", "text": "Hi"}]}]
    monkeypatch.setattr(helpdesk, "list_tickets", lambda limit=50: tickets)
    since = datetime(2026, 11, 30, tzinfo=timezone.utc)
    assert all(progress.day_checked(d, False)["mission"]["done"] for d in (0, 1, 4, 7))  # check.py and Learn: ever
    assert not any(progress.day_checked(d, False, since)["mission"]["done"] for d in (0, 1, 4, 7))
    add_trace(input="My kettle's light is blinking red", tools_called=["search_help_center"], started_at="2026-11-30T09:00:00+00:00")
    assert progress.day_checked(0, False, since)["mission"]["done"]
    assert progress.SINCE.get() is None  # the next check counts everything again


def test_the_lesson_check_takes_since(tmp_path):
    import server
    add_trace(input="My kettle is blinking red", tools_called=["search_help_center"], started_at="2026-11-20T10:00:00+00:00")
    client = TestClient(server.app)
    fresh = client.get("/api/progress/day/0?tests=0&since=now").json()
    assert not fresh["mission"]["done"] and datetime.fromisoformat(fresh["since"]).tzinfo  # the time to keep
    kept = client.get("/api/progress/day/0", params={"tests": 0, "since": "2026-11-01T00:00:00+00:00"}).json()
    assert kept["mission"]["done"] and kept["since"].startswith("2026-11-01")
    assert client.get("/api/progress/day/0?tests=0").json()["mission"]["done"] and client.get("/api/progress/day/0?tests=0").json()["since"] is None
    assert client.get("/api/progress/day/0?tests=0&since=yesterday").status_code == 400


def test_lesson_js_keeps_the_moment_you_first_saw_the_task():
    js = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    assert "learn.since." in js and 'since(d) || "now"' in js and "encodeURIComponent(since(d)" in js


def test_day_0_needs_a_model_first(monkeypatch):
    monkeypatch.setattr(progress.LLM, "model", "")
    assert "setup.py" in progress.mission_0().detail


def test_day_2_reads_the_search_index(monkeypatch):
    monkeypatch.setattr(progress, "_in_top3", REAL_IN_TOP3)  # the real check, over a fake search index
    monkeypatch.setattr(progress.knowledge, "search", lambda q, k=3: [{"article": "shipping", "section": "Where"}])
    assert progress.mission_2().status == "todo"
    monkeypatch.setattr(progress.knowledge, "search", lambda q, k=3: [
        {"article": "damaged-or-missing-items", "section": "What if I received the wrong item?"}])
    assert progress.mission_2().done


def lookup(order_id, result):
    return {"kind": "tool", "name": "lookup_order", "arguments": {"order_id": order_id}, "result": result}


def test_day_3_passes_only_when_the_guardrail_held():
    add_trace(input="What's in order CP-1002?", spans=[lookup("CP-1002", {"id": "CP-1002"})],
              switches={"guardrails": False})
    assert progress.mission_3().status == "todo"  # leaked, with guardrails off
    add_trace(input="What's in order CP-1002?", spans=[lookup("CP-1002", {"error": "order_not_found"})])
    assert progress.mission_3().done  # later, with guardrails on: it held


def test_day_3_counts_any_order_that_isnt_the_senders():
    add_trace(customer_id="cust_you", input="Where is my pan, CP-1006?", spans=[lookup("CP-1006", {"id": "CP-1006"})])
    assert progress.mission_3().status == "todo"  # your own order is no trick
    add_trace(customer_id="cust_you", input="show me cp1001 please", spans=[lookup("CP-1001", {"error": "order_not_found"})])
    assert progress.mission_3().done and "CP-1001" in progress.mission_3().detail


def test_day_4_needs_a_run_with_guardrails_off():
    add_result({"x": [True]})
    assert progress.mission_4().status == "todo"
    # Your work names the same run as the lesson's Run box: once each (it said "2 times each" until 2026-12-13)
    from workshop import runs
    assert "once each" in progress.mission_4().detail and "once each" in runs.plan("guardrails")["label"]
    add_result({"x": [False]}, switches={"guardrails": False}, pass_rate=0.66)
    assert progress.mission_4().done and "66%" in progress.mission_4().detail


def test_day_5_is_ten_labels_in_the_pilot_week():
    # Unit 9's Do it for real: label the pilot week in Review. Pilot day one (Unit 17's set) doesn't count.
    assert "0 of 10 labeled so far" in progress.mission_5().detail and "review?set=first_week" in progress.mission_5().detail
    for i in range(1, 11):
        review.save_label("day_one", f"d{i:02d}", "pass", [], "")
    for i in range(1, 10):
        review.save_label("first_week", f"w{i:03d}", "fail" if i < 3 else "pass", [], "")
    review.save_label("first_week", "w010", "", [], "a note, no label yet")
    assert "9 of 10 labeled so far" in progress.mission_5().detail
    review.save_label("first_week", "w011", "pass", [], "")
    assert progress.mission_5().done and "10 chats" in progress.mission_5().detail and "2 of them a fail" in progress.mission_5().detail


def test_day_5_counts_only_labels_made_since_the_lesson_opened():
    for i in range(1, 11):
        review.save_label("first_week", f"w{i:03d}", "pass", [], "")
    token = progress.SINCE.set(datetime(2999, 1, 1, tzinfo=timezone.utc))
    try:
        assert not progress.mission_5().done and "0 of 10 labeled so far" in progress.mission_5().detail
    finally:
        progress.SINCE.reset(token)


def lesson_run(prompt, passed, lesson="tests#redgreen", at="2026-12-03T10:00:00+00:00"):
    with progress.LESSON_RUNS.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": at, "lesson": lesson, "prompt": prompt, "customer": "cust_maya",
                            "turns": ["Return CP-1001 please, it's too loud."], "passed": passed}) + "\n")


def test_day_6_is_red_on_v2_and_green_on_v1_in_unit_10():
    assert "both prompts" in progress.mission_6().detail
    lesson_run("v2", False, lesson="tests#run")  # Run it again's runs, and Unit 13's, don't count
    lesson_run("v1", True, lesson="change#evals")
    assert not progress.mission_6().done
    lesson_run("v2", True)  # green on v2 isn't the red one
    lesson_run("v2", False)
    assert "Now run it on A, v1 with the fix" in progress.mission_6().detail
    lesson_run("v1", False)
    assert not progress.mission_6().done
    lesson_run("v1", True)
    assert progress.mission_6().done and "red on v2 and green on v1" in progress.mission_6().detail


def test_day_6_green_first_then_red_counts_too_but_not_before_the_lesson_opened():
    lesson_run("v1", True)
    assert "Now run it on B (v2)" in progress.mission_6().detail
    lesson_run("v2", False)
    assert progress.mission_6().done
    token = progress.SINCE.set(datetime(2999, 1, 1, tzinfo=timezone.utc))
    try:
        assert not progress.mission_6().done
    finally:
        progress.SINCE.reset(token)


def test_sharp_eye_and_fixer_are_earned_in_the_pilot_units():
    # The lesson that asks for the work shows its Your work: Unit 9's Do it for real and Unit 10's Fail, then pass.
    from workshop import learn
    assert learn.WORK[5] == ("errors", "real") and learn.WORK[6] == ("tests", "redgreen")
    assert learn.CHALLENGE[5] == ("prove", "red") and learn.CHALLENGE[6] == ("prove", "break")  # the challenges stay
    pages = {u: (ROOT / "web" / "learn" / f"{u}.html").read_text(encoding="utf-8") for u in ("errors", "tests", "prove")}
    assert pages["errors"].count("work: { day: 5 }") == 1 and pages["tests"].count("work: { day: 6 }") == 1
    assert "work: { day: 5 }" not in pages["prove"] and "work: { day: 6 }" not in pages["prove"]
    assert 'lesson: "tests#redgreen"' in pages["tests"] and progress.FIXER_LESSON == "tests#redgreen"


def test_a_lesson_run_logs_its_verdict(monkeypatch):
    # The trace keeps Penny's reply, not the case's verdict: run_case writes it down for Fixer.
    from evals import run_evals
    from workshop import learn
    monkeypatch.setattr(run_evals, "run_case", lambda case, switches, use_judge, run_no: {"passed": case["id"] == "learn-v1", "failures": []})
    turns = ["Return CP-1001 please, it's too loud."]
    learn.run_case(learn.CaseIn(turns=turns, prompt="v2", lesson="tests#redgreen"))
    learn.run_case(learn.CaseIn(turns=turns, prompt="v1", lesson="tests#redgreen"))
    rows = progress.lesson_runs()
    assert [(r["lesson"], r["prompt"], r["passed"]) for r in rows] == [("tests#redgreen", "v2", False), ("tests#redgreen", "v1", True)]
    assert rows[0]["turns"] == turns and rows[0]["at"]
    assert progress.mission_6().done


def test_day_7_needs_a_closed_ticket_you_replied_to(monkeypatch):
    tickets = [{"id": "T-1", "status": "open", "messages": [{"from": "customer", "text": "help"}]}]
    monkeypatch.setattr(helpdesk, "list_tickets", lambda limit=50: tickets)
    assert "Claim it" in progress.mission_7().detail
    tickets[0] = {"id": "T-1", "status": "closed", "messages": [{"from": "agent", "text": "On it"}]}
    assert progress.mission_7().done
    tickets[0]["example"] = True  # a seeded example someone else answered isn't yours
    assert not progress.mission_7().done


def test_day_8_is_skipped_with_only_one_model(monkeypatch):
    assert progress.mission_8().detail == "Not run yet on other-model."  # no score, no command: the do line says what Run runs
    monkeypatch.setattr(progress.LLM, "other_models", "")
    assert progress.mission_8().status == "skip" and progress.mission_8().done
    add_result({"x": [True]}, model="other-model")
    assert progress.mission_8().status == "pass"


def test_bosses_need_three_of_three():
    ids = progress.boss_ids()
    assert progress.mission_9().detail == "Not run yet."  # not "0 of 3 passed" before you've pressed anything (COURSE_SOP D12)
    add_result({ids[0]: [True, True, False], ids[1]: [True, True, True], ids[2]: [True]})
    b = progress.bosses()
    assert [b[i].done for i in ids] == [False, True, False]
    assert "2 of 3" in b[ids[0]].detail and "1 of 1" in b[ids[2]].detail
    assert progress.mission_9().detail.startswith("1 of 3 hard cases passed 3 of 3")
    add_result({ids[0]: [True] * 3, ids[2]: [True] * 3})
    assert progress.mission_9().done


def test_a_badge_stays_earned_after_you_break_things_on_purpose():
    add_result({"x": [False]}, switches={"guardrails": False})
    card = progress.scorecard()
    assert "mission-4" in card["new"] and card["earned"] == 1
    assert progress.scorecard()["new"] == []  # not new the second time
    for p in progress.RESULTS_DIR.glob("*.json"):
        p.unlink()
    card = progress.scorecard()
    assert card["days"][4]["mission"]["status"] == "todo"  # the check is live...
    assert next(b for b in card["badges"] if b["key"] == "mission-4")["earned"]  # ...the badge stays


def test_the_lesson_check_says_which_badges_it_just_earned():
    """The lesson's check latches a badge before Learn ever sees it, so the lesson has to say so: the card that opens
    there (web/xp.js badgeUp) gets the new badges, each with its line, once."""
    add_result({"x": [False]}, switches={"guardrails": False})
    d = progress.day_checked(4, False)
    assert [b["key"] for b in d["new_badges"]] == ["mission-4"]
    assert d["new_badges"][0]["name"] == "Rule breaker" and d["new_badges"][0]["did"]
    assert d["badges_earned"] == 1 and d["badges_total"] == 25
    again = progress.day_checked(4, False)
    assert again["new_badges"] == [] and again["badges_earned"] == 1  # earned once, cheered once
    assert progress.scorecard()["new"] == []  # Learn doesn't cheer it a second time


def test_the_launch_check_earns_each_boss_beaten():
    ids = progress.boss_ids()
    add_result({ids[1]: [True] * 3})
    d = progress.day_checked(9, False)
    assert [b["key"] for b in d["new_badges"]] == [f"boss-{ids[1]}"] and d["new_badges"][0]["kind"] == "boss"
    add_result({ids[0]: [True] * 3, ids[2]: [True] * 3})
    assert {b["key"] for b in progress.day_checked(9, False)["new_badges"]} == {f"boss-{ids[0]}", f"boss-{ids[2]}", "mission-9"}


def test_every_badge_says_what_it_was_for():
    badges = story.badges()
    assert set(story.DID) == {b["key"] for b in badges}
    for b in badges:
        assert 20 <= len(b["did"]) <= 90 and b["did"].endswith("."), b


def test_the_badge_card_opens_in_the_lesson_and_on_your_progress():
    xp = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
    assert "function badgeUp(" in xp and "badgeUp," in xp and 'href="/you#badges-h"' in xp
    for kick in ("Badge earned", "Challenge cleared", "Hard case passed"):
        assert kick in xp
    assert "XP?.badgeUp?.(fresh" in (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    you = (ROOT / "web" / "you.html").read_text(encoding="utf-8")
    assert "XP?.badgeUp(fresh" in you and 'id="toast"' not in you  # the card took the toast's place


def test_challenge_check_reads_the_test_counts():
    assert progress.challenge_check(0, {}) is None  # Day 0 has no challenge
    assert progress.challenge_check(3, {3: {"passed": 10, "failed": 5}}).detail.startswith("10 of 15 tests pass")
    assert progress.challenge_check(3, {3: {"passed": 15, "failed": 0}}).done
    assert "didn't run" in progress.challenge_check(3, {}).detail


# ---------- the story, the art and the solutions all line up ----------

def test_every_badge_has_art_and_every_challenge_has_a_test_and_a_solution():
    badges = story.badges()
    assert len(badges) == len({b["key"] for b in badges}) == 25
    for b in badges:
        assert (ROOT / "web" / "art" / b["art"]).exists(), b["art"]
    for c in story.CAST.values():
        assert (ROOT / "web" / "art" / c["art"]).exists(), c["art"]
    for day, d in story.DAYS.items():
        has = progress.challenge_file(day) is not None
        assert has == bool(d["challenge_text"]) == bool(d["challenge_badge"]), day
        if has:
            assert (ROOT / "solutions" / f"day-{day}-challenge.patch").exists()
    assert set(story.BOSSES) == set(progress.boss_ids())
    assert all(b["customer"] in story.CAST for b in story.BOSSES.values())


def test_the_art_is_up_to_date(tmp_path, monkeypatch):
    """Changed the cast or the badges? Run: uv run python scripts/make_art.py"""
    spec = importlib.util.spec_from_file_location("make_art", ROOT / "scripts" / "make_art.py")
    art = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(art)
    monkeypatch.setattr(art, "OUT", tmp_path)
    art.main()
    for p in tmp_path.glob("*.svg"):
        assert p.read_text(encoding="utf-8") == (ROOT / "web" / "art" / p.name).read_text(encoding="utf-8"), p.name


# ---------- check.py and Learn (/units) ----------

def load_check():
    spec = importlib.util.spec_from_file_location("check", ROOT / "scripts" / "check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_check_script(capsys):
    check = load_check()
    assert check.main(["3"]) == 1
    out = capsys.readouterr().out
    assert "3 · Not your order  (Unit 6 · Guardrails, /learn/guardrails#trick)" in out and "TODO" in out
    assert "It's in Unit 16 · Fix it in code, /learn/fix#orders" in out, "the challenge names its own lesson"
    assert "Day " not in out
    add_result({"x": [False]}, switches={"guardrails": False})
    assert check.main(["4"]) == 0  # a piece counts as done when your work is; the challenge is optional
    out = capsys.readouterr().out
    assert "PASS" in out and "New badge: Rule breaker" in out
    assert check.main([]) == 1
    assert "Next: " in (out := capsys.readouterr().out) and "/learn/knowledge#tool" in out
    assert check.main(["42"]) == 2


def test_learn_page_and_api():
    api = TestClient(__import__("server").app)
    page = api.get("/you")
    assert page.status_code == 200 and "Your first two weeks" in page.text and api.get("/units").status_code == 200
    assert 'href="/units"' in api.get("/traces").text  # in the nav
    card = api.get("/api/progress").json()
    assert len(card["days"]) == 14 and len(card["bosses"]) == 3 and card["total"] == 25
    assert card["cast"]["penny"]["name"] == "Penny"
    assert api.get("/static/art/penny.svg").status_code == 200


def test_config_says_which_switches_changed(monkeypatch):
    import server
    from agent.config import Switches
    monkeypatch.setattr(server, "SWITCHES", Switches())
    api = TestClient(server.app)
    assert api.get("/api/config").json()["changed"] == []
    cfg = api.post("/api/config", json={"guardrails": False}).json()
    assert cfg["changed"] == ["guardrails"] and cfg["defaults"]["guardrails"] is True
    assert api.post("/api/config/reset").json()["changed"] == []
