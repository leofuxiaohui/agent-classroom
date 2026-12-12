"""Unit 13's What changed (web/learn/change.html, #diff): one Try it in story order, each thing said once.

Before 2026-12-06 it was two Try its and a wall: a line-count sentence, the cut list with its ## heading lines, the
dashboard as a 4-column table, the guess asking the Read's question again, a two-series chart with a key and a
paragraph about its thin line, and flag lines that quoted the customer the bubble above already showed (G10, I5).
UAT.md row 424; scripts/uat/what_changed_one.py."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
W = (ROOT / "web" / "learn" / "change.html").read_text(encoding="utf-8")


def step(i):
    """The text of the Lesson.start step with id i, up to the next step."""
    s = W[W.index("Lesson.start("):]
    a = s.index(f'id: "{i}"')
    return s[a:s.index("{ id:", a + 5)]


def fn(name, end):
    return W[W.index(f"function {name}"):W.index(end, W.index(f"function {name}"))]


def test_one_try_it_in_story_order():
    d = step("diff")
    assert 'lab: { kind: "compare", do: "Read what v2 cut, then guess what broke."' in d
    assert "lab: [" not in d
    # the dashboard's "ship it" first, then the cut lines, then the guess right under them
    assert 'html: `<div id="cs-better"></div><div id="cs-diff"></div><div id="cs-guess"></div>`' in d


def test_the_question_is_asked_once():
    # The Read asks it; the Try it doesn't ask it again, and the reply doesn't announce the chart under it.
    assert "What do you think broke?</p>" in step("diff")
    g = fn("guess", "async function worse")
    assert "What do you think broke" not in g and "You've read the cut lines" not in g
    assert "Now the traces" not in g and '<div class="ls-lab">Your guess</div>' in g


def test_the_dashboard_is_three_tiles_not_a_table():
    b = fn("better", "// ---- 1c.")
    assert "ls-table" not in b and "<tr>" not in b and 'class="cs-kpis"' in b and b.count("${tile(") == 3
    assert "“ship it”" in b and "Cheaper, and faster for most chats" not in b
    assert ".cs-kpis div {" in W and "var(--line)" in W[W.index(".cs-kpis div {"):][:160]


def test_the_cut_list_has_rules_only():
    d = fn("diff", "// ---- 1.")
    assert '!l.startsWith("#")' in d, "a ## heading line is no rule a student can weigh"
    assert "The week's v1 had" not in d and "lines are the same" not in d


def test_the_chart_draws_one_series():
    w = fn("worse", "// ---- 3.")
    assert "thin:" not in w and "${KEY}" not in w and "sub:" not in w and "later(" not in w
    assert "The thick bars" not in w and "<div class=\"ls-lab\">Two of v2's ${b} chats</div>" in w


def test_the_flag_line_drops_the_quote_the_bubble_shows():
    w = fn("worse", "// ---- 3.")
    assert '.replace(/\\s*\\(".*"\\)\\s*$/, "")' in w
