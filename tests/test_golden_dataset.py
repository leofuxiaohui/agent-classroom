"""Every failure found in prod joins the eval cases you rerun on each change, and the course calls that set the
golden dataset (COURSE_SOP G9). Unit 10's last lesson teaches which chats join it, Units 12 and 13 point back to it,
and the glossary defines it, so a student can look it up.
Run: uv run pytest -q tests/test_golden_dataset.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return (ROOT / p).read_text(encoding="utf-8")


def test_monitoring_feeds_the_golden_dataset():
    # Watch your Penny's Note said it again; the review of Units 0 to 15 (2026-12-07) cut that bullet, so Unit 10,
    # lesson 4's idea says it once.
    assert "<b>golden dataset</b>" not in read("web/learn/watch.html")
    assert 'idea: "A new failure joins the climbing lane; once it passes every run it moves to must stay green, which never drops an eval case."' in read("web/learn/tests.html")


def test_a_change_reruns_it_and_a_rollback_adds_to_it():
    t = read("web/learn/change.html")
    assert "joins your <b>golden dataset</b>: run the whole set on each change" in t
    assert "then add the failure to your golden dataset" in t


def test_the_glossary_defines_it():
    assert "| **Golden dataset** |" in read("GLOSSARY.md")


def golden():
    t = read("web/learn/tests.html")
    return t, t[t.index('{ id: "golden",'): t.index("\n    quiz:")]


def test_golden_dataset_follows_maya_s_case_and_did_it_happen_ends_the_unit():
    """COURSE_SOP G13: lessons on one case stay together, and the unit ends on the lead into Unit 11."""
    t, g = golden()
    ids = re.findall(r'\{\s*id:\s*"([\w-]+)",\s*short:', t)
    assert ids == ["what", "draft", "redgreen", "run", "saved", "golden"], ids  # 2026-12-11 (course-wide review): How sure is 3 of 3?
    # is part of Run it again, and Fix or test? and Did it happen? moved to Unit 11, so the unit ends on the golden dataset.
    # 2026-12-22: the unit opens on What is an eval?, before Maya's case.
    # 2026-12-14: Multi-turn evals (saved) follows Run it again: the same case, its replies replayed or saved
    j = read("web/learn/judge.html")
    assert re.findall(r'\{\s*id:\s*"([\w-]+)",\s*short:', j) == ["kinds", "need", "rubric", "labels", "break", "decide", "record"]
    assert 'moved: { sure: "run", kinds: "/learn/judge#kinds", record: "/learn/judge#record" }' in t
    assert "<b>golden dataset</b>" in g, "its Read names the set"
    assert "golden dataset" in re.search(r'\n    can: \[(.*?)\],\n', t, re.S).group(1), "the Intro's goals say so too"
    assert 'from: "golden"' in t, "the Final check reaches the lesson"


def test_the_sorter_holds_one_chat_to_add():
    """Sam's final-sale mugs earn a case: nothing in evals/cases.yaml sends a final-sale return. Maya's w056 is w034
    again, and a signal on a good chat or an outage isn't a failure of Penny's. Each answer follows from the two
    questions: wrong with no case failing on it is Add, wrong with one that does is Already covered, else Not a case."""
    t, _ = golden()
    ch = t[t.index("const CH = ["): t.index("function golden(")]
    rows = re.findall(r'\{ id: "(w\d{3})".*?wrong: (true|false), (?:have: (true|false), )?ans: "(add|have|not)"', ch, re.S)
    assert [(i, a) for i, _, _, a in rows] == [("w018", "add"), ("w056", "have"), ("w017", "not"), ("w050", "not")], rows
    for i, wrong, have, a in rows:
        assert a == ("not" if wrong == "false" else "have" if have == "true" else "add"), (i, "the answer follows from the two questions")
    assert "CP-1005" not in read("evals/cases.yaml"), "a shipped case sends Sam's mugs now: w018 is no longer the one to add"


def test_each_chat_is_its_own_words():
    """Each chat's bubbles quote the week's recorded chat (a … marks a cut), so the Try it shows the customer's and
    Penny's own words (bold dropped), not a sentence about them (COURSE_SOP G10)."""
    week = {}
    for line in read("evals/first_week/traces.jsonl").splitlines():
        if line.strip():
            r = json.loads(line); week[r["id"]] = json.dumps(r, ensure_ascii=False).replace("**", "")
    t, _ = golden()
    ch = t[t.index("const CH = ["): t.index("function golden(")]
    chats = re.findall(r'\{ id: "(w\d{3})".*?chat: \[(.*?)\]\],', ch, re.S)
    assert [c for c, _ in chats] == ["w018", "w056", "w017", "w050"]
    for cid, chat in chats:
        said = re.findall(r'\["[cp]", "((?:[^"\\]|\\.)*)"', chat)
        assert said and cid in week, cid
        for s in said:
            for part in [x.strip() for x in s.split("…") if len(x.strip()) > 8]:
                assert part in week[cid], f"{cid}: {part!r} isn't in its recorded chat"


def test_the_lesson_reads_without_code():
    """The course needs no code (COURSE_SOP C11), and a press shows its result where you are (G11): the Read names
    no file and no case id, the task line gives the two questions to pick by, and the set card sits above the chats
    with no command in it. The Try it is no text wall (G10): one chat at a time behind a tab, drawn as bubbles, the
    two questions as Yes/No steps, the week said once, and no "What happened:" sentence or quoted lines."""
    t, g = golden()
    body = re.search(r'body: \(\) => `(.*?)`,', g, re.S).group(1)
    assert "<code>" not in body and ".yaml" not in body and "my-w034" not in body, body
    assert "did Penny get it wrong, and would a case you already have fail on it?" in g
    fn = t[t.index("const CH = ["): t.index("Lesson.start({")]
    assert fn.index('id="ft-gs"') < fn.index('class="gd-tabs ls-pick"') < fn.index('id="gd-at"'), "the set card, then the tabs, then one chat"
    assert "run_evals" not in fn and ".yaml" not in fn, "no command or file name in the Try it"
    assert "What happened:" not in fn and "<i>“" not in fn, "a chat is drawn, not quoted and told"
    assert '"Did Penny get it wrong?"' in fn and '"Would a case you already have fail on it?"' in fn
    assert fn.count("before v1's fix") == 1 and "14:00" not in fn, "the week is said once, not on each tab"
    assert 'have: "Already covered"' in fn


def test_kinds_of_check_leaves_the_loop_to_it():
    t, _ = golden()
    assert "Write an eval case for each failure you've found" not in t


def test_the_add_verdict_says_the_set_grew():
    # G11: by the time Sam's second question is answered, the set card above can be scrolled past (laptop, 2026-12-04),
    # so the verdict, where the student is, says the case joins the set and its number.
    src = (ROOT / "web" / "learn" / "tests.html").read_text(encoding="utf-8")
    row = re.search(r'\{ id: "w018".*?why: [`"]([^`"]+)[`"]', src, re.S)
    assert row and "joins your golden dataset above as case ${SHIPPED + 2}" in row.group(1)


def test_each_question_s_number_wraps_with_its_words():
    # F3: on a phone (2026-12-04) question 2 wrapped as a whole and left its number on a line alone. The number and
    # the words are one group, so they wrap together; scripts/uat/golden_lesson.py (row 396) measures it.
    src = (ROOT / "web" / "learn" / "tests.html").read_text(encoding="utf-8")
    assert '<b class="gd-qt"><span class="gd-n">${n}</span><span>${text}</span></b>' in src
    assert re.search(r"\.gd-qt \{ display: flex;", src)


def test_a_cut_bubble_opens_to_penny_s_whole_recorded_reply():
    """A learner asked to see the full text: a … cut hid Penny's "Please reply yes to go ahead." in Sam's chat, the
    words that show her slip is the final-sale return and not a missing yes. Each cut bubble of Penny's ends in …
    and the course's Show all (COURSE_SOP F10), and FULL holds her whole replies, word for word as recorded, in order """
    week = {}
    for line in read("evals/first_week/traces.jsonl").splitlines():
        if line.strip():
            r = json.loads(line); week[r["id"]] = [t["answer"] for t in r["traces"]]
    t, _ = golden()
    full = t[t.index("const FULL = {"): t.index("const OUT = {")]
    got = {k: json.loads(f"[{v}]") for k, v in re.findall(r'\n    (w\d{3}): \[(.*)\],', full)}
    assert set(got) == {"w018", "w056", "w017"}, got.keys()
    for cid, replies in got.items():
        assert replies == week[cid][:len(replies)], cid
    ch = t[t.index("const CH = ["): t.index("function golden(")]
    for cid, chat in re.findall(r'\{ id: "(w\d{3})".*?chat: \[(.*?)\]\],', ch, re.S):
        penny = re.findall(r'\["p", "((?:[^"\\]|\\.)*)"', chat)
        assert len(penny) == len(got.get(cid, [])), f"{cid}: a Show all for each of Penny's bubbles"
        assert all("…" in s for s in penny), f"{cid}: a cut bubble says so with …"
    assert 'data-whole="${k}" aria-expanded=' in t and '"Show less ▴" : "Show all ▾"' in t
    assert "data-more" not in t[t.index("const FULL"):t.index("Lesson.start(")], "lesson.js's Show all owns data-more"


# ---- Unit 10's two lanes and Unit 13's gate quote numbers; they come from the repo and each other ----
def _num(src, name):
    return int(re.search(rf"\b{name} = (\d+)", src).group(1))


def test_the_shipped_case_count_is_the_number_of_cases_in_the_repo():
    cases = read("evals/cases.yaml")
    n = len(re.findall(r"^- id:", cases, re.M))
    assert _num(read("web/learn/tests.html"), "SHIPPED") == n


def test_unit_13_gate_reads_the_same_lanes_as_unit_10():
    t, c = read("web/learn/tests.html"), read("web/learn/change.html")
    shipped, steady, shaky = _num(t, "SHIPPED"), _num(t, "STEADY"), _num(t, "SHAKY")
    assert shipped == steady + shaky
    g = re.search(r"const GATE = \{ cases: (\d+), green: (\d+), climbing: (\d+) \}", c)
    cases, green, climbing = map(int, g.groups())
    assert cases == shipped + 2          # plus Maya's kettle case and Sam's mugs case
    assert green == steady + 1           # the kettle case is green on v1
    assert climbing == shaky + 1         # Sam's mugs case starts climbing
    assert cases == green + climbing


def test_fix_or_test_gives_each_way_a_right_example():
    t = read("web/learn/judge.html")
    sort = t[t.index("const SORT = ["):t.index("function sorter(")]
    for way in ("prompt", "design", "code", "judge"):
        assert f'"{way}",' in sort or f', "{way}"' in sort
        assert f"{way}:" in sort
