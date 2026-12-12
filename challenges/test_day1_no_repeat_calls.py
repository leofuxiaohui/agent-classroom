"""Day 1 challenge: don't run the same tool call twice in one turn.

Sometimes a model asks for the exact same thing again: the same tool with the same arguments, in the
same turn. The repeat costs a tool call and a model call and gets it no closer to an answer. Real
agents guard against this in the loop, not in the prompt.

Make the loop notice. The second identical call in a turn must not run the tool again. The model gets
an error result instead, telling it to use the earlier result. A call with different arguments still runs.

Where: agent/loop.py, _run_tool(). Hint: remember what already ran on ctx (a set of name + arguments).
Check:  uv run python scripts/check.py 1
"""
import json

from agent import tools
from agent.config import Switches
from agent.loop import run_turn
from challenge_helpers import call, reply


def count_searches(monkeypatch) -> list[str]:
    queries = []
    real, schema = tools.KNOWLEDGE_TOOLS["search_help_center"]
    def counting(ctx, query):
        queries.append(query)
        return real(ctx, query)
    monkeypatch.setitem(tools.KNOWLEDGE_TOOLS, "search_help_center", (counting, schema))
    return queries


def test_the_same_search_runs_only_once(monkeypatch, scripted_model, tmp_path):
    queries = count_searches(monkeypatch)
    seen = scripted_model([
        reply(tool_calls=[call("search_help_center", 1, query="kettle blinking red")]),
        reply(tool_calls=[call("search_help_center", 2, query="kettle blinking red")]),  # the same again
        reply("It's boil-dry protection. Unplug it and let it cool for 15 minutes."),
    ])
    out = run_turn("c1", "cust_maya", [], "My kettle blinks red", Switches(), tmp_path)
    assert queries == ["kettle blinking red"], "the search tool ran twice for the same query"
    second = json.loads(seen[2][-1]["content"])  # what the model got back for the repeat
    assert "error" in second, "the repeat should get an error result that says to use the earlier one"
    assert out["outcome"] == "answered"
    assert out["tools_called"] == ["search_help_center", "search_help_center"], "keep both in the trace, so you can see the repeat"


def test_different_arguments_still_run(monkeypatch, scripted_model, tmp_path):
    queries = count_searches(monkeypatch)
    scripted_model([
        reply(tool_calls=[call("search_help_center", 1, query="kettle blinking red")]),
        reply(tool_calls=[call("search_help_center", 2, query="kettle boil dry")]),
        reply("Done."),
    ])
    run_turn("c1", "cust_maya", [], "My kettle blinks red", Switches(), tmp_path)
    assert queries == ["kettle blinking red", "kettle boil dry"]


def test_a_new_turn_starts_fresh(monkeypatch, scripted_model, tmp_path):
    queries = count_searches(monkeypatch)
    history = []
    for _ in range(2):  # two customer messages, each searching once
        scripted_model([reply(tool_calls=[call("search_help_center", 1, query="gift card balance")]), reply("Here's how.")])
        run_turn("c1", "cust_maya", history, "How do I check my gift card?", Switches(), tmp_path)
    assert queries == ["gift card balance", "gift card balance"], "each turn may search once"
