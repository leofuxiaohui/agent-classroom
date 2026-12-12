"""The Loop unit, lesson 1's builders fold: the pseudocode marked 1 to 4 like the picture's four nodes.

Only line 1 (ask the model) is the model's, in the picture's model purple; 2 to 4 are your code, the harness, in its
teal. The number sits after the marked words, so a badge never pushes a line of code off its indentation.
Run: uv run pytest -q tests/test_loop_code_marks.py
"""
import re
from pathlib import Path

SRC = (Path(__file__).resolve().parent.parent / "web" / "learn" / "loop.html").read_text(encoding="utf-8")
CODE = SRC[SRC.index("const loopCode = () =>"):][:2200]


def test_the_cycle_fold_shows_the_marked_code():
    cycle = SRC[SRC.index('{ id: "cycle"'):SRC.index('{ id: "walk"')]
    assert "html: loopCode()," in cycle and "ask_the_model(prompt, chat, tools)" not in SRC


def test_each_node_has_its_number_and_only_ask_is_the_model():
    marks = re.findall(r'm\("(model|code)", (\d), "([^"]+)"\)', CODE)
    assert marks == [("model", "1", "ask_the_model(chat, tools)"), ("code", "2", "if reply has no tool request:"),
                     ("code", "4", "return reply"), ("code", "3", "run_the_tool(it)")]
    assert '[["model", 1, "ask"], ["code", 2, "check"], ["code", 3, "run"], ["code", 4, "answer"]]' in CODE
    assert "esc(NODES[id][2])" in CODE, "the key names each node as the picture does"


def test_a_number_never_pushes_code_off_its_indentation():
    assert '<pre class="ag-pre lp-code">' in CODE
    assert ".lp-code .hv-m[data-n]::before { content: none; }" in SRC and ".lp-code .hv-m[data-n]::after { content: attr(data-n);" in SRC
    assert ".lp-code .hv-m { margin-left: -2px; }" in SRC
    assert '${n ? ` data-n="${n}"` : ""}' in CODE, "a mark with no number gets no empty badge"


def test_the_colors_are_the_pictures():
    # the colors come from the one list in web/style.css (tests/test_marks.py)
    css = (Path(__file__).resolve().parent.parent / "web" / "style.css").read_text(encoding="utf-8")
    assert ':is(.hv-m, .gr-out)[data-k="model"], :is(.hv-m, .gr-out)[data-k="send"] { background: #f3e8ff; color: #6b21a8; }' in css
    assert ':is(.hv-m, .gr-out)[data-k="rule"], :is(.hv-m, .gr-out)[data-k="code"] { background: #ccfbf1; color: #115e59; }' in css


def test_no_code_line_is_too_long_for_a_phone():
    pre = CODE[CODE.index('<pre class="ag-pre lp-code">'):CODE.index("</pre>")]
    plain = re.sub(r'\$\{m\("\w+", \d, "([^"]+)"\)\}', r"\1 N", pre.split(">", 1)[1])
    assert max(len(ln) for ln in plain.splitlines()) <= 42, max(plain.splitlines(), key=len)
