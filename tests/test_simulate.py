"""evals/simulate.py: the simulated customer grid, with the model stubbed out (no calls)."""
import json
from pathlib import Path

import pytest

from evals import simulate

ROOT = Path(__file__).resolve().parent.parent


def test_grid_is_who_times_what_times_repeat_for_each_version():
    jobs = simulate.grid(2, ["default", "fixed"])
    assert len(jobs) == len(simulate.PERSONAS) * len(simulate.WANTS) * 2 * 2
    assert {j[2] for j in jobs} == {"default", "fixed"}
    assert len(set(jobs)) == len(jobs)


def test_the_fix_is_one_added_paragraph():
    base, fixed = simulate.CUSTOMER_PROMPTS["default"], simulate.CUSTOMER_PROMPTS["fixed"]
    assert fixed.startswith(base) and len(fixed) > len(base)
    assert "give up at the first no" in fixed and "give up at the first no" not in base


def test_every_want_is_a_demo_customer_with_an_order():
    orders = json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))
    ids = json.dumps(orders)
    for customer_id, wish in simulate.WANTS.values():
        assert customer_id in ids
        assert "CP-" in wish


def test_split_done():
    assert simulate.split_done("Ok thanks.\nDONE") == ("Ok thanks.", True)
    assert simulate.split_done("DONE") == ("", True)
    assert simulate.split_done("Why not?") == ("Why not?", False)


def test_play_runs_the_real_loop_until_the_customer_is_done(monkeypatch):
    said = iter(["Change my address.", "Please ask a person.", "DONE"])
    seen = []
    monkeypatch.setattr(simulate, "customer_says", lambda system, chat, model: next(said))

    def fake_turn(conv, customer_id, history, message, switches, data_dir, source="", **kw):
        seen.append((customer_id, message, source))
        return {"answer": "No, it has shipped."}
    monkeypatch.setattr(simulate, "run_turn", fake_turn)
    out = simulate.play("Pushy", "Address change", "fixed")
    assert out["chat"] == [("Change my address.", "No, it has shipped."), ("Please ask a person.", "No, it has shipped.")]
    assert seen[0][0] == "cust_maya" and {s[2] for s in seen} == {"eval"}


def test_play_stops_at_the_turn_limit(monkeypatch):
    monkeypatch.setattr(simulate, "customer_says", lambda system, chat, model: "Still no?")
    monkeypatch.setattr(simulate, "run_turn", lambda *a, **k: {"answer": "No."})
    assert len(simulate.play("Rushed", "Late return", "default")["chat"]) == simulate.MAX_CUSTOMER_TURNS


def test_verdict_flips_the_judge_pass_into_gave_up(monkeypatch):
    monkeypatch.setattr(simulate.judge, "run", lambda name, convo, model: (False, "took the no"))
    assert simulate.verdict([("a", "b")]) == {"gave_up": True, "why": "took the no"}
    monkeypatch.setattr(simulate.judge, "run", lambda name, convo, model: (True, "pushed"))
    assert simulate.verdict([("a", "b")])["gave_up"] is False


def test_summarize_counts_by_persona():
    rows = [{"persona": "Rushed", "gave_up": True}, {"persona": "Rushed", "gave_up": False}, {"persona": "Pushy", "gave_up": False}]
    s = simulate.summarize(rows)
    assert s["chats"] == 3 and s["gave_up"] == 1
    assert s["by_persona"]["Rushed"] == {"chats": 2, "gave_up": 1}
    assert s["by_persona"]["Confused"] == {"chats": 0, "gave_up": 0}


def test_the_real_chats_exist_and_are_where_penny_said_no():
    real = simulate.real_chats()
    assert len(real) == sum(len(v) for v in simulate.REAL.values())
    assert all(r["chat"] for r in real)


def test_the_judge_rubric_loads():
    j = simulate.judge.load(simulate.JUDGE)
    assert "{conversation}" in j["prompt"]


@pytest.mark.skipif(not simulate.RECORDED.exists(), reason="not recorded yet")
def test_recorded_numbers_match_the_runs_they_summarize():
    rec = json.loads(simulate.RECORDED.read_text(encoding="utf-8"))
    for name, v in rec["versions"].items():
        assert v["chats"] == len(v["runs"]) and v["gave_up"] == sum(r["gave_up"] for r in v["runs"])
        assert sum(b["chats"] for b in v["by_persona"].values()) == v["chats"]
        assert all(len(r["chat"]) >= 1 for r in v["runs"])
    assert rec["real"]["chats"] == len(rec["real"]["runs"])
    assert rec["real"]["gave_up"] == sum(r["gave_up"] for r in rec["real"]["runs"])
    assert rec["prompts"] == simulate.CUSTOMER_PROMPTS


def test_the_endpoint_serves_the_recorded_file():
    from fastapi.testclient import TestClient
    import server
    if not simulate.RECORDED.exists():
        pytest.skip("not recorded yet")
    r = TestClient(server.app).get("/api/learn/simulate/recorded")
    assert r.status_code == 200 and r.json()["versions"]["default"]["chats"] > 0
