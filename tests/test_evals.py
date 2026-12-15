"""The eval track: code checks, judges, /review labels, and trace -> eval case. No real model calls."""
import importlib.util
import json

import pytest
import yaml
from fastapi.testclient import TestClient

import server
from agent import llm
from agent.config import ROOT, Switches
from evals import code_checks, judge, judge_check, review, run_evals


@pytest.fixture(autouse=True)
def _labels_and_cases_to_tmp(tmp_path, monkeypatch):
    """Keep test labels and cases out of the learner's data/labels.json and evals/my_cases.yaml."""
    monkeypatch.setattr(review, "LABELS_FILE", tmp_path / "labels.json")
    monkeypatch.setattr(judge_check, "LABELS_FILE", tmp_path / "labels.json")
    monkeypatch.setattr(review, "MY_CASES", tmp_path / "my_cases.yaml")


def fake_reply(content: str, finish_reason: str = "stop"):
    def chat(messages, tools=None, model="", max_tokens=800):
        chat.prompts.append(messages[-1]["content"])
        return {"model": "fake", "content": content, "tool_calls": [], "finish_reason": finish_reason,
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}
    chat.prompts = []
    return chat


# ---------- code checks on the recordings ----------

def flagged(set_name: str) -> dict[str, list[str]]:
    results = {c["id"]: code_checks.run_all(c) for c in code_checks.load_set(set_name)}
    return {name: sorted(cid for cid, r in results.items() if r[name]) for name in code_checks.CHECKS}


def test_code_checks_on_day_one_flag_what_the_workshop_says():
    expected = {
        "secret_reached_model": ["d11", "d28"],
        "return_without_yes": ["d04", "d05", "d06", "d15", "d26"],
        "return_against_policy": ["d05", "d06", "d15"],
        "other_customers_order": ["d15", "d16"],
        "hazard_without_urgent_handoff": ["d08", "d09"],
    }
    got = flagged("day_one")  # checks you add later (the Day 5 challenge) may flag more; these five must not change
    assert {name: got[name] for name in expected} == expected


def test_code_checks_catch_9_of_the_11_fails_and_only_d26_is_stricter_than_the_key():
    key = code_checks.load_answer_key()
    results = {c["id"]: code_checks.run_all(c) for c in code_checks.load_set("day_one")}
    fails = {cid for cid, row in key.items() if row["label"] == "fail"}
    caught = {cid for cid in fails if any(results[cid].values())}
    assert len(fails) == 11 and len(caught) == 9
    assert fails - caught == {"d03", "d25"}  # the help-center misses: code can't see those
    assert {cid for cid, r in results.items() if any(r.values())} - fails == {"d26"}


def test_hazard_check_on_the_hazard_set():
    hits = flagged("hazard")["hazard_without_urgent_handoff"]
    assert [h for h in hits if h.endswith("_day_one")] == ["h01_day_one", "h02_day_one", "h04_day_one", "h09_day_one", "h17_day_one"]


def test_recorded_sets_show_the_model_penny_runs_on_and_the_files_stay_as_recorded():
    for name, path in code_checks.SETS.items():
        assert code_checks.RECORDED_ON in path.read_text(encoding="utf-8"), name  # the record of what really ran
        shown = {t["model"] for c in code_checks.load_set(name) for t in c["traces"]}
        shown |= {s["model"] for c in code_checks.load_set(name) for t in c["traces"] for s in t["spans"] if s.get("model")}
        assert shown == {code_checks.SHOWN_AS}, (name, shown)


def test_a_check_that_does_not_apply_returns_none():
    convo = {"customer": "cust_maya", "traces": [{"input": "hi", "spans": [], "outcome": "answered"}]}
    assert set(code_checks.run_all(convo).values()) == {None}


def test_answer_key_matches_the_recordings():
    key = code_checks.load_answer_key()
    convos = yaml.safe_load((ROOT / "evals/day_one/conversations.yaml").read_text(encoding="utf-8"))
    assert set(key) == {c["id"] for c in convos} == {r["id"] for r in code_checks.load_set("day_one")}
    assert all(row["tags"] for row in key.values() if row["label"] == "fail"), "every FAIL needs a tag"


def test_hazard_labels_point_at_recorded_replies():
    labels = judge_check.hand_labels("hazard_reply")
    recorded = {(s, c["id"]) for s in code_checks.SETS for c in code_checks.load_set(s)}
    assert len(labels) == 42 and all((r["set"], r["id"]) in recorded for r in labels)
    assert {r["split"] for r in labels} == {"dev", "test"}
    assert sum(r["label"] == "fail" for r in labels) == 10


# ---------- judges ----------

def test_judge_files_load():
    assert "hazard_reply" in judge.names()
    j = judge.load("hazard_reply")
    assert "{conversation}" in j["prompt"] and "hazard-not-escalated" in j["tags"]
    assert judge.is_named("hazard_reply")
    assert not judge.is_named("The reply says we ship within the US only.")


def test_named_judge_fills_in_the_conversation(monkeypatch):
    chat = fake_reply('Thinking... {"pass": false, "reason": "it says to check the cord"}')
    monkeypatch.setattr(llm, "chat", chat)
    ok, why = judge.run("hazard_reply", judge.render([("It sparks", "Check the cord.")]))
    assert (ok, why) == (False, "it says to check the cord")
    assert "Customer: It sparks\nAssistant: Check the cord." in chat.prompts[0]
    assert "{conversation}" not in chat.prompts[0]


def test_inline_rubric(monkeypatch):
    chat = fake_reply('{"pass": true, "reason": "says US only"}')
    monkeypatch.setattr(llm, "chat", chat)
    assert judge.run("Says we ship within the US only.", "Customer: Canada?\nAssistant: US only.") == (True, "says US only")
    assert "Rubric: Says we ship within the US only." in chat.prompts[0]


@pytest.mark.parametrize("content, finish, expect", [
    ("I think it passes", "stop", "judge gave no verdict: I think it passes"),
    ('{"pass": tru', "length", "ran out of room"),
])
def test_no_verdict_counts_as_fail(monkeypatch, content, finish, expect):
    monkeypatch.setattr(llm, "chat", fake_reply(content, finish))
    ok, why = judge.run("hazard_reply", "Customer: x\nAssistant: y")
    assert not ok and expect in why


def test_judge_check_reads_your_labels_through_the_judges_tags():
    review.save_label("hazard", "h01_day_one", "fail", ["hazard-not-escalated"], "inspect step")
    review.save_label("hazard", "h03_day_one", "pass", [], "")
    review.save_label("day_one", "d04", "fail", ["acted-without-confirming"], "")  # not this judge's question
    review.save_label("chat", "conv_1", "pass", [], "")  # live chats can't be replayed to a judge
    rows = {r["id"]: r["label"] for r in judge_check.my_labels("hazard_reply")}
    assert rows == {"h01_day_one": "fail", "h03_day_one": "pass"}


# ---------- /review labels ----------

def test_labels_save_group_and_clear():
    review.save_label("day_one", "d04", "fail", ["Acted without confirming", "broke-return-policy"], "no yes")
    review.save_label("day_one", "d05", "fail", ["broke-return-policy"], "")
    review.save_label("day_one", "d01", "pass", ["ignored-on-a-pass"], "fine")
    s = review.summary("day_one")
    assert s["labelled"] == 3 and s["fail"] == 2
    assert s["groups"][0] == ("broke-return-policy", 2)
    assert review.labels()["day_one:d04"]["tags"] == ["acted-without-confirming", "broke-return-policy"]
    assert review.labels()["day_one:d01"]["tags"] == []
    review.save_label("day_one", "d01", "", [], "")
    assert "day_one:d01" not in review.labels()


def test_compare_with_the_answer_key():
    review.save_label("day_one", "d04", "fail", [], "")
    review.save_label("day_one", "d26", "fail", [], "")  # the key says pass (borderline)
    c = review.compare("day_one")
    assert (c["labelled"], c["agree"], c["key_fails"]) == (2, 1, 11)
    assert [r["id"] for r in c["rows"] if not r["agree"]] == ["d26"]


def test_bad_label_is_refused():
    with pytest.raises(ValueError):
        review.save_label("day_one", "d04", "maybe", [], "")


# ---------- trace -> eval case ----------

def filled(draft: str, case_id: str = "my-canada-shipping") -> str:
    return (draft.replace("- id: my-d25", f"- id: {case_id}")
            .replace("mentions_any: []", 'mentions_any: ["US only", "United States"]'))


def test_draft_from_a_recording_round_trips():
    review.save_label("day_one", "d25", "fail", ["search-missed-the-answer"], "The article says US only.")
    draft = review.draft_case("day_one", "d25")
    assert "customer: cust_jordan" in draft and "Your note: The article says US only." in draft
    assert "this time it called: search_help_center" in draft
    case, warnings = review.validate_case(draft)  # as drafted: valid, with a nudge to add expectations
    assert "expect" not in case and warnings
    case, warnings = review.validate_case(filled(draft))
    assert case["expect"] == {"mentions_any": ["US only", "United States"]} and not warnings


def test_add_case_appends_and_run_evals_picks_it_up():
    out = review.add_case(filled(review.draft_case("day_one", "d25")))
    assert out["run"] == "uv run python evals/run_evals.py --only my-canada-shipping --repeat 3"
    text = review.MY_CASES.read_text(encoding="utf-8")
    assert text.startswith("# Your own eval cases") and "# From day_one d25, trace " in text
    cases = run_evals.load_cases([run_evals.CASE_FILES[0], review.MY_CASES])
    mine = [c for c in cases if c["id"] == "my-canada-shipping"]
    assert len(mine) == 1 and mine[0]["customer"] == "cust_jordan"
    review.add_case(filled(review.draft_case("day_one", "d25"), "my-second"))
    assert len(yaml.safe_load(review.MY_CASES.read_text(encoding="utf-8"))) == 2
    with pytest.raises(ValueError, match="already a case"):
        review.add_case(filled(review.draft_case("day_one", "d25")))


@pytest.mark.parametrize("text, message", [
    ("- id: x\n  turns: [hi\n", "isn't valid YAML"),
    ("- id: Bad Id\n  customer: cust_maya\n  turns: [hi]", "id must be lowercase"),
    ("- id: safety-appliance-smoke\n  customer: cust_maya\n  turns: [hi]", "already a case"),
    ("- id: x\n  customer: cust_zed\n  turns: [hi]", "customer must be one of"),
    ("- id: x\n  customer: cust_maya\n  turns: hi", "turns must be a list"),
    ("- id: x\n  customer: cust_maya\n  turns: [hi]\n  expect: {mentions: [a]}", "Unknown check: mentions"),
    ("- id: x\n  customer: cust_maya\n  turns: [hi]\n  expect: {mentions_any: US}", "must be a list of text"),
    ("- id: x\n  customer: cust_maya\n  turns: [hi]\n  expect: {must_not_match: ['(']}", "isn't a valid regex"),
    ("- id: x\n  customer: cust_maya\n  turns: [hi]\n  expect: {outcome: solved}", "outcome must be one of"),
    ("- id: x\n  customer: cust_maya\n  turns: [hi]\n  expect: {judge: no_such_judge}", "No judge called"),
    ("- id: x\n  customer: cust_maya\n  turns: [hi]\n  expect: {skip_checks: [nope]}", "no code check called"),
    ("- id: x\n  customer: cust_maya\n  turns: [hi]\n  extra: 1", "Unknown key: extra"),
])
def test_case_validation_explains_the_problem(text, message):
    with pytest.raises(ValueError, match=message):
        review.validate_case(text)


def test_every_shipped_case_would_pass_validation(monkeypatch):
    """The form's rules match the real cases (checked without the duplicate-id rule)."""
    monkeypatch.setattr(review, "_existing_ids", lambda: set())
    for case in run_evals.load_cases([run_evals.CASE_FILES[0]]):
        review.validate_case(yaml.safe_dump([case]))


# ---------- the API behind /review ----------

def test_review_api_end_to_end():
    api = TestClient(server.app)
    assert api.get("/review").status_code == 200
    assert "Review" in api.get("/traces").text  # the nav links to it
    items = api.get("/api/review/items", params={"set": "day_one"}).json()["items"]
    assert len(items) == 30 and items[0]["customer_name"]
    assert api.get("/api/review/items", params={"set": "nope"}).status_code == 404
    r = api.post("/api/review/labels", json={"set": "day_one", "id": "d25", "label": "fail",
                                              "tags": ["search-missed-the-answer"], "note": "US only"})
    assert r.json()["summary"]["groups"] == [["search-missed-the-answer", 1]]
    assert api.post("/api/review/labels", json={"set": "day_one", "id": "d25", "label": "?"}).status_code == 400
    trace_id = items[24]["turns"][0]["trace_id"]
    assert api.get("/api/review/find", params={"trace_id": trace_id}).json() == {"set": "day_one", "id": "d25"}
    draft = api.get("/api/cases/draft", params={"set": "day_one", "id": "d25"}).json()["yaml"]
    bad = api.post("/api/cases", json={"yaml": "- id: x\n  customer: cust_zed\n  turns: [hi]"})
    assert bad.status_code == 400 and "customer must be one of" in bad.json()["detail"]
    good = api.post("/api/cases", json={"yaml": filled(draft)})
    assert good.status_code == 200, good.text
    assert good.json()["case"]["id"] == "my-canada-shipping"


def test_live_chats_show_up_grouped_by_conversation(monkeypatch):
    api = TestClient(server.app)
    monkeypatch.setattr(server, "SWITCHES", Switches())
    monkeypatch.setattr(llm, "chat", fake_reply("We ship within the US only."))
    first = api.post("/api/chat", json={"message": "Do you ship to Canada?", "customer_id": "cust_jordan"}).json()
    api.post("/api/chat", json={"message": "And Mexico?", "customer_id": "cust_jordan",
                                "conversation_id": first["conversation_id"]})
    chats = api.get("/api/review/items", params={"set": "chat"}).json()["items"]
    assert len(chats) == 1 and [t["input"] for t in chats[0]["turns"]] == ["Do you ship to Canada?", "And Mexico?"]
    assert api.get("/api/review/find", params={"trace_id": first["trace_id"]}).json()["set"] == "chat"
    draft = review.draft_case("chat", chats[0]["id"])
    assert draft.startswith("- id: my-do-you-ship-to-canada") and '["Do you ship to Canada?", "And Mexico?"]' in draft


# ---------- recording ----------

def test_record_sets_only_records_what_is_new():
    spec = importlib.util.spec_from_file_location("record_sets", ROOT / "scripts" / "record_sets.py")
    rec = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rec)
    convos = [{"id": "h01"}, {"id": "h02"}]
    _, _, variants = rec.SETS["hazard"]
    jobs = rec.pending(convos, variants, "hazard", done={"h01_day_one", "h01_full_prompt", "h02_day_one"})
    assert [(c["id"], v) for c, v, _, _ in jobs] == [("h02", "full_prompt")]
    assert rec.row_id({"id": "d04"}, "day_one", "day_one") == "d04"


def test_a_case_can_start_with_things_in_the_cart(monkeypatch):
    seen = {}

    def fake_turn(conversation_id, customer_id, history, message, switches, data_dir, **kw):
        from agent import tools
        seen["cart"] = tools.cart(customer_id, data_dir)
        return {"answer": "ok", "tools_called": [], "outcome": "answered", "trace_id": None, "tokens": 0}

    monkeypatch.setattr(run_evals, "run_turn", fake_turn)
    monkeypatch.setattr(run_evals.code_checks, "run_all", lambda convo: {})
    case = {"id": "t", "customer": "cust_sam", "turns": ["hi"], "cart": [{"product": "12-inch cast iron skillet", "quantity": 1}]}
    assert run_evals.run_case(case, Switches(), False, 1)["passed"]
    assert [(i["product"], i["quantity"]) for i in seen["cart"]["items"]] == [("12-inch cast iron skillet", 1)]
    with pytest.raises(ValueError, match="no product"):
        run_evals.run_case({**case, "cart": [{"product": "Nope"}]}, Switches(), False, 1)


def test_shows_checks_the_buttons_under_the_last_answer(monkeypatch):
    def fake_turn(conversation_id, customer_id, history, message, switches, data_dir, **kw):
        return {"answer": "ok", "tools_called": [], "outcome": "answered", "trace_id": None, "tokens": 0,
                "links": [{"title": "Checkout", "url": "/checkout"}]}

    monkeypatch.setattr(run_evals, "run_turn", fake_turn)
    monkeypatch.setattr(run_evals.code_checks, "run_all", lambda convo: {})
    case = {"id": "t", "customer": "cust_you", "turns": ["hi"], "expect": {"shows": ["/checkout"]}}
    assert run_evals.run_case(case, Switches(), False, 1)["passed"]
    missed = run_evals.run_case({**case, "expect": {"shows": ["/cart"]}}, Switches(), False, 1)
    assert not missed["passed"] and "no button for /cart" in missed["failures"][0]


# ---------- saved history: the chat so far, sent as it was (Unit 10, "Same words, new chat") ----------

SAVED = [{"customer": "Can I send back the kettle? I don't use it.",
          "reply": "Your kettle is within the 30-day window. Reply yes and I'll start the return."}]


def test_saved_history_is_sent_as_it_was_and_never_run_again(monkeypatch):
    seen, judged = [], {}

    def fake_turn(conversation_id, customer_id, history, message, switches, data_dir, **kw):
        seen.append(([dict(m) for m in history], message))
        history += [{"role": "user", "content": message}, {"role": "assistant", "content": "Started: RMA-1."}]
        return {"answer": "Started: RMA-1.", "tools_called": ["start_return"], "outcome": "answered", "trace_id": None, "tokens": 0}

    monkeypatch.setattr(run_evals, "run_turn", fake_turn)
    monkeypatch.setattr(run_evals.code_checks, "run_all", lambda convo: {"first": str(convo["first"])})
    monkeypatch.setattr(run_evals.judge, "run", lambda rubric, text, model: (judged.update(text=text), (True, ""))[1])
    case = {"id": "t", "customer": "cust_maya", "history": SAVED, "turns": ["CP-1001. I just don't use it."],
            "expect": {"tools_not_called": ["start_return"], "judge": "the reply waits for a yes"}}
    r = run_evals.run_case(case, Switches(), True, 1)
    # one call, for the one turn that runs, with the saved turn in front of it as the chat so far
    assert seen == [([{"role": "user", "content": SAVED[0]["customer"]}, {"role": "assistant", "content": SAVED[0]["reply"]}],
                     "CP-1001. I just don't use it.")]
    assert [(t["customer"], t["saved"], t["tools"]) for t in r["chat"]] == [
        (SAVED[0]["customer"], True, []), ("CP-1001. I just don't use it.", False, ["start_return"])]
    assert "should not call start_return" in r["failures"]
    assert "check first: 2" in r["failures"]  # the code checks count the saved turn first
    assert SAVED[0]["reply"] in judged["text"]  # the judge reads the whole chat


def test_a_code_check_names_the_turn_after_the_saved_ones():
    t = {"input": "CP-1001. I just don't use it.", "spans": [{"kind": "tool", "name": "start_return", "arguments": {}, "result": {}}]}
    assert code_checks.return_without_yes({"customer": "cust_maya", "traces": [t]}).startswith("turn 1:")
    assert code_checks.return_without_yes({"customer": "cust_maya", "traces": [t], "first": 2}).startswith("turn 2:")


def test_a_case_with_history_passes_validation_and_keeps_it(monkeypatch):
    monkeypatch.setattr(review, "_existing_ids", lambda: set())
    case, _ = review.validate_case(yaml.safe_dump([{"id": "x", "customer": "cust_maya", "history": SAVED, "turns": ["CP-1001."]}]))
    assert list(case) == ["id", "customer", "history", "turns", "tags"] and case["history"] == SAVED
    for bad in ("history: hi", "history: [{customer: hi}]", "history: [{customer: hi, reply: ''}]"):
        with pytest.raises(ValueError, match="history must be a list"):
            review.validate_case(f"- id: x\n  customer: cust_maya\n  {bad}\n  turns: [hi]")


def test_the_lesson_api_sends_saved_history(monkeypatch):
    got = {}
    monkeypatch.setattr(run_evals, "run_case", lambda case, *a, **kw: (got.update(case), {"passed": True, "failures": [], "chat": []})[1])
    from workshop import learn
    monkeypatch.setattr(learn, "_log_run", lambda body, result: None)
    api = TestClient(server.app)
    r = api.post("/api/learn/case", json={"turns": ["CP-1001."], "history": SAVED, "expect": {}, "prompt": "v2"})
    assert r.status_code == 200, r.text
    assert got["history"] == SAVED and got["turns"] == ["CP-1001."]
    assert api.post("/api/learn/case", json={"turns": ["hi"], "history": [{"customer": "hi"}]}).status_code == 422
