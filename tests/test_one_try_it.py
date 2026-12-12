"""Widgets trimmed after the words pass (2026-11-29): one thing per Try it, and the store's own cast."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEARN = ROOT / "web" / "learn"


def page(unit: str) -> str:
    return (LEARN / f"{unit}.html").read_text(encoding="utf-8")


def lesson(unit: str, lesson_id: str) -> str:
    s = page(unit)
    start = s.index(f'{{ id: "{lesson_id}",')
    nxt = s.find("\n      { id: ", start + 10)
    return s[start:nxt if nxt > 0 else len(s)]


def test_tools_leaves_the_step_through_to_the_loop_unit():
    # Tools' second Try it stepped through Maya's kettle turn, as Loop's "Step through a turn" did; that one was cut too
    # (2026-12-07, row 449), so the Note points at Loop's first lesson, which draws the harness.
    body = lesson("tools", "halves")
    assert '"step through"' not in body and "seqDiagram" not in page("tools") and "/api/agent/run" not in page("tools")
    assert 'link(5, "Unit 5, lesson 1", "cycle")}' in body
    assert '{ id: "cycle"' in page("loop"), "the lesson it points to is still there"
    # the Note says what the harness is, in a few words; Loop's first lesson draws it.
    assert '<b>harness</b>, the code around it' in body
    cycle = lesson("loop", "cycle")
    assert "An agent is a model plus a harness" in cycle
    assert ".sq-row" not in (ROOT / "web" / "style.css").read_text(encoding="utf-8"), "no styles left for a widget that's gone"


def test_search_is_one_try_it_with_a_tab_per_stage():
    body = lesson("vectors", "search")
    assert body.count('kind: "edit and run"') == 1 and 'role="tablist"' in body
    s = page("vectors")
    stages = s.split("const STAGES = [", 1)[1].split("];", 1)[0]
    assert stages.count("[") == 3 and '"tk"' in stages and '"rx"' in stages and '"sc"' in stages
    run = s.split("function search(el) {", 1)[1].split("\n  }\n", 1)[0]
    assert "tokens(el, q); rarity(el, q); scores(el, q);" in run, "every stage runs on the one question"


def test_the_long_chat_is_a_customer_of_the_store():
    # Riley, Maya, Jordan and Sam are the store's customers; Jordan really did order a skillet.
    import json
    mem = page("memory")
    assert "Priya" not in mem and "I'm Jordan. I ordered the cast iron skillet" in mem
    assert '<div id="tr-box"></div>' in mem and mem.count('id="tr"') == 1, "the box and its slider had the same id"
    data = json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))
    items = [str(o.get("items") or o.get("item")) for o in data["orders"] if o.get("customer_id") == "cust_jordan"]
    assert any("skillet" in i for i in items)
