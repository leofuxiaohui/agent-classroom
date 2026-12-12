"""Code a learner reads, marked so it reads without Python (Units 6, 10 and 16).

- Unit 16, lesson 1: run_turn()'s code peek has a button that marks the loop's four parts like the Loop unit's picture,
  each found by its words in agent/loop.py, never a line number, and named as the picture names its nodes.
- Unit 6: the test under each rule marks the rule it calls, what must be true (each assert), and each row of a table
  of cases with its outcome, read from the column named allowed or verdict, never from a True somewhere in the row.
- Unit 10, lesson 1: a case in two colors, what you send (customer, turns) and what must be true (the expect lines).
The marking code runs here in node, as the page runs it, on the real sources.
Run: uv run pytest -q tests/test_code_marks.py
"""
import inspect
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from agent import loop
from tests import test_agent

LEARN = Path(__file__).resolve().parent.parent / "web" / "learn"
read = lambda name: (LEARN / name).read_text(encoding="utf-8")  # noqa: E731
API = TestClient(server.app)

STUB = r"""
const fs = require("fs");
const [file, from, to, call, input] = process.argv.slice(1);
const src = fs.readFileSync(file, "utf8"), code = src.slice(src.indexOf(from), src.indexOf(to));
const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const fn = new Function("esc", "input", `${code}\nreturn ${call};`);
process.stdout.write(JSON.stringify(fn(esc, JSON.parse(input))));
"""


def run_js(page, start, stop, call, data):
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    out = subprocess.run(["node", "-e", STUB, str(LEARN / page), start, stop, call, json.dumps(data)],
                         capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


# ---- Unit 16, lesson 1: run_turn() --------------------------------------------------------------------------------
FIX = read("fix.html")
PARTS = re.findall(r'\["(model|code|stop)", "(\d?)", /(.+?)/, "([^"]+)", "([^"]+)"\]', FIX)


def test_code_js_tells_the_page_when_a_peek_opens():
    js = read("code.js")
    at = js.index('document.dispatchEvent(new CustomEvent("cp:open", { detail: { box, file: d.file, name: d.name || "" } }));')
    assert js.index('<pre class="cp-src" tabindex="0">') < at < js.index("} catch (err) {", at - 2000), "after the code is drawn"


def test_the_four_parts_and_the_limit_are_named_as_the_picture_names_them():
    nodes = dict(re.findall(r'(ask|check|run|answer): \[\d+, \d+, "([^"]+)"', read("loop.html")))
    assert [(k, n, name) for k, n, _, name, _ in PARTS] == [
        ("model", "1", nodes["ask"]), ("code", "2", nodes["check"]), ("code", "3", nodes["run"]),
        ("code", "4", nodes["answer"]), ("stop", "", "The limit")]
    assert PARTS[0][4].startswith("the only line the model does") and all(p[4].startswith("your code") for p in PARTS[1:4])


def test_each_part_is_found_in_run_turn_by_its_words():
    lines = [ln.strip() for ln in inspect.getsource(loop.run_turn).splitlines()]
    for _, _, pattern, name, _ in PARTS:
        hits = [ln for ln in lines if re.search(pattern, ln)]
        assert hits, name  # the page marks the first (a solved fallback model adds a second llm.chat line)
    assert not any(re.search(PARTS[3][2], ln) for ln in lines if "safety_handoff" in ln or "llm_error" in ln), "4 is the answer only"


def test_the_marks_wait_for_a_tap_and_a_changed_loop_shows_plain():
    assert "Show the loop's four parts" in FIX and '<ul class="hv-key" hidden>' in FIX
    assert 'if (found.length !== PARTS.length) return;' in FIX and "rows.find((r) => p[2].test(r.textContent.trim()))" in FIX
    assert 'name !== "run_turn" || !box.closest("#lesson")' in FIX, "only this lesson's peek, never Kai's panel"
    assert "data-n" not in FIX[FIX.index("const markLine"):FIX.index("document.addEventListener(\"cp:open\"")], \
        "code.js numbers each line with data-n: a mark's number is a real element"


def mark_line(line, k, n, at):
    call = "(() => { const sp = { textContent: input[0], dataset: {} }; markLine(sp, input[1], input[2], new RegExp(input[3])); return sp.innerHTML; })()"
    return run_js("fix.html", "  const markLine", '  document.addEventListener("cp:open"', call, [line, k, n, at])


def test_a_number_sits_before_the_words_so_a_phone_sees_it():
    # a phone shows ~40 characters: a badge after a long line was off screen (UAT 338)
    out = mark_line("            return _finish(ctx, answer, steps=step + 1)", "code", "4", r"^return _finish\(ctx, answer\b")
    assert out.startswith('         <span class="hv-gap"><i class="hv-n" aria-hidden="true">4</i></span><mark class="hv-m" data-k="code">return _finish('), \
        "in the indent's last 3 spaces, 3ch wide: the code doesn't move"
    out = mark_line("        reply = llm.chat(ctx.messages, tools)", "model", "1", r"llm\.chat\(")
    assert out.startswith('        reply = <i class="hv-n" aria-hidden="true">1</i><mark class="hv-m" data-k="model">llm.chat('), "mid-line: added"
    assert '<mark class="hv-m" data-k="stop">' in mark_line('        with trace.span("guardrail", "max_steps"):', "stop", "", r'trace\.span\("guardrail"') \
        and "hv-n" not in mark_line('        with trace.span("guardrail", "max_steps"):', "stop", "", r'trace\.span\("guardrail"')
    assert ".hv-gap { display: inline-block; width: 3ch;" in FIX


# ---- Unit 6: the test under each rule ------------------------------------------------------------------------------
TESTS = ["test_redacts_cards_and_passwords", "test_safety_ignores_lookalikes", "test_return_rules", "test_credit_rules"]
WORD = {True: "✓ allowed", False: "✗ refused", "approved": "✓ approved", "refused": "✗ refused", "needs_person": "→ a person says yes"}


@pytest.fixture(scope="module")
def marked():
    srcs = [API.get(f"/api/learn/test?name={n}").json()["source"] for n in TESTS]
    out = run_js("guardrails.html", "  const OUT = {", "  async function testBox", "input.map(testMarks)", srcs)
    return dict(zip(TESTS, out))


def outcomes(html):
    return re.findall(r'<span class="gr-out" data-k="(\w+)">([^<]+)</span>', html)


@pytest.mark.parametrize("name, col", [("test_return_rules", 1), ("test_credit_rules", 2)])
def test_each_row_wears_its_own_outcome(marked, name, col):
    rows = getattr(test_agent, name).pytestmark[0].args[1]
    assert [w for _, w in outcomes(marked[name]["code"])] == [WORD[r[col]] for r in rows]


def test_a_true_inside_the_row_is_not_the_outcome(marked):
    code = marked["test_return_rules"]["code"]
    line = next(ln for ln in code.split("\n") if "return_started" in ln)
    assert 'True}, <mark class="hv-m" data-k="bad">False</mark>' in line and outcomes(line) == [("bad", "✗ refused")]
    credit = next(ln for ln in marked["test_credit_rules"]["code"].split("\n") if "already_credited" in ln)
    assert credit.startswith("    (5, True, ") and outcomes(credit) == [("bad", "✗ refused")], "credited is an input"


def test_every_test_marks_its_rule_and_what_must_be_true(marked):
    for name, m in marked.items():
        assert re.search(r'<mark class="hv-m" data-k="rule">guardrails\.\w+</mark>\(', m["code"]), name
        asserts = [ln for ln in m["code"].split("\n") if ln.strip().startswith("assert") or 'data-k="must">assert' in ln]
        assert asserts and all('data-k="must">assert' in ln for ln in asserts), name
        assert 'data-k="rule"' in m["key"] and 'data-k="must"' in m["key"] and "agent/guardrails.py" in m["key"]


def test_a_test_with_no_table_has_no_outcomes_in_it_or_its_key(marked):
    for name in ("test_redacts_cards_and_passwords", "test_safety_ignores_lookalikes"):
        assert outcomes(marked[name]["code"]) == [] and "gr-out" not in marked[name]["key"], name
    key = marked["test_credit_rules"]["key"]
    assert [w for _, w in outcomes(key)] == ["✓ approved", "✗ refused", "→ a person says yes"], "the key says the rows' words"


# ---- Unit 10, lesson 1: a case in two colors ------------------------------------------------------------------------
def case_marks(text, lit=""):
    out = run_js("tests.html", "  const marks = (t, lit) =>", "  const KEY =", "marks(input[0], input[1])", [text, lit])
    return [(k, line, bool(lit)) for lit, k, line in re.findall(r'<mark class="hv-m( is-lit)?" data-k="(\w+)" data-line="(\w+)">', out)]


def test_the_review_draft_marks_what_you_send_and_what_must_be_true():
    draft = API.get("/api/cases/draft?set=first_week&id=w034").json()["yaml"]
    got = case_marks(draft)
    assert [(k, line) for k, line, _ in got] == [("send", "customer"), ("send", "turns"), ("must", "expect"),
        ("must", "mentions_any"), ("must", "must_not_mention"), ("must", "tools_called"), ("must", "tools_not_called")]
    assert "# outcome" in draft, "the commented-out lines stay plain"


def test_the_line_you_just_ticked_lights_up():
    case = '- id: my-w034\n  customer: cust_maya\n  turns: ["hi"]\n  expect:\n    tools_not_called: ["start_return"]\n    asks_question: true'
    assert [line for _, line, lit in case_marks(case, "asks_question") if lit] == ["asks_question"]
    assert not any(lit for *_, lit in case_marks(case, "turns")), "only an expect line lights"
    assert 'S.redraw?.(c.checked ? CHECKS.find((x) => x[0] === c.dataset.k)[1].split(":")[0] : "")' in read("tests.html")


def test_a_shell_command_stays_plain():
    assert case_marks("uv run python evals/run_evals.py --repeat 3") == []
