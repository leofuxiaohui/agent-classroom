"""Eval arc, Unit 9 (2026-12-10; UAT.md row 562): Read & count became Write notes, and Name the groups is new."""
import re
from pathlib import Path

ERR = (Path(__file__).resolve().parent.parent / "web" / "learn" / "errors.html").read_text(encoding="utf-8")


def step(sid):
    i = ERR.index(f'{{ id: "{sid}",')
    j = ERR.find("\n      { id: ", i + 1)
    return ERR[i: j if j > 0 else len(ERR)]


def test_unit_9_has_six_lessons_with_group_after_write_notes():
    assert re.findall(r'\{ id: "(\w+)", short:', ERR) == ["why", "sample", "read", "group", "fix", "real"]


def test_write_notes_is_a_textarea_with_no_tags():
    read = step("read")
    assert "Write notes" in read and "in your own words" in read
    assert "<textarea" in ERR and 'id="ea-none"' in ERR and "const TAGS" not in ERR
    assert "Write down the first thing that went wrong, in your own words, before you name any groups." in read


def test_group_lesson_text():
    g = step("group")
    assert "If you grouped them, what would you call each group, and which would you fix first?" in g
    assert "Name each group for what she should do, with a yes-or-no question: that question is the eval you write next." in g
    assert "Group my notes" in ERR and ERR.count("<li>", ERR.index("note:", ERR.index('id: "group"'))) >= 3
    assert "mins: 5" in g and "model" not in g.lower().replace("no model", ""), "recorded, no model call"


def test_group_counts_are_the_weeks_counts():
    block = ERR[ERR.index("const WEEK_TAGS = {"): ERR.index("};", ERR.index("const WEEK_TAGS = {"))]
    final_sale = re.search(r"const FINAL_SALE = \[([^\]]*)\]", ERR).group(1)
    assert len(re.findall(r"w\d+", final_sale)) == 5
    wrong = re.search(r'"Wrong search result": \[([^\]]*)\]', block).group(1)
    yes = re.search(r'"Took an answer as a yes": \[([^\]]*)\]', block).group(1)
    assert (len(re.findall(r"w\d+", wrong)), len(re.findall(r"w\d+", yes))) == (13, 6)
    names = re.findall(r'\["([^"]+)",\s*"([^"]+\?)",\s*"([^"]+)",\s*"([^"]+)"\]', ERR[ERR.index("const GROUPS"): ERR.index("const groupOf")])
    assert [n[2] for n in names] == ["Wrong search result", "Took an answer as a yes", "Returned a final-sale item"]
    assert all(q.endswith("?") for _, q, _, _ in names)
    # What each group costs, in words (no invented numbers); chips and table appear only after Group my notes.
    assert [n[3] for n in names] == ["A sale lost", "A return she wasn't asked for", "A refund the store doesn't owe"]
    assert "<th>What it costs</th>" in ERR and 'class="ea-grp" hidden' not in ERR


def test_our_reading_shows_only_after_save_and_final_check_reaches_group():
    form = ERR[ERR.index("  function reader(el) {"): ERR.index("  // ---- 4.")]
    assert "const cmp = (id) =>" in form and "last === cur ? cmp(cur)" in form
    quiz = ERR[ERR.index("\n    quiz:"):]
    assert 'from: "group"' in quiz and 'moved: { checks: "fix" }' in ERR


def test_write_notes_note_says_what_a_good_note_is():
    assert "A good note says what she did and what was true" in step("read")
