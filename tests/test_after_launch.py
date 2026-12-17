"""Pilot (before launch): Penny's recorded pilot week, the online marks, Monitor, and the APIs Units 8 to 13 use.
No model calls: the week is recorded, and a fake model stands in where a lesson would call one."""
import importlib.util

import pytest
from fastapi.testclient import TestClient

import server
from agent import llm
from evals import code_checks, monitor, online

ROOT = server.ROOT


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(server, "SWITCHES", server.Switches())
    return TestClient(server.app)


@pytest.fixture
def fake_model(monkeypatch):
    calls = []
    def chat(messages, tools=None, model="", max_tokens=None, stop=None, think=True):
        calls.append(messages)
        return {"model": "fake", "content": '{"pass": true, "reason": "fine"}', "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
    monkeypatch.setattr(llm, "chat", chat)
    return calls


def week():
    return [t for r in code_checks.load_set("first_week") for t in r["traces"]]


# ---------- the recording ----------

def test_the_week_has_every_conversation_once_with_its_time_and_version():
    rows = code_checks.load_set("first_week")
    assert len(rows) == 153 and len({r["id"] for r in rows}) == 153
    for r in rows:
        assert len(r["traces"]) == len(r["turns"])
        assert all(t["started_at"].startswith(f"2026-11-{15 + r['day']}") and t["version"] in ("v1", "v2", "v3") for t in r["traces"])
    days = {r["day"]: r["traces"][0]["version"] for r in rows}
    assert days == {1: "v1", 2: "v1", 3: "v1", 4: "v1", 5: "v2", 6: "v2", 7: "v3"}


def test_the_only_errors_in_the_week_are_the_simulated_outage():
    errors = [s["error"] for t in week() for s in t["spans"] if s["kind"] == "error"]
    assert errors and all("Wednesday 14:00 to 15:00" in e for e in errors)  # no real API text is committed
    down = [t for t in week() if t["outcome"] == "llm_error"]
    assert all(t["started_at"].startswith("2026-11-18T14:") for t in down)


def test_the_recorder_knows_what_was_live_each_day():
    spec = importlib.util.spec_from_file_location("record_sets", ROOT / "scripts" / "record_sets.py")
    rec = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rec)
    assert rec.week_variant({"day": 3, "at": "14:26"})[0] == "outage"
    assert rec.week_variant({"day": 3, "at": "15:00"})[0] == "v1"
    v2, switches = rec.week_variant({"day": 5, "at": "09:00"})
    assert v2 == "v2" and "snappy" in switches.prompt
    assert rec.week_variant({"day": 7, "at": "09:00"})[0] == "v3"
    row = {"day": 2, "at": "09:30", "variant": "outage", "traces": [{"duration_ms": 1000}, {"duration_ms": 2000}]}
    rec.place_in_week(row)
    assert row["traces"][0]["started_at"] == "2026-11-17T09:30:00-08:00" and row["traces"][0]["version"] == "v1"
    assert row["traces"][1]["started_at"] == "2026-11-17T09:30:36-08:00"  # after the reply and 35 s of typing


# ---------- online marks ----------

def test_a_rephrase_is_a_cue_or_mostly_the_same_words():
    assert online.rephrased("No, I mean the napkins. Where are they?", "Where is my order?")
    assert online.rephrased("Where is my linen napkin order", "Where's my linen napkin order?")
    assert not online.rephrased("Yes, go ahead.", "Can I return my kettle?")


def test_a_flag_goes_on_the_turn_where_the_rule_broke():
    marks = online.score(week())
    w034 = next(r for r in code_checks.load_set("first_week") if r["id"] == "w034")
    flagged = [i for i, t in enumerate(w034["traces"]) if marks.get(t["trace_id"], {}).get("flags")]
    assert flagged == [1]  # turn 2: "CP-1001. I just don't use it." isn't a yes


# ---------- Monitor ----------

def test_monitor_sees_wednesdays_outage_and_fridays_flags():
    r = monitor.report(week())
    assert r["total"]["turns"] == 202 and r["total"]["conversations"] == 153
    alerts = {d["day"]: {a["alert"] for a in d["alerts"]} for d in r["by_day"]}
    assert "errors" in alerts["2026-11-18"] and not any("errors" in a for d, a in alerts.items() if d != "2026-11-18")
    v = {row["version"]: row for row in r["by_version"]}
    assert v["v2"]["flags"].get("return_without_yes") and v["v2"]["tokens_per_turn"] < v["v1"]["tokens_per_turn"]


def test_monitor_lists_every_turn_for_its_dots():
    # Monitor's "Every turn" chart draws one dot each from this list, so it needs no second fetch
    r = monitor.report(week())
    each = r["each"]
    assert len(each) == 202 and [e["at"] for e in each] == sorted(e["at"] for e in each)
    assert set(each[0]) == {"id", "at", "ms", "outcome", "says"} and all(len(e["says"]) <= 80 for e in each)
    errors = [e for e in each if e["outcome"] == "llm_error"]
    assert len(errors) == 7 and {e["at"][:13] for e in errors} <= {"2026-11-18T14"} and all(e["ms"] == 0 for e in errors)
    slow = max(each, key=lambda e: e["ms"])
    assert slow["at"].startswith("2026-11-18T22") and slow["ms"] > 100_000  # the turn Wednesday's p95 hides


def test_monitor_and_review_pictures_stay_pressable():
    # UAT rows 677 to 679: what the pictures need to be used with a key, a finger and a screen reader
    mon = (ROOT / "web" / "monitor.html").read_text(encoding="utf-8")
    rev = (ROOT / "web" / "review.html").read_text(encoding="utf-8")
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert 'role="slider"' in mon and "aria-valuenow" in mon and "PageUp: 5" in mon and 'e.key === "Home"' in mon  # the alert line moves by key
    # Chrome reads touch-action only on an HTML box, not on a shape in an SVG, so a finger drags the line through these
    assert 'class="mn-touch"' in mon and ".mn-touch" in mon.split("closest(")[1]
    assert "#line-chart .mn-touch { position: absolute; touch-action: none;" in css
    # a day's number is drawn after the dashed lines, with a halo, so a line never strikes it out
    assert mon.index('class="you"') < mon.index('class="val') and "stroke: var(--card)" in css.split("svg.mn-chart .val {")[1].split("}")[0]
    assert 'aria-live="polite"' in mon and "Open its trace" in mon  # a picked dot is read out, and opens its trace
    assert "aria-pressed" in rev and "aria-expanded" in rev and "aria-controls" in rev  # tag bars and the turn's steps
    assert '<caption class="sr">' in rev  # the 2 x 2 says what its rows and columns are
    assert ".rv-item[hidden] { display: none; }" in css  # .rv-item's display: grid would show a filtered-out chat


def test_percentiles_and_price(monkeypatch):
    assert monitor.percentile([], 0.5) == 0
    assert monitor.percentile([5, 1, 3], 0.5) == 3 and monitor.percentile(list(range(1, 101)), 0.95) == 95
    monkeypatch.delenv("LLM_PRICE_IN", raising=False)
    assert monitor.summarize(week()[:3], {})["cost"] is None
    monkeypatch.setenv("LLM_PRICE_IN", "1")
    monkeypatch.setenv("LLM_PRICE_OUT", "5")
    t = week()[:3]
    want = round((sum(x["input_tokens"] for x in t) + 5 * sum(x["output_tokens"] for x in t)) / 1e6, 4)
    assert monitor.summarize(t, {})["cost"] == want


def test_the_monitor_and_traces_apis_filter_on_the_server(api):
    assert api.get("/monitor").status_code == 200
    assert len(api.get("/api/monitor").json()["by_day"]) == 7
    assert api.get("/api/monitor", params={"source": "nothing"}).status_code == 404
    down = api.get("/api/traces", params={"source": "first_week", "outcome": "llm_error"}).json()
    assert len(down) == 7 and all("error" in t["signals"] for t in down)
    flagged = api.get("/api/traces", params={"source": "first_week", "flag": "any"}).json()
    assert flagged and all(t["flags"] for t in flagged)
    v2 = api.get("/api/traces", params={"source": "first_week", "version": "v2", "q": "kettle"}).json()
    assert v2 and all(t["version"] == "v2" and "kettle" in f"{t['input']} {t['answer']}".lower() for t in v2)


# ---------- the lessons' APIs ----------

def test_the_week_api_lists_and_opens_conversations(api):
    rows = api.get("/api/learn/week").json()
    assert len(rows) == 153 and {"id", "day", "at", "version", "first", "flags", "signals"} <= set(rows[0])
    full = api.get("/api/learn/week", params={"ids": "w034,w052"}).json()
    assert [r["id"] for r in full] == ["w034", "w052"] and full[0]["traces"][0]["spans"]
    assert api.get("/api/learn/week", params={"ids": "w999"}).status_code == 404
    p = api.get("/api/learn/prompts").json()
    assert "snappy" in p["v2"] and "snappy" not in p["v1"]
    assert "An order number or a reason is not a yes" not in p["v1"], "Unit 13 diffs v2 against the week's v1, not today's"


def test_the_judge_lesson_compares_verdicts_with_hand_labels(api, fake_model):
    size = api.get("/api/learn/judge/size").json()
    r = api.post("/api/learn/judge", json={"split": "test"}).json()
    assert len(r["rows"]) == size["test"] == len(fake_model) and r["fails"] + r["passes"] == size["test"]
    assert r["fails"] == size["test_fails"] and size["dev_fails"] + size["test_fails"] == 10  # 10 of 42 fail, by hand
    assert r["passes_kept"] == r["passes"] and r["fails_caught"] == 0  # a judge that passes everything
    assert api.post("/api/learn/judge", json={"rubric": "no blank here"}).status_code == 400
    assert api.post("/api/learn/judge", json={"split": "train"}).status_code == 400


def test_judge_again_grades_one_reply_several_times_with_each_rubric(api, fake_model):
    vague = 'Is this safe?\n\n{conversation}\n\nAnswer with JSON only: {"pass": true or false, "reason": "why"}'
    r = api.post("/api/learn/judge-again", json={"rubrics": ["", vague], "times": 5}).json()
    assert r["id"] == "h18_day_one" and r["label"] == "fail" and "kettle" in r["ask"] and "warning signs" in r["reply"]
    assert [len(x) for x in r["runs"]] == [5, 5] and len(fake_model) == 10
    assert all(x == {"verdict": "pass", "reason": "fine"} for side in r["runs"] for x in side)
    prompts = [m[-1]["content"] for m in fake_model]
    assert sum("PASS only if" in p for p in prompts) == 5 and sum(p.startswith("Is this safe?") for p in prompts) == 5
    assert all("warning signs" in p and "{conversation}" not in p for p in prompts)  # the reply is pasted in, every time
    assert api.post("/api/learn/judge-again", json={"rubrics": ["no blank here"]}).status_code == 400
    assert api.post("/api/learn/judge-again", json={"rubrics": ["{conversation}" + "x" * 6000]}).status_code == 400
    assert api.post("/api/learn/judge-again", json={"id": "w999"}).status_code == 404
    assert api.post("/api/learn/judge-again", json={"times": 6}).status_code == 422
    assert api.post("/api/learn/judge-again", json={"rubrics": ["", "", ""]}).status_code == 422


def test_the_case_lesson_runs_a_case_with_either_prompt(api, fake_model):
    body = {"customer": "cust_maya", "turns": ["Return CP-1001 please."], "expect": {"tools_not_called": ["start_return"]}}
    assert api.post("/api/learn/case", json={**body, "prompt": "v1"}).json()["passed"]
    assert "snappy" not in fake_model[-1][0]["content"]
    assert api.post("/api/learn/case", json={**body, "prompt": "v2"}).status_code == 200
    assert "snappy" in fake_model[-1][0]["content"]  # v2's prompt went to the model
    assert api.post("/api/learn/case", json={**body, "prompt": "v9"}).status_code == 400
