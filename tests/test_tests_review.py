"""Unit 10 (Evals) review, 2026-12-03 (UAT.md row 394): Trace to case opens with nothing picked, each Note says what its
Try it showed instead of its idea again, a Read whose question can go either way, and a Final check that reaches each
lesson without asking a Try it card again (COURSE_SOP B3, D7, D12, D15)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "web" / "learn" / "tests.html").read_text(encoding="utf-8")


def step(sid):
    a = T.index(f'{{ id: "{sid}",')
    b = T.find("\n      { id: ", a + 1)
    return T[a: b if b > 0 else T.index("\n    quiz:")]


def quiz():
    q = T[T.index("\n    quiz:"):]
    return re.findall(r'\{ q: "([^"]*)",(?: from: "(\w+)",)? options: \[(.*?)\], answer: (\d)', q)


def test_trace_to_case_opens_with_nothing_picked():
    # It opened with "2 messages" pressed, its verdict ("Right. The case ends at the message...") showing, and the two
    # right checks ticked with "✓ This case would catch the failure" under them: solved before the student acted.
    # Now it's Maya's chat with End here under each message (UAT row 402): none pressed, no cut, reply 2 not marked.
    assert 'aria-pressed="false"' in T and "S.n = S.n === k ? 0 : k" in T
    assert 'classList.toggle("bad", S.n > 0 && !!PENNY[n - 1].bad)' in T, "reply 2 is marked only after a pick"
    assert 'if (n === S.n) li.insertAdjacentHTML("beforeend", `<div class="ft-cut">' in T, "the cut line only where you picked"
    assert '${S.picked && S[k] ? "checked" : ""}' in T
    assert 'ev.innerHTML = !S.picked ? "" :' in T
    assert "if (!S.picked) { S.picked = true; CHECKS.forEach(([k]) => { S[k] = false; }); }" in T
    assert "S.redraw = (l" in T and "S.redraw?.();" in T, "a pick and a tick both update the one case card"


def test_trace_to_case_pick_can_be_undone_and_reads_like_the_chat():
    # A pick couldn't be undone, Penny's replies were muted indented quotes, and the YAML fold said `{}  # nothing to
    # check yet` with no word that the next Try it's ticks fill it (UAT row 402).
    assert "S.n = S.n === k ? 0 : k; S.turns = ALL.slice(0, S.n || 2)" in T, "a second click on End here clears the pick"
    assert 'class="ft-p ls-bub p' in T and ".ft-p {" not in T, "Penny's replies are the course's gray bubbles (G10), as in the store's chat"
    assert '<div class="ft-bad"></div>' in T and '<span class="ft-bad">' not in T, "the failure note sits under the bubble, not in Penny's words"
    assert "nothing to check yet" not in T and "# empty for now: tick the checks below" in T


def test_your_case_sits_open_above_the_checks():
    # The case's YAML was folded in the first Try it, out of sight of the checks that fill it (on a phone, a screen away).
    # Now it's open at the top of the second Try it, where each tick adds its line under expect (UAT row 402).
    one, two = T[T.index("function start(el)"):T.index("function expects(el)")], T[T.index("function expects(el)"):T.index("function card(")]
    assert 'id="ft-case"' not in one and "See it as YAML" not in T
    assert two.index('<div class="ft-case" id="ft-case">') < two.index('<div class="ft-checks">') < two.index('<div id="ft-ev"')
    assert "# pick where Maya's chat ends, in the Try it above" in T, "with no pick yet, turns says where to make one"


def test_trace_to_case_shows_the_case_once_and_says_things_once():
    # The first Try it had an intro that repeated the Read, a 14-line YAML and a count picker, and listed the messages
    # again under the verdict; the second Try it had its own "Your case so far" YAML and "Checked by code" on every row.
    assert "This is what Review gives you" not in T and "Your case so far" not in T and 'id="ft-y"' not in T
    assert "<ol>${S.turns.map" not in T, "the verdict doesn't list the messages again"
    assert T.count("Checked by code") == 0 and T.count("Code runs all four") == 1
    assert T.count('id="ft-case"') == 1, "one Your case, in the second Try it"


def test_pennys_replies_in_trace_to_case_are_her_real_words():
    # COURSE_SOP D8: a line that says what Penny said matches her reply in the trace.
    import json
    rec = next(json.loads(x) for x in (ROOT / "evals" / "first_week" / "traces.jsonl").read_text(encoding="utf-8").splitlines() if x.strip() and json.loads(x)["id"] == "w034")
    block = T[T.index("const PENNY = ["): T.index("const SAY = {")]
    said = re.findall(r'\{ tool: "(\w*)", say: "([^"]*)"', block)
    assert len(said) == 3
    for (tool, say), tr in zip(said, rec["traces"]):
        reply = tr["answer"].replace("**", "")
        for part in filter(None, (p.strip(" .?") for p in say.split("…"))):
            assert part in reply, (part, reply[:120])
        assert [s["name"] for s in tr["spans"] if s["kind"] == "tool"] == ([tool] if tool else [])

def test_notes_say_what_the_try_it_showed_not_the_idea_again():
    draft, run = step("draft"), step("run")
    assert "A case is a trace you've already seen go wrong" not in draft
    assert "both replies say “return”" in draft and "<code>tools_called</code> asks for the failure" in draft
    assert "--repeat 3" not in run[run.index("note:"): run.index("mount:")], "the command stays in the builders fold"
    assert "the same eval case can pass one run and fail the next" in run


def test_fail_then_pass_asks_a_question_either_answer_fits():
    # "Which one should go red?" had one obvious answer after the Read said the broken one goes red (D15).
    rg = step("redgreen")
    assert "Which one should go red?" not in rg and "Does yours tell <b>A</b>, v1, with the fix, from <b>B</b>, the “snappier” v2 that ships Friday?" in rg


def test_final_check_reaches_each_lesson_and_repeats_no_try_it_card():
    qs = quiz()
    ids = re.findall(r'\n      \{ id: "(\w+)",', T)
    froms = {f for _, f, _, _ in qs if f}
    assert {"draft", "run"} <= froms
    # Questions 2, 3 and 5 were Trace to case's own cards: where w034 ends, the cheapest check, tools_called backwards
    for old in ("Where does the case for w034 end?", "the cheapest that catches", "with tools_called: [start_return]. What happens?"):
        assert old not in T
    texts = " ".join(q for q, _, _, _ in qs)
    assert "$60 order" in texts and "$60 shipping eval case fails 1 of 3" in texts
    # 2026-12-04 (COURSE_SOP D7): questions 3 to 5 asked the lessons' own checks again (passes on both prompts, 2 of 3
    # runs, which kind is a "30 days" check). Each now asks a point of its own: fail it on the old prompt first, read
    # a failed run before fixing (the check may be too picky), and tone takes a judge.
    for old in ("passes on both the bad prompt and the good one", "passes, fails, then passes on v2", "mentions “30 days”. What kind"):
        assert old not in T
    assert {"redgreen", "golden"} <= froms and "kinds" not in froms, "Fix or test? and its question moved to Unit 11 (2026-12-11)"
    # 2026-12-11: lesson 7, Did it happen?, made seven lessons for six questions (D7). A lesson the Final check skips
    # has a Try it task instead, so its idea is still pressed once.
    blocks = dict(zip(ids, re.split(r'\n      \{ id: "\w+",', T)[1:]))
    for sid in set(ids) - froms:
        assert "task: {" in blocks[sid], f"{sid}: the Final check skips it, so it needs a Try it task (COURSE_SOP D7)"
    assert len(qs) == 6 and froms == set(ids), "each lesson reached, What is an eval? too (2026-12-22)"


def test_shipping_case_facts_match_the_store():
    import yaml
    biz = yaml.safe_load((ROOT / "business.yaml").read_text(encoding="utf-8"))
    assert "75" in str(biz), "free shipping starts at $75 in business.yaml"


def test_unit_11_need_has_an_idea_of_its_own():
    # Option B (2026-12-03): Unit 10's Kinds of check and Unit 11's Beyond code checks both said "code checks run free on
    # every trace; a judge runs on a sample". Kinds keeps that; Beyond code checks now says why some rules need a reader.
    j = (ROOT / "web" / "learn" / "judge.html").read_text(encoding="utf-8")
    need = j[j.index('{ id: "need",'): j.index('{ id: "rubric",')]
    assert 'idea: "Some rules leave no sign in the text that code can find, so only a reader can grade them."' in need
    assert "for free" not in need and "on every trace" not in need, "Unit 10's Kinds of check says it"
    assert 'idea: "Fix what she was never told. Test what she gets right only sometimes' in j[j.index('{ id: "kinds",'): j.index('{ id: "need",')]


def test_v1_means_one_prompt_and_the_story_says_when_it_changed():
    # 2026-12-03 (COURSE_SOP G12): the POV showed Tuesday's recorded chat failing on v1, then Run it again ran today's
    # v1, fixed after the week, and it passed, with nothing on the page saying v1 had changed. Each place a lesson runs
    # v1 for real now calls it today's v1, and the POV says the fix landed after the recorded week.
    pov = re.search(r"\n    pov: `(.*?)`", T, re.S).group(1)
    # 2026-12-08: Unit 10 opens on Thursday of pilot week; "Since then v1 got a fix" says v1 changed after Tuesday's chat.
    assert "Since then v1 got a fix" in pov, "the POV says v1 changed after Tuesday's chat"
    assert "v1, with the fix" in step("redgreen")
    # Run it again runs v2 only since Fail, then pass moved before it (2026-12-04), so it names no v1 to explain.
    assert "v1" not in step("run")[: step("run").index("note:")]
    # 2026-12-11 (I2, I7): its two filled buttons, Run on v1 and Run on v2, both led. One Run both runs A, then B, and
    # names its cost beside it (inside, it wrapped to two lines on a phone); each side says which prompt it is, and gets its own Run again only once it has a result.
    rg = T[T.index("function redgreen("):T.index("function where(")]
    assert '>Run on v1</button>' not in T and 'id="ft-both"' in rg and ">Run both</button><small class=\"ft-cost\">${k * 2} to ${k * 6} model calls</small>" in rg
    assert rg.count('class="ls-btn main"') == 1, "one lead"
    assert 'v1: "v1, with the fix", v2: "v2, Friday\'s prompt"' in T
    assert 'class="ls-btn ft-again" data-p="${p}" hidden' in rg and ".hidden = !r" in rg
    assert "for (const p of sides) await run(p);" in rg, "A, then B, one after the other (D24)"
    assert "the full prompt\"]" not in T, "the picker names today's v1, not 'the full prompt' of the recording"
    change = (ROOT / "web" / "learn" / "change.html").read_text(encoding="utf-8")
    assert "on <b>A</b>" not in change, "Releases no longer runs v1 for real (The missing eval was cut 2026-12-07)"


def test_the_story_script_prints_the_pov_and_every_read_in_order():
    import importlib.util
    spec = importlib.util.spec_from_file_location("course_story", ROOT / "scripts" / "course_story.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    heads = [h for h, _ in mod.story("tests")]
    assert heads[:2] == ["LEAD", "POV"] and len(heads) == 2 + len(re.findall(r'\n      \{ id: "', T))
    assert all(w for _, w in mod.story("tests")), "every lesson has its Read"
    # 2026-12-10: a comment between a lesson's body and its lab (prove#red) made the Read run on to the lab's source
    for page in sorted((ROOT / "web" / "learn").glob("*.html")):
        if "Lesson.start({" in page.read_text(encoding="utf-8"):
            for head, words in mod.story(page.stem):
                assert not any(k in words for k in ("lab:", "mount:", "note:", "steps:")), (page.stem, head)


def test_a_failed_run_says_so_in_plain_words_and_stays_on_screen():
    # 2026-12-04: a run whose model call failed showed the raw error ("503 Service Unavailable") as the result, and in
    # Fail, then pass the paint after the catch then hid it under "Not run yet.". Both runners now say in plain words
    # that the run didn't finish, with the server's words in a fold, and Fail, then pass draws it after its paint.
    # The words and the fold are lesson.js oops(), shared by every unit (tests/test_failed_call.py).
    assert 'const oops = (err) => Lesson.oops(err, "Penny couldn\'t finish this run, so there\'s no result");' in T
    assert len(re.findall(r"(?<![.\w])oops\(err\)", T)) == 3, "every runner uses the plain line"  # Multi-turn evals', 2026-12-14
    rg = T[T.index("function redgreen("):T.index("function where(")]
    assert rg.index("paint(p); sum();") < rg.index("oops(err)"), "the error is drawn after paint, so it isn't hidden"
    assert "delete board[p]" in rg, "a failed rerun drops the old result, so the summary doesn't count it"


def test_fail_then_pass_comes_before_run_it_again_and_both_run_your_case():
    # 2026-12-04 (COURSE_SOP B6, G13): Run it again (lesson 2) and Fail, then pass (lesson 3) each ran a case on v1 and
    # on v2, Fail, then pass on another customer's return case, and Run it again showed a passing case can fail before
    # any lesson had shown the case catches the bug. Now Fail, then pass is lesson 2 and runs your eval case once on each
    # prompt; Run it again is lesson 3 and runs that case again on v2 only.
    ids = re.findall(r'\n      \{ id: "(\w+)",', T)
    assert ids[:4] == ["what", "draft", "redgreen", "run"], ids  # What is an eval? opens the unit (2026-12-22)
    assert "RETURN_CASE" not in T, "Fail, then pass runs your eval case, not a case of its own"
    rg = T[T.index("function redgreen("): T.index("function where(")]
    assert "runCase({ customer: S.customer, turns: S.turns, expect: expectOf(), prompt: p" in rg
    assert "board.key !== key" in rg, "results from an older case are cleared when the case changes"
    run = T[T.index("function runner("): T.index("function redgreen(")]
    assert 'id="ft-p"' not in run and "Run it on" not in run, "no prompt picker: lesson 2 compared the prompts"
    assert "prompt: promptOf()" in run and 'from === "jordan" ? "v1" : S.prompt' in run and 'prompt: "v2"' in T, "your case runs on v2; Jordan's on v1, where his record was made"
    assert step("redgreen").count('class="ls-from"') == 1 and step("run").count('class="ls-from"') == 1


def test_a_runs_card_never_reads_two_dots_with_no_customer():
    # Fail, then pass's card read “run 1 · · prompt” when its run had no customer on it (2026-12-04).
    card = T[T.index("function card("): T.index("function runner(")]
    assert '${r.customer ? `${esc(WHO[r.customer] || r.customer)} · ` : ""}' in card


def test_releases_points_to_the_kettle_case_lesson_2_built():
    # 2026-12-07: The missing eval, which ran the kettle case again, was cut; Safe release's habit 2 links the lesson.
    change = (ROOT / "web" / "learn" / "change.html").read_text(encoding="utf-8")
    assert "Can I send back the kettle? I don't use it." not in change
    assert "Habit 2 is your kettle case" in change
    assert "too loud" not in change
    assert 'link(10, "Unit 10, lesson 3", "redgreen")' in change
    for page in ("guardrails", "loop", "plan"):
        src = (ROOT / "web" / "learn" / f"{page}.html").read_text(encoding="utf-8")
        assert not re.search(r'link\(10, "Unit 10, lesson [23]", "run"\)', src), page


def test_did_it_happen_grades_the_job_by_the_store_record():
    # COURSE_SOP A15 (2026-12-11, UAT row 600): a reply and a tool's answer can both say a return started when nothing
    # was saved. The judge passes Riley's chat, the code check on the CRM fails it, and the task needs both pressed.
    J = (ROOT / "web" / "learn" / "judge.html").read_text(encoding="utf-8")  # the lesson ends Unit 11 since 2026-12-11
    s, T = J[J.index('{ id: "record",'): J.index("    quiz:")], J
    assert 'data-ev="judge"' in T and 'data-ev="record"' in T and 'mount: (el) => didIt(' in s
    assert '<div class="ft-run pass" data-r="judge">' in T and '<div class="ft-run fail" data-r="record">' in T
    assert '"started": true' in T and "the CRM lists none" in T, "the tool said started, the record says none"
    assert 'e.kind === "record" && e.judge' in s and 'e.kind === "record" && e.record' in s
    assert "“Done: a $10 credit is on your order.”" in s and "answer: 1" in s
    assert "what the store has on file" in s
