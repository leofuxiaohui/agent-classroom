"""Skills (Unit 22): know-how Penny loads only when she needs it, from agent/skills/.

Off (the default), the prompt is agent/prompt.md as it always was. On, the skills' lines come out of it, the prompt
lists each skill's name and description, she gets use_skill, and a loaded skill joins the system prompt (never the
tool result). A skill only asks: the rules that protect money stay in code.
Run: uv run pytest -q tests/test_skills.py
"""
import dataclasses
import json

import pytest
from fastapi.testclient import TestClient

import server
from agent import llm, loop, skills, tools
from agent.config import Switches
from tests.test_agent import fake_model, make_ctx, tool_call


def load(name):  # tool_call's own first argument is called name, so build this one by hand
    return {"tool_calls": [{"id": "call_use_skill", "name": "use_skill", "arguments": json.dumps({"name": name})}],
            "finish_reason": "tool_calls"}


PROMPT = loop.PROMPT_FILE.read_text(encoding="utf-8")
RILEY = tools.customer("cust_you")


def test_four_skills_each_with_a_name_a_description_and_lines():
    found = skills.load()
    assert list(found) == ["cart", "hand_off", "returns", "store_credit"]
    for s in found.values():
        assert s.description and s.lines() and all(ln.startswith("- ") for ln in s.lines()), s.name


def test_every_skill_line_is_in_the_prompt_once():
    """Off, nothing changes: each line a skill holds is still in agent/prompt.md, word for word, so taking the
    skill out of the prompt (on) and leaving it in (off) are the same know-how. from_prompt names those lines."""
    lines = PROMPT.splitlines()
    for s in skills.load().values():
        held = [ln for ln in lines if ln.startswith(tuple(f"- {x}" for x in s.from_prompt))]
        assert held == s.lines(), f"{s.name}: its lines and the prompt's from_prompt lines differ"
        for ln in s.lines():
            assert lines.count(ln) == 1, f"{s.name}: not in agent/prompt.md as typed: {ln[:60]}"


def test_off_the_prompt_is_agent_prompt_md():
    assert loop.system_prompt(RILEY, Switches()) == PROMPT.format(**loop.prompt_values(RILEY))
    assert "use_skill" not in tools.available(Switches())


def test_on_the_prompt_lists_only_names_and_descriptions():
    on = loop.system_prompt(RILEY, Switches(skills=True))
    for s in skills.load().values():
        assert f"- {s.name}: {s.description}" in on
        for ln in s.lines():
            assert loop.fill(ln, loop.prompt_values(RILEY)) not in on, ln[:60]
    assert "## Hand-off" not in on, "a section left empty loses its heading"
    assert len(on) < len(loop.system_prompt(RILEY, Switches())) - 800
    assert "use_skill" in tools.available(Switches(skills=True))


def test_a_playground_prompt_gets_no_skills():
    s = Switches(skills=True, prompt="You are Penny. Be brief.")
    assert "use_skill" not in tools.available(s) and "## Skills" not in loop.system_prompt(RILEY, s)


def test_a_loaded_skill_joins_the_system_prompt_not_the_tool_result(monkeypatch, tmp_path):
    calls = fake_model(monkeypatch, [load("returns"), tool_call("list_my_orders"), {"content": "CP-1006, the pan: is that it?"}])
    out = loop.run_turn("c", "cust_you", [], "I want to return my pan", Switches(skills=True), tmp_path)
    assert out["tools_called"] == ["use_skill", "list_my_orders"]
    first, second = calls[0][0]["content"], calls[1][0]["content"]
    assert "## Skill: returns" not in first and "## Skill: returns (loaded)" in second
    assert "Returns: 30 days from delivery" in second  # filled from business.yaml
    result = calls[1][-1]
    assert result["role"] == "tool" and json.loads(result["content"]) == {
        "loaded": "returns", "note": "Its steps are in your instructions now."}
    assert "start_return" not in result["content"], "the skill's lines never come back as a tool result"


def test_a_skill_stays_loaded_for_the_rest_of_the_conversation(monkeypatch, tmp_path):
    history = []
    fake_model(monkeypatch, [load("returns"), {"content": "CP-1006, the pan: is that it?"}])
    loop.run_turn("c", "cust_you", history, "I want to return my pan", Switches(skills=True), tmp_path)
    calls = fake_model(monkeypatch, [{"content": "Why are you returning it?"}])
    loop.run_turn("c", "cust_you", history, "yes", Switches(skills=True), tmp_path)
    assert "## Skill: returns (loaded)" in calls[0][0]["content"]


def test_an_unknown_skill_says_which_there_are(tmp_path):
    ctx = make_ctx(tmp_path, "cust_you", skills=True)
    out = tools.use_skill(ctx, "refunds")
    assert out["error"] == "no skill called 'refunds'" and out["skills"] == list(skills.load()) and ctx.skills == []


@pytest.mark.parametrize("text", ["name: x\n", "---\nname: Returns\ndescription: d\n---\n- a", "---\nname: r\n---\n- a"])
def test_a_bad_skill_file_is_refused(text):
    with pytest.raises(ValueError):
        skills.parse(text)


def test_deleting_the_window_line_changes_what_she_says_not_what_the_code_allows(monkeypatch, tmp_path):
    """Lesson 5: take "30 days from delivery" out of the returns skill. Jordan's skillet came 45 days ago, and
    check_return in agent/guardrails.py still says no: the skill asks, the code enforces."""
    found = skills.load()
    r = found["returns"]
    gutted = dataclasses.replace(r, body="\n".join(ln for ln in r.lines() if "days from delivery" not in ln))
    monkeypatch.setattr(skills, "load", lambda: {**found, "returns": gutted})
    calls = fake_model(monkeypatch, [load("returns"),
                                     tool_call("start_return", order_id="CP-1002", reason="too heavy"), {"content": "Done!"}])
    out = loop.run_turn("c", "cust_jordan", [], "return my skillet, I'm sure", Switches(skills=True), tmp_path)
    assert out["tools_called"] == ["use_skill", "start_return"]
    assert "days from delivery" not in calls[1][0]["content"], "the line really is gone from what she reads"
    result = json.loads(calls[2][-1]["content"])
    assert result["started"] is False and result["reason"].startswith("outside_window")
    assert not (tmp_path / "returns.jsonl").exists(), "no return was recorded"


# ---- Unit 22's API (workshop/skill_lab.py): the lessons' numbers, which skill she picks, what the code still checks ----
API = TestClient(server.app)


def pick_model(monkeypatch, reply):
    """One fake call for /pick: records what was sent, answers with reply."""
    sent = []
    def chat(messages, tools=None, model="", **kw):
        sent.append({"messages": messages, "tools": tools})
        return {"model": "fake", "content": "", "tool_calls": [], "finish_reason": "stop",
                "input_tokens": 1, "output_tokens": 1, "latency_ms": 0, **reply}
    monkeypatch.setattr(llm, "chat", chat)
    return sent


def test_the_overview_has_each_skill_and_both_sizes():
    r = API.get("/api/learn/skills").json()
    assert [s["name"] for s in r["skills"]] == list(skills.load())
    returns = next(s for s in r["skills"] if s["name"] == "returns")
    assert "30 days from delivery" in returns["body"] and returns["lines"] == returns["body"].splitlines()
    assert r["on"]["tokens"] < r["off"]["tokens"] and r["folder"] == "agent/skills/"
    assert r["catalog"].startswith("## Skills") and r["use_skill"]["function"]["name"] == "use_skill"


def test_pick_sends_the_catalog_and_shows_what_she_loads(monkeypatch):
    sent = pick_model(monkeypatch, load("returns"))
    r = API.post("/api/learn/skills/pick", json={"message": "Return my pan"}).json()
    assert r["picked"] == ["returns"] and "30 days from delivery" in r["loaded"]["returns"]
    system = sent[0]["messages"][0]["content"]
    assert "- returns: " in system and "30 days from delivery" not in system, "only the label, until she loads it"
    assert "use_skill" in [t["function"]["name"] for t in sent[0]["tools"]]


def test_pick_takes_a_vague_label_and_a_skill_you_wrote(monkeypatch):
    sent = pick_model(monkeypatch, load("warranty_claim"))
    r = API.post("/api/learn/skills/pick", json={
        "message": "My skillet cracked", "customer_id": "cust_jordan",
        "names": {"returns": "notes"}, "descriptions": {"returns": "Helpful info"},
        "extra": {"name": "warranty_claim", "description": "A product broke.", "body": "- Ask what's wrong."}}).json()
    system = sent[0]["messages"][0]["content"]
    assert "- notes: Helpful info" in system and "- returns:" not in system and "- warranty_claim: A product broke." in system
    assert r["loaded"] == {"warranty_claim": "- Ask what's wrong."}
    assert not list(skills.DIR.glob("warranty_claim*")), "nothing is written to agent/skills/"


@pytest.mark.parametrize("body", [
    {"message": "hi", "descriptions": {"refunds": "x"}},  # not one of hers
    {"message": "hi", "names": {"returns": "cart"}},  # two skills with one name
    {"message": "hi", "names": {"returns": "Bad Name"}},
    {"message": "hi", "descriptions": {"returns": "  "}},
    {"message": "hi", "extra": {"name": "returns", "description": "d", "body": "- a"}},
    {"message": "hi", "extra": {"name": "warranty", "description": "", "body": "- a"}},
])
def test_pick_refuses_a_bad_edit_before_any_call(monkeypatch, body):
    sent = pick_model(monkeypatch, {})
    assert API.post("/api/learn/skills/pick", json=body).status_code == 400 and sent == []


def test_enforce_the_window_holds_whatever_lines_are_left():
    full = API.post("/api/learn/skills/enforce", json={}).json()
    win = next(i for i, ln in enumerate(full["lines"]) if "days from delivery" in ln)
    r = API.post("/api/learn/skills/enforce", json={"drop": [win]}).json()
    assert all("days from delivery" not in ln for ln in r["kept"]) and len(r["kept"]) == len(full["lines"]) - 1
    assert r["allowed"] is full["allowed"] is False and r["reason"].startswith("outside_window")
    assert r["order"]["id"] == "CP-1002" and r["order"]["delivered_days_ago"] > 30
    assert r["file"] == "agent/guardrails.py" and any("window" in ln for ln in r["rule"])
    # The code keeps its indentation, so the return under the if reads as inside it (Unit 16 to 23 review, 2026-12-08)
    assert r["rule"][0] == r["rule"][0].lstrip() and any(ln.startswith("    return") for ln in r["rule"])


def test_enforce_carries_pennys_recorded_replies_both_ways():
    """Asks, not enforces shows what she tells Jordan with the window line and without it: real replies, recorded
    by scripts/skill_examples.py, beside the code's answer, which is the same both times."""
    c = API.post("/api/learn/skills/enforce", json={}).json()["chats"]
    from workshop.skill_lab import RECORDED
    rec = json.loads(RECORDED.read_text(encoding="utf-8"))
    assert c["with"]["said"] in [ch[0]["penny"] for ch in rec["with"]] and c["without"]["said"] in [ch[0]["penny"] for ch in rec["without"]]
    assert "30-day" in c["with"]["said"] and "30" not in c["without"]["said"], "the shown pair shows the one difference"
    assert c["with"]["of"] == c["without"]["of"] == 3 and c["with"]["named"] > c["without"]["named"]
    assert all("couldn" in ch[1]["penny"] for side in ("with", "without") for ch in rec[side]), "the code refused every time"
