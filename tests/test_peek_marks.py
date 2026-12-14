"""Marks on the code peeks (web/learn/code.js CP_MARKS), and the code they point at (UAT row 354).

A unit lists the lines its lesson talks about; code.js marks them when the peek opens, by their words, never a line
number. These tests keep the marks and the real code in step: if the code changes, a mark would go missing and the
peek would show plain, so the test fails first.
"""
import re
from pathlib import Path

import yaml

from workshop import challenges, learn

ROOT = Path(__file__).resolve().parent.parent
CODE = (ROOT / "web" / "learn" / "code.js").read_text(encoding="utf-8")
GR = (ROOT / "web" / "learn" / "guardrails.html").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
LEARN = ROOT / "web" / "learn"


def _source(path: str, name: str) -> str:
    text = (ROOT / path).read_text(encoding="utf-8")
    start = text.index(f"def {name}(")
    end = text.find("\ndef ", start + 1)
    return text[start:end if end > 0 else None]


def test_code_js_reads_the_marks_a_unit_lists():
    assert "window.CP_MARKS" in CODE and "window.CodePeek" in CODE
    # a missing row leaves the code plain, never half marked
    assert "if (!got.length && !w.opt) return;" in CODE
    # the key sits above the code, inside the peek
    assert 'pre.before(keyList(key))' in CODE
    for kind in ("rule", "hit", "no", "ok"):
        assert f':is(.hv-m, .gr-out)[data-k="{kind}"]' in CSS, kind  # the one list (tests/test_marks.py)
    assert ".cp-peek .hv-m.hv-on" in CSS


def test_guardrails_lists_both_peeks():
    assert GR.count("(window.CP_MARKS ||= []).push(") == 2
    assert 'file: "business.yaml", when: (box) => box.previousElementSibling?.id === "hz-words"' in GR
    assert 'file: "agent/guardrails.py", name: "check_return"' in GR
    # each Try it marks the peek afresh after it runs
    assert GR.count("window.CodePeek?.again(") == 2


def test_check_return_rules_match_the_code_and_the_try_it():
    src = _source("agent/guardrails.py", "check_return")
    said_no = re.findall(r'return False, f?"(\w+):', src)
    rules = re.findall(r'\["(\w+)", /\^if ', GR)
    listed = re.findall(r'<li data-r="(\w+)">', GR.split('id="rt-rules"')[1].split("</ol>")[0])
    assert rules == listed == ["not_found", "already_started", "not_delivered", "third_party", "outside_window"]
    # the five, in this order, among the code's rules (a challenge's solution may add one, like final_sale)
    assert [r for r in said_no if r in rules] == rules
    # every rule's if line, as the marks find it (trimmed, from its first word)
    ifs = [line.strip().split(":")[0][:28] for line in src.splitlines() if line.strip().startswith("if ")]
    want = ['if order is None or order["c', 'if order.get("return_started', 'if order["status"] != "deliv',
            'if order["purchased_from"] n', 'if order["delivered_days_ago']
    assert [i for i in ifs if i in want] == want
    assert 'return True, "eligible"' in src


def test_the_safety_list_is_one_block_the_marks_can_find():
    text = (ROOT / "business.yaml").read_text(encoding="utf-8")
    block = text.split("\nsafety_phrases:\n", 1)[1].split("\n\n", 1)[0].splitlines()
    assert all(line.startswith("  - ") for line in block), block
    words = [line[4:] for line in block]
    assert words == yaml.safe_load(text)["safety_phrases"] and len(words) == 16


def test_code_the_peeks_show_names_no_day():
    """The course has units, not days: the comments a peek shows say which challenge or eval case, not "Day 4"."""
    files = ["business.yaml", "evals/bosses.yaml", "evals/run_evals.py", "evals/report.py", "agent/helpdesk.py",
             "agent/config.py", "agent/tools.py", "agent/guardrails.py", "workshop/learn.py", "stores/_starter/cases.yaml"]
    for f in files:
        text = (ROOT / f).read_text(encoding="utf-8")
        assert not re.search(r"\bDay \d", text), f


# ---- web/learn/marks.js: the course's marks, each checked against the code it points at ---------------------------
MARKS = (ROOT / "web" / "learn" / "marks.js").read_text(encoding="utf-8")
# Load marks.js the way the page does, then find each row in the code as code.js would: a peek's rows on trimmed lines
# (after: only below that line, up to a blank one), a page's rows anywhere in its text.
STUB = r"""
const fs = require("fs"), data = JSON.parse(fs.readFileSync(0, "utf8"));
global.window = {}; global.location = { pathname: "/learn/x", hash: "" };
eval(fs.readFileSync(process.argv[1], "utf8"));
const val = (x) => (typeof x === "function" ? x() : x) || [];
const out = [];
for (const s of window.CP_MARKS) {
  const bad = [], id = s.pre ? `pre ${s.pre}` : `${s.file} ${s.name || ""}`;
  if (s.pre) {
    const texts = data.pres[s.pre];
    if (!texts) { out.push({ id, bad: ["no source for this pre"] }); continue; }
    for (const t of texts) {
      if (!t.trim().startsWith(s.pre)) bad.push(`doesn't start with ${s.pre}`);
      for (const w of val(s.rows)) if (!w.opt && !new RegExp(w.at.source, "g").test(t)) bad.push(`no ${w.at}`);
      // a mark is for a line of the body: none lands on the def line, which names the function (lookup_order once took
      // the "where it reads" mark, from inside its own name)
      const head = t.trim().split("\n")[0];
      if (head.startsWith("def ")) for (const w of val(s.rows)) if (new RegExp(w.at.source).test(head)) bad.push(`${w.at} marks the def line`);
    }
  } else {
    const src = data.peeks[`${s.file}|${s.name || ""}`];
    if (src == null) { out.push({ id, bad: ["no source"] }); continue; }
    const rows = src.split("\n").map((l) => l.trim());
    for (const w of val(s.rows)) {
      let pool = rows;
      if (w.after) { const i = rows.findIndex((r) => w.after.test(r)); pool = i < 0 ? [] : rows.slice(i + 1); const e = pool.findIndex((r) => !r); if (e >= 0) pool = pool.slice(0, e); }
      if (!w.opt && !pool.some((r) => w.at.test(r))) bad.push(`no ${w.at}`);
    }
    if (s.top && !rows.some((r) => s.top.test(r))) bad.push(`no top ${s.top}`);
  }
  for (const x of val(s.key)) if (!["rule", "hit", "no", "ok", undefined].includes(x.k) || !x.text) bad.push(`bad key ${JSON.stringify(x)}`);
  out.push({ id, bad, when: typeof s.when });
}
console.log(JSON.stringify(out));
"""


def _pres():
    """The code each in-page mark is for, as the lesson builds it."""
    connect = (LEARN / "connect.html").read_text(encoding="utf-8")
    not_found = re.search(r"const NOT_FOUND = `([^`]*)`", connect).group(1)
    # the seam draws one body and swaps line 2's call: each backend is the body with its call filled in (2026-12-13)
    body = re.search(r"const lookupBody = \(call\) => `(def lookup_order[^`]*)`", connect).group(1)
    calls = re.findall(r'call: "([^"]+)"', connect.split("const BACKENDS = {", 1)[1].split("\n  };", 1)[0])
    backends = [body.replace("${call}", c).replace("${NOT_FOUND}", not_found) for c in calls]
    sketch = re.search(r"const SKETCH = `([^`]*)`", connect).group(1)
    return {"def add_to_cart": [_source("agent/tools.py", "add_to_cart")], "def lookup_order": backends,
            "ORDERS_URL": [sketch], "You are {assistant_name}": [(ROOT / "agent" / "prompt.md").read_text(encoding="utf-8")]}


def test_every_course_mark_finds_its_lines():
    import json, shutil, subprocess
    import pytest
    from fastapi.testclient import TestClient
    import server
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    client = TestClient(server.app)
    peeks = {}
    for file, name in re.findall(r'file: "([^"]+)"(?:, name: "([^"]+)")?', MARKS):
        d = client.get("/api/learn/code", params={"file": file, "name": name}).json()
        peeks[f"{file}|{name}"] = d["source"]
    pres = _pres()
    assert len(pres["def lookup_order"]) == 2  # a JSON file and an order API
    out = subprocess.run(["node", "-e", STUB, str(LEARN / "marks.js")], input=json.dumps({"peeks": peeks, "pres": pres}),
                         capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert out.returncode == 0, out.stderr
    got = json.loads(out.stdout)
    assert len(got) == 55, len(got)  # 32 whole files, 19 names (check_return 4 times, chat 3, run_turn and drop_orders 2), 4 pres
    assert all(g["when"] == "function" for g in got)
    assert [g for g in got if g["bad"]] == []


def test_course_marks_name_real_lessons():
    for unit, lesson in set(re.findall(r'\["(\w+)", "([\w-]+)", (?:"(?:Try it|Takeaway|For builders|Read)"|blk)', MARKS)):
        page = (LEARN / f"{unit}.html").read_text(encoding="utf-8")
        assert f'{{ id: "{lesson}", short:' in page, (unit, lesson)
    # the page loads them before code.js, which reads them when a peek opens
    srv = (ROOT / "server.py").read_text(encoding="utf-8")
    assert srv.index('asset("learn/marks.js")') < srv.index('asset("learn/code.js")')


def _literal(src: str, at: int) -> str:
    """The JS string that opens at src[at]: a "..." one, or a `...` one with ${...} in it, nested ones too."""
    if src[at] == '"':
        return re.match(r'"((?:[^"\\]|\\.)*)"', src[at:]).group(1)
    stack, i = ["`"], at + 1
    while stack:
        c, top = src[i], stack[-1]
        if c == "\\":
            i += 2; continue
        if top == "`":
            if c == "`":
                stack.pop()
            elif src.startswith("${", i):
                stack.append("${"); i += 1
        elif c == "`":
            stack.append("`")
        elif c == "{":
            stack.append("{")
        elif c == "}":
            stack.pop()
        i += 1
    return src[at + 1:i - 1]


def _block(page: str, lesson: str, blk: str) -> str:
    """What a lesson writes into one block: the Takeaway's note and idea, the For builders fold's html. A Try it's
    words come from widget code outside the lesson, so for it, for a block a widget fills (an empty <div id>) and for one
    written another way, the whole page."""
    keys = {"Takeaway": ("note", "idea"), "For builders": ("html",)}.get(blk)
    start = page.find(f'{{ id: "{lesson}", short:')
    if not keys or start < 0:
        return page
    nxt = re.compile(r'\{ id: "[\w-]+", short:').search(page, start + 1)
    step = page[start:nxt.start() if nxt else None]
    if blk == "For builders":
        step = step[step.find("builders:"):] if "builders:" in step else ""
    found = [_literal(step, m.end()) for k in keys for m in [re.search(rf"(?m)^\s*{k}: (?=[`\"])|[{{,] {k}: (?=[`\"])", step)] if m]
    text = " ".join(found)
    return page if not found or re.search(r'<(\w+) id="[^"]+"></\1>', text) else text


def test_block_reads_one_lessons_takeaway_and_fold():
    gr, host = GR, (LEARN / "host.html").read_text(encoding="utf-8")
    assert "lookup_order" in _block(gr, "trick", "Takeaway") and "check_return" not in _block(gr, "trick", "Takeaway")
    assert "docs/HOSTED.md" in _block(host, "host", "For builders") and "/shop" not in _block(host, "host", "For builders")
    assert "${link(" in _block(gr, "trick", "Takeaway")  # a ${...} inside the note doesn't end it
    assert _block(gr, "trick", "Try it") == gr
    tests_page = (LEARN / "tests.html").read_text(encoding="utf-8")
    assert _block(tests_page, "run", "For builders") == tests_page  # its fold is a widget's mount


def test_every_course_mark_still_has_its_chip():
    """A lesson that drops a file's name drops its chip, and the mark marks nothing (row 358 caught Unit 12's ALERTS
    and Unit 14's limits table a week late). Each file mark's block still names the file in code: a Takeaway's note
    or a fold's html in that lesson, since a page-wide look missed Guardrails' trick Takeaway and Host's dropping
    drop_orders() and docs/HOSTED.md while another lesson on the page kept them (2026-12-13)."""
    rows = re.findall(r'\["(\w+)", "([\w-]+)", "([^"]+)", \{ file: "([^"]+)"(?:, name: "([^"]+)")?', MARKS)
    for blks, unit, lesson, file, name in re.findall(
            r'\.\.\.\[([^\]]+)\]\.map\(\(blk\) => \["(\w+)", "([\w-]+)", blk, \{ file: "([^"]+)"(?:, name: "([^"]+)")?', MARKS):
        rows += [(unit, lesson, b, file, name) for b in re.findall(r'"([^"]+)"', blks)]
    assert len(rows) > 20, rows
    for unit, lesson, blk, file, name in rows:
        page = _block((LEARN / f"{unit}.html").read_text(encoding="utf-8"), lesson, blk)
        # a challenge's brief sits in its lesson's For builders fold too (workshop/challenges.py)
        page += "".join(str(challenges.for_page(d)) for d, at in learn.CHALLENGE.items() if at == (unit, lesson))
        # web/learn/code.js makes a chip of the file's name, or of a function's, [module.]name[()], and finds its file
        if name:
            assert re.search(rf"<code>[\w.]*{re.escape(name)}(\(\))?</code>", page), f"{unit}#{lesson} {blk}: no <code>{name}</code> left for its mark"
        else:
            assert f"<code>{file}</code>" in page, f"{unit}#{lesson} {blk}: no <code>{file}</code> left for its mark"
