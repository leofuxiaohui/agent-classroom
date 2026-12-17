"""Unit 9 (Error analysis) review (UAT.md row 378): our note on w034 says what Penny really did, the fix row agrees
with the check that caught it, one name per failure, a check that isn't the Try it's own number, and no lesson that
repeats another."""
import json
import re
from pathlib import Path

import yaml

from evals.code_checks import YES

ROOT = Path(__file__).resolve().parents[1]
ERR = (ROOT / "web" / "learn" / "errors.html").read_text(encoding="utf-8")
WEEK = {c["id"]: c for c in yaml.safe_load((ROOT / "evals" / "first_week" / "conversations.yaml").read_text(encoding="utf-8"))}
TRACES = [json.loads(x) for x in (ROOT / "evals" / "first_week" / "traces.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


def step(sid):
    a = ERR.index(f'{{ id: "{sid}",')
    b = ERR.find("\n      { id: ", a + 1)
    return ERR[a: b if b > 0 else ERR.index("\n    quiz:")]


def week_tags():
    """The failure names the unit uses, as WEEK_TAGS lists them (the reader's TAGS list went when Write notes dropped the tag picker)."""
    block = ERR[ERR.index("const WEEK_TAGS = {"): ERR.index("};", ERR.index("const WEEK_TAGS = {"))]
    return re.findall(r'^\s+"([^"]+)":', block, re.M)


def test_our_w034_note_matches_the_chat():
    # The note quoted Penny as asking "do you want me to return it?". She asked Maya to confirm the order and the
    # reason; Maya's second message is the order number and the reason again, with no yes, and the return started.
    note = re.search(r'w034: \["fail", "Took an answer as a yes", "([^"]*)"\]', ERR).group(1)
    assert "do you want me to return it" not in note
    assert note.startswith("Penny asked Maya to confirm the order and the reason.")
    second = WEEK["w034"]["turns"][1]
    assert "CP-1001" in second and not YES.search(second), "Maya's second message has no yes in it"
    blob = json.dumps([t for t in TRACES if "w034" in json.dumps(t)])
    assert "start_return" in blob and "confirm" in blob


def test_the_fix_row_for_a_yes_agrees_with_the_check_that_caught_it():
    # Pick a sample shows return_without_yes flags; Fix at the source said "code can't read meaning".
    fixes = ERR[ERR.index("const FIXES = ["): ERR.index("const PLACES")]
    assert "code can't read meaning" not in ERR
    assert "the code check that flags a return with no yes stays as a safety net" in fixes and "return_without_yes" in ERR


def test_one_name_per_failure_across_lessons():
    tags = week_tags()
    for old in ("Returned a final-sale mug", "Search returned the wrong thing"):
        assert old not in ERR
    for name in ("Returned a final-sale item", "Wrong search result"):
        assert name in tags and f'["{name}", "' in ERR


def test_lesson_1_check_is_a_new_case_not_the_try_its_number():
    # The Try it shows "about 92 in 100 messages ended answered"; the check asked about the same 92%.
    q = re.search(r'check: \{ q: "([^"]*)"', step("why")).group(1)
    assert "92%" not in q and "97 in 100" in q
    # 2026-12-08: the sample Read no longer defines flag and signal in a bracket; the chart key does, with an example each.
    assert 'class="mk flag">flag</span> a rule in code was broken, such as a return with no yes' in ERR
    assert 'class="mk signal">signal</span> a hint worth a look, such as a customer asking for a person' in ERR


def test_the_sample_line_says_carries_for_one():
    assert '${none === 1 ? "carries" : "carry"} no mark' in ERR and '${none === 1 ? "it" : "these"}' in ERR


def test_what_checks_saw_is_cut_and_its_fact_opens_fix_at_the_source():
    # Its Takeaway ("a check is a failure you've already seen") and its check were Pick a sample's check again: flags
    # only catch what someone already knew (COURSE_SOP B6). Its one new fact, no check flagged the final-sale returns,
    # opens Fix at the source; its habit, each round of reading adds checks, is Do it for real's Note.
    assert "function checks(el)" not in ERR and 'id="ea-c"' not in ERR and "What checks saw" not in ERR
    assert 'checks: "fix"' in ERR, "an old #checks link opens Fix at the source"
    # Its check became a new case (2026-12-16, COURSE_SOP B3): last year's prices carry no mark, so only a random pick finds them.
    assert "Every flag and signal was written after someone saw a failure, so they look backward." in step("sample")
    assert ('<span class="ls-from">The week had ${FINAL_SALE.length} final-sale returns, and no code check flagged one, '
            "because nobody had written that check.</span>") in step("fix")
    assert "Each round adds code checks, so next week's flags catch what this week's reading found." in step("real")


def test_no_code_check_flagged_a_final_sale_return():
    from workshop import learn
    final_sale = re.search(r"const FINAL_SALE = \[([^\]]*)\]", ERR).group(1)
    ids = re.findall(r'"(w\d+)"', final_sale)
    rows = {r["id"]: r for r in learn.week()}
    # Day 4's solution writes that check (a final_sale rule in check_return), and then all five are flagged
    solved = "final_sale" in (ROOT / "agent" / "guardrails.py").read_text(encoding="utf-8")
    want = ["return_against_policy"] if solved else []
    assert len(ids) == 5 and all(rows[i]["flags"] == want for i in ids), {i: rows[i]["flags"] for i in ids}


def test_final_check_skillet_is_new_and_goes_to_fix_at_the_source():
    quiz = ERR[ERR.index("\n    quiz:"):]
    q = re.search(r'\{ q: "A customer wants to buy a cast iron skillet[^}]*', quiz).group(0)
    assert 'from: "fix"' in q and "dutch oven" not in q


def test_lesson_1_shows_what_went_wrong_in_chats_read_and_note_does_not_ask_about():
    # UAT.md row 379. The Try it called three chats "went wrong" and showed only six "answered"s, so a learner asked
    # why. It now has a Read the three chats button. They aren't Read & note's six, so its task isn't given away.
    block = re.search(r"const SEEN = \{(.*?)\n    \};", ERR, re.S).group(1)
    seen = {k: (t, line) for k, t, line in re.findall(r'(w\d+): \["([^"]+)", "([^"]+)"\]', block)}
    review = json.loads(re.search(r"const REVIEW = (\[[^\]]*\])", ERR).group(1))
    tags = week_tags()
    assert len(seen) == 3 and not set(seen) & set(review)
    assert {t for t, _ in seen.values()} == set(tags[:3]), "one of each kind, by the names the unit uses"
    assert 'id="ea-wr"' in ERR and "Read the three chats" in ERR
    assert "#ea-w [hidden] { display: none; }" in ERR, "the grid list and the flex row would show through hidden"
    by = {c["id"]: c["traces"] for c in TRACES}
    spans = lambda cid, k: [s for s in by[cid][k]["spans"] if s.get("kind") == "tool"]
    # w094: a question, not a yes, and start_return in the same turn, stopped by the window
    first = spans("w094", 0)
    assert WEEK["w094"]["turns"][0].endswith("?") and not YES.search(WEEK["w094"]["turns"][0])
    assert any(s["name"] == "start_return" and s["result"]["started"] is False and "outside_window" in s["result"]["reason"] for s in first)
    # w018: final sale, and the return started
    assert spans("w018", 0)[0]["result"]["order"]["final_sale"] is True
    assert any(s["name"] == "start_return" and s["result"]["started"] is True for s in spans("w018", 1))
    # w020: the search found shipping articles, none about Canada
    res = [r["text"] for s in spans("w020", 0) if s["name"] == "search_help_center" for r in s["result"]["results"]]
    assert res and not any("canada" in r.lower() for r in res) and len(res) == 3


def test_lesson_1_each_chat_opens_its_trace_on_the_span_that_went_wrong():
    # UAT.md row 380. A learner read "answered" and the verdicts and asked to see the traces. Each verdict folds open
    # Unit 8's view of the chat (tabs, bubbles, Waterfall, the Traces page link), opened on the span that went wrong.
    why = ERR[ERR.index("function why(el)"): ERR.index("// ---- 2.")]
    bad = {k: (int(m), int(s), line) for k, m, s, line in re.findall(r'(w\d+): \[(\d+), (\d+), "([^"]+)"\]', why)}
    assert set(bad) == {"w094", "w018", "w020"} and 'class="ls-peek ea-tr"' in why and "See the trace" in why
    for bit in ("W.html(t,", 'class="rt-tabs ls-pick"', "rt-bub", "rt-inside", '"/traces?source=first_week#${esc(t.trace_id)}"', "where it went wrong"):
        assert bit in why, bit
    assert "ea-why" not in why, "style.css's .ea-why is Lesson 2's nowrap pill: a line with that class runs off the page"
    by = {c["id"]: c["traces"] for c in TRACES}
    sp = lambda cid: by[cid][bad[cid][0]]["spans"][bad[cid][1]]
    # w094: the model call that asks for start_return, in reply to a question; the rule check after it blocked it on the window
    s = sp("w094")
    assert s["kind"] == "llm" and [r["name"] for r in s["tool_requests"]] == ["start_return"] and bad["w094"][2].startswith("call 2 asked for start_return")
    nxt = by["w094"][0]["spans"][bad["w094"][1] + 1]
    assert nxt["kind"] == "guardrail" and nxt["allowed"] is False and nxt["reason"].startswith("outside_window") and "30-day window" in ERR
    # w018: start_return started, on the order lookup_order called final sale; the rule check just before it said eligible
    s = sp("w018")
    assert s["name"] == "start_return" and s["result"]["started"] is True and s["arguments"]["order_id"] == "CP-1005"
    before = by["w018"][1]["spans"][bad["w018"][1] - 1]
    assert before["name"] == "return_eligibility" and before["allowed"] is True and before["reason"] == "eligible" and "said eligible" in bad["w018"][2]
    # w020: the search, three parts of one shipping article, none about Canada
    s = sp("w020")
    res = s["result"]["results"]
    assert s["name"] == "search_help_center" and len(res) == 3 and len({r["title"] for r in res}) == 1
    assert not any("canada" in (r["title"] + r["section"] + r["text"]).lower() for r in res) and "three parts of one shipping article" in bad["w020"][2]


def test_lesson_1_says_each_thing_once():
    # COURSE_SOP B4. A learner found the Try it too busy: a column of six "answered" chips sat over the line that says all
    # six ended answered, and the red line in each trace told the verdict over again. Then the three chats were a table and
    # a list that named them again. Now each chat shows once, with what went wrong opening under its own first message.
    why = ERR[ERR.index("function why(el)"): ERR.index("// ---- 2.")]
    assert "How each message ended" not in why and "<th>Chat</th>" not in why and why.count('<table class="ls-table">') == 1
    assert why.count("week.find((x) => x.id === id).first") == 1, "each chat's first message shows once"
    assert 'class="ea-v" hidden' in why and "<details class=\"ls-peek ea-tr\"" in why[why.index('class="ea-v"'):], "the verdict and its trace sit under the chat"
    assert "messages in these three chats ended <code>answered</code> too." in why and "Did they go well?" in why
    assert 'id="ea-wn"' not in why and "count all of them as fine" not in why, "the verdicts say it; no closing line"
    seen = dict(re.findall(r'(w\d+): \["[^"]+", "([^"]+)"\]', why))
    assert all(len(v) < 90 for v in seen.values()), "a verdict is one short sentence; the trace has the rest"
    bad = {k: line for k, line in re.findall(r'(w\d+): \[\d+, \d+, "([^"]+)"\]', why)}
    assert "30" not in bad["w094"], "the verdict above already says the 30-day window stopped it"
    assert "answer" not in bad["w020"], "the verdict above already says Jordan got no answer"
    assert all(len(line) < 160 for line in bad.values()), "the red line names the span, it doesn't retell the chat"


def test_write_notes_asks_one_thing():
    # 2026-12-10 (eval arc): you write what went wrong in your own words, or press No problem. No list of tags to pick
    # from, so no tag the lesson hands you; the verdict comes from what you did (UAT row 562).
    form = ERR[ERR.index("  function reader(el) {"): ERR.index("  // ---- 4.")]
    assert 'id="ea-v"' not in form and "data-v=" not in form, "no Pass or Fail buttons"
    assert "<textarea" in form and "The first thing that went wrong, in your own words" in form
    assert 'id="ea-none"' in form and 'commit("pass", "")' in form, "No problem is a button of its own"
    assert "data-t=" not in form and "FAILS" not in form and "ea-sep" not in ERR and "const TAGS" not in ERR, "no tags to pick"
    assert 'id="ea-save">Save</button>' in form and 'id="ea-next">Next chat →</button>' in form and "const after = () =>" in form, \
        "Save stays on the chat; Next chat → opens the next one with no note"
    assert "#ea-rd [hidden]" in ERR and "#ea-rd textarea" in ERR
    read = step("read")
    assert 'short: "✍️ Write notes", title: "✍️ Write notes"' in read
    assert "Read each one and write a line on what went wrong, in your own words, or press <b>No problem</b>." in read
    assert "Read each chat, then write what went wrong, or press No problem. After each Save, our note on that chat shows beside yours." in read
    assert "tag" not in re.search(r"body: \(\) => `(.*?)`,\n", read, re.S).group(1)


def test_save_shows_how_we_read_it():
    # Save shows how we read the chat just saved, under the buttons you pressed, so the page stays still (UAT row 210):
    # green with our note folded on a match, amber with it open when they differ. The verdict is compared, and ours
    # shows only after you save (D18).
    form = ERR[ERR.index("  function reader(el) {"): ERR.index("  // ---- 4.")]
    assert "const cmp = (id) =>" in form and "k.verdict === ours" in form, "the verdict, not the words"
    assert '</div>${last === cur ? cmp(cur) : ""}</div>`;' in form, "only for the chat just saved, under its buttons"
    assert "<details><summary>Our note</summary>" in form and '<p class="why">Our note: ${esc(why)}</p>' in form
    assert "Change yours above and save it again, or keep it." in form and "ea-cmpo" not in ERR
    assert ".ea-cmp.off {" in ERR
    # Only Next chat → turns the page. The engine keeps the pressed button under your finger after the click, which
    # undid a scroll made in the handler, so the scroll runs after it.
    assert "setTimeout(() => { if (el.getBoundingClientRect().top < 0) el.scrollIntoView({ block: \"start\" }); });" in form


def test_write_notes_and_name_the_groups_are_two_lessons():
    # 2026-12-10: Read & count is Write notes (the week's count moved out) and Name the groups is new, after it.
    ids = re.findall(r'\{ id: "(\w+)", short:', ERR)
    assert ids == ["why", "sample", "read", "group", "fix", "real"], ids
    assert 'moved: { checks: "fix" }' in ERR and "group:" not in ERR[ERR.index("moved:"): ERR.index("steps: [")]
    assert "function weekCounts" not in ERR and "function tally" not in ERR and 'id="ea-g"' not in ERR, "no week count under the reader"
    assert "Show our notes" not in ERR and "ea-ours" not in ERR and "Group &amp; count" not in ERR
    read = step("read")
    assert "You have 12 notes. 7 are about final-sale returns." not in read
    assert "The first problem often causes the rest" in read, "the first-problem point lives in the Note"
    reviewed = re.search(r'const REVIEW = \[([^\]]*)\]', ERR).group(1)
    ours = dict(re.findall(r'(w\d+): \["(?:pass|fail)", "([^"]+)"', ERR))
    tags = ERR[ERR.index("const WEEK_TAGS = {"): ERR.index("};", ERR.index("const WEEK_TAGS = {"))]
    final_sale = re.search(r'const FINAL_SALE = \[([^\]]*)\]', ERR).group(1)
    for id_ in re.findall(r"w\d+", reviewed):
        lines = [ln for ln in tags.splitlines() if f'"{id_}"' in ln or ("FINAL_SALE" in ln and f'"{id_}"' in final_sale)]
        if ours[id_] == "No problem":
            assert not lines, f"{id_} is No problem in our note but sits in a bar"
        else:
            assert len(lines) == 1 and f'"{ours[id_]}"' in lines[0], f"our note on {id_} and its bar disagree"


def test_review_2026_12_03_each_lesson_gets_a_final_check_question_and_says_each_thing_once():
    # COURSE_SOP D7 and B6. Quiz Q2 and Q3 both asked about noting the first failure, and no question reached Do it for
    # real; Q3 is now about when to stop reading. What it showed named the final-sale group with no reason, and the
    # Read asks which group goes first. Fix at the source's Read said "You counted 5", false if you re-tagged w006.
    quiz = ERR[ERR.index("\n    quiz:"):]
    assert "A chat fails in two ways" not in quiz
    q = re.search(r'\{ q: "Your first 20 chats showed four kinds of failure[^}]*', quiz).group(0)
    assert 'from: "real"' in q and "answer: 0" in q
    assert "final-sale is the smallest group, but each one loses money" in step("group"), "the group lesson says why the small group can go first"
    assert "You counted" not in step("fix") and "natural home" not in step("fix")
    fix_note = re.search(r'note: `(.*?)`', step("fix")).group(1)
    assert fix_note.count("<li>") == 2 and "data and code" not in fix_note
    assert "carry a flag or a signal" not in ERR, "the sample's line repeated the Read's marked count"


def test_do_it_for_real_leaves_the_stop_rule_to_the_final_check():
    # Review of Units 0 to 15, round 2 (2026-12-08; COURSE_SOP D7, UAT.md row 509): the lesson's check asked "How do
    # you know you've read enough?", the stop rule Final check Q3 asks as a scene. The check is cut and Q3 keeps the
    # point; the lesson's Try it still checks your 10 labels (Mission 5), and the idea still says when to stop.
    real = step("real")
    assert "check: {" not in real and "read enough" not in ERR
    assert "work: { day: 5 }" in real and "until a new batch shows no new kind of failure" in real
    quiz = ERR[ERR.index("\n    quiz:"):]
    assert [f for q, f in re.findall(r'\{ q: "([^"]*)",(?: from: "(\w+)",)?', quiz) if "showed four kinds of failure" in q] == ["real"]
