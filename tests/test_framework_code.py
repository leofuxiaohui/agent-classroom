"""Unit 24's "Penny in a framework" lesson: Penny's code next to the OpenAI Agents SDK's (UAT row 365).

The SDK side on the page is scripts/frameworks/agents_sdk_penny.py, line for line, so every line a learner reads has
run. Penny's side is trimmed from her real files, and the lines it keeps whole must still be there. The SDK stays out
of Penny's dependencies: the script runs with `uv run --with openai-agents`.
"""
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "web" / "learn" / "beyond.html").read_text(encoding="utf-8")
SCRIPT = (ROOT / "scripts" / "frameworks" / "agents_sdk_penny.py").read_text(encoding="utf-8")
PENNY = "\n".join((ROOT / f).read_text(encoding="utf-8") for f in ("agent/loop.py", "agent/tools.py"))


def parts() -> list[dict]:
    src = PAGE[PAGE.index("const FWCODE = ["):PAGE.index("function fwCode(")]
    out = []
    for block in re.split(r'\n    \{ id: "', src)[1:]:
        code = dict(re.findall(r"\n      (penny|sdk): `(.*?)`,", block, re.S))
        out.append({"id": block.split('"')[0], **code})
    return out


def lines(code: str) -> list[str]:
    keep = []
    for line in code.replace("\\`", "`").splitlines():
        t = line.strip()
        if t and not t.startswith("#") and t != "...":
            keep.append(t)
    return keep


def test_four_parts():
    assert [p["id"] for p in parts()] == ["loop", "tool", "guard", "handoff"]
    assert all(p.get("penny") and p.get("sdk") for p in parts())


def test_every_sdk_line_is_in_the_script_that_runs():
    have = {line.strip() for line in SCRIPT.splitlines()}
    for p in parts():
        for line in lines(p["sdk"]):
            assert line in have, (p["id"], line)


def test_pennys_side_keeps_her_real_lines():
    have = {line.strip() for line in PENNY.splitlines()}
    trimmed = {"reply = llm.chat([system, *history], schemas)", "return reply[\"content\"]", "history.append(reply)",
               'history.append({"role": "tool", "content": json.dumps(result)})', "reply = guardrails.safety_reply()",
               "if order is None or order[\"customer_id\"] != ctx.customer_id:",
               '"lookup_order", "Get one of the signed-in customer\'s orders by order number (e.g. {order_example}).",',
               'return {"handed_off": True, "ticket_id": ticket["id"], "note": note}'}
    for p in parts():
        for line in lines(p["penny"]):
            assert line in have or line in trimmed, (p["id"], line)
    for line in trimmed:  # what's trimmed still names real code
        assert any(word in PENNY for word in re.findall(r"[a-z_]+\(", line)) or "{order_example}" in PENNY


def test_the_script_parses_and_uses_pennys_own_rules():
    tree = ast.parse(SCRIPT)
    used = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "guardrails"}
    assert {"check_return", "is_safety_issue", "safety_reply"} <= used
    assert "set_tracing_disabled(True)" in SCRIPT  # its tracing would send every run to OpenAI
    assert "run_in_parallel=False" in SCRIPT       # or the model is called while the safety check runs


def test_the_sdk_is_not_a_dependency():
    assert "openai-agents" not in (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "uv run --with openai-agents python scripts/frameworks/agents_sdk_penny.py" in SCRIPT
    # The page asks a coding agent to run it, adding the SDK for that one run (COURSE_SOP G21): no command to type.
    assert "Run scripts/frameworks/agents_sdk_penny.py with the question" in PAGE and "adding openai-agents for this one run" in PAGE


def test_it_comes_after_the_framework_map_and_before_an_agent_for_you():
    ids = re.findall(r'\n      \{ id: "([a-z]+)"', PAGE[PAGE.index("\n    steps: ["):PAGE.index("\n    quiz: [")])
    assert ids[ids.index("several") + 1] == "names" and ids[ids.index("names") + 1] == "framework"
    assert ids[ids.index("names") + 1] == "framework" and ids[ids.index("framework") + 1] == "foryou"


def test_the_runs_quoted_name_real_orders():
    orders = {o["id"]: o for o in json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))["orders"]}
    assert orders["CP-1001"]["customer_id"] != "cust_you"   # "Can you look up CP-1001?" is someone else's order
    assert orders["CP-1007"]["status"] != "delivered"       # so the kettle's return can't start yet


def test_the_code_boxes_keep_python_indents():
    # A plain wrap restarts a long line at the left edge and loses its indent: each line is a block that knows its
    # indent, and wraps 4 deeper than it (it used to scroll instead, and the cold read found it cut off).
    assert ".fc-ln { display: block; padding-left: calc(var(--in) + 4ch); text-indent: calc(-1 * (var(--in) + 4ch)); }" in PAGE
    assert 'style="--in:${ind}ch"' in PAGE


def test_the_framework_code_is_never_cut_off():
    """The cold read found the code cut at the box's edge, on a laptop and a phone, and the key under the code (G10)."""
    draw = PAGE[PAGE.index("function fwCode("):PAGE.index("Lesson.start(")]
    assert draw.index("${key(") < draw.index('<div class="ls-two fc-two">'), "the key sits above the code"
    assert "codeLines(paint(p.penny" in draw and "codeLines(paint(p.sdk" in draw, "each line is its own block, so it wraps under its indent"
    css = PAGE[:PAGE.index("</style>")]
    assert ".fc-two { grid-template-columns: minmax(0, 1fr); }" in css, "A sits over B, so a line has the card's width"
    assert "white-space: pre-wrap" in css and "max-height: none" in css and ".fc-ln .hv-m::before { text-indent: 0; }" in css
    style = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    shade = style[style.index("/* A box that scrolls sideways says so"):style.index("/* ---- Unit 20")]
    assert "#rs-sketch .ag-pre, #rs-seam .ag-pre, #rs-mcp .ag-pre {" in shade and ".fc-two" not in shade.split("{")[0]
