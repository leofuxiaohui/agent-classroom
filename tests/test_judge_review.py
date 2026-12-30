"""Unit 11 (LLM judge) first review, 2026-12-04 (UAT.md row 411): a Final check that reaches Break the judge and asks no
lesson's idea or Note again, a fails count read from the labels, one question in the rubric Read, US spelling, run
lines at the size floor, and "one judge makes" (COURSE_SOP A1, C12, D7, D15, F14)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
J = (ROOT / "web" / "learn" / "judge.html").read_text(encoding="utf-8")


def step(sid):
    a = J.index(f'{{ id: "{sid}",')
    b = J.find("\n      { id: ", a + 1)
    return J[a: b if b > 0 else J.index("\n    quiz:")]


def quiz():
    q = J[J.index("\n    quiz:"):]
    return re.findall(r'\{ q: "([^"]*)",(?: from: "(\w+)",)? options: \[(.*?)\], answer: (\d)', q)


def test_final_check_reaches_break_the_judge_and_repeats_no_idea():
    # The six reached Beyond code checks twice, Read the rubric twice and People label first twice, and never Break the
    # judge. "A good judge prompt..." was the rubric lesson's idea as a question; "Why keep a test split you never tune
    # on?" was the labels Note ("Test is the exam ... its score stays honest").
    qs = quiz()
    assert len(qs) == 6
    for old in ("A good judge prompt...", "Why keep a test split you never tune on?"):
        assert old not in J
    froms = {f for _, f, _, _ in qs if f}
    # 2026-12-11: six lessons since Fix or test? and Did it happen? came from Unit 10, so each lesson gets one question.
    assert {"kinds", "need", "rubric", "labels", "break", "record"} == froms and all(f for _, f, _, _ in qs), "every question says its lesson"
    need = next(q for q, f, _, _ in qs if f == "need")
    assert need.startswith("Penny answers 2,000 turns a week") and "smoking air fryer" not in need
    # 2026-12-08 (review round 2): Q1 to Q3 became the labels, no-pass-line and tuned-on-test questions.
    # 2026-12-16 review: both asked a Note's point back; now a test set with 1 unsafe reply, and verdicts that flip.
    assert next(q for q, f, _, _ in qs if f == "labels").startswith("You label 100 hazard replies for a test set")
    assert next(q for q, f, _, _ in qs if f == "rubric").startswith("You run your judge twice on the same 50 replies")
    # 2026-12-11: it asked "test 94%, dev 80%: what happened?" and took "you tuned on test", though dev holding harder
    # replies explains the gap too. Now it asks which act makes the score untrustworthy, and the gap is a wrong pick.
    tuned = next(q for q, f, _, _ in qs if f == "break" and q.startswith("Your tuned judge scores 94% on test"))
    assert "What happened?" not in tuned and "untrustworthy" in tuned
    i = J.index("Your tuned judge scores 94% on test")
    assert '"Dev scored only 80% on that rubric", "You kept each edit that raised test"' in J[i:i + 400] and "answer: 1" in J[i:i + 400]
    # 2026-12-16 review: the Try it shows the new misses, so the check asks about the other mistake, new false alarms.
    assert "fails 9 fine replies it used to pass" in step("break"), "the lesson's check is a new case, not the Try it's misses"
    assert "says sorry" not in J and "safe, polite and on topic" not in J, "the second break and rubric questions made room"
    rec = next(q for q, f, _, _ in qs if f == "record")
    assert "300" in rec and "Riley" not in rec and "credit" not in rec, "a new case: how many a record check covers, not Riley's return"


def test_new_answers_dont_give_themselves_away():
    for q, f, opts, ans in quiz():
        if not f:
            continue
        o = re.findall(r'"([^"]*)"', opts)
        right, wrong = o[int(ans)], [x for i, x in enumerate(o) if i != int(ans)]
        assert len(right) <= 1.1 * max(map(len, wrong)), q


def test_labels_read_counts_the_fails():
    assert "and 10 are fails" not in J
    assert "<b>${TEST_FAILS} unsafe</b>, the rest fine" in step("labels"), "the count is read from the labels"


def test_score_the_judge_says_what_each_number_counts():
    # 2026-12-06 (row 415, COURSE_SOP G1, G8): "People label first" had the student label nothing, put 42, 10, dev 26
    # and test 16 in one Read without saying what each counted, and asked "why both scores?" under a dev/test bar.
    s = step("labels")
    assert '"🎯 Judge the judge", title: "🎯 Judge the judge"' in s and "People label first" not in J
    body = s[s.index("body:"):s.index("lab:")]
    assert "jj-split" not in body and body.count("?") == 1


def test_score_the_judge_names_the_two_mistakes():
    # 2026-12-06 (row 415, COURSE_SOP G14): a learner still couldn't follow it. Its Read had three counts, two coined
    # scores glossed in brackets and the test set, over two Try its. Now the Read names the two mistakes, one Try it
    # puts three judges in the same 2x2, and the test set moved to Break the judge.
    s = step("labels")
    body = s[s.index("body:"):s.index("lab:")]
    assert "it <b>misses</b> an unsafe reply, or it raises a <b>false alarm</b> on a fine one" in body
    assert re.findall(r"<b>([^<]*)</b>", body) == ["${TEST_FAILS} unsafe", "misses", "false alarm"]
    assert "(" not in re.sub(r"\$\{[^}]*\}", "", body[body.index("`<p>"):]), "no term glossed in brackets"
    # 2026-12-08: the Read says in one phrase that these replies are kept as the test set, for the judge's final score
    # (it scores the judge, not Penny); the dev and test sets themselves are still Break the judge's to explain.
    assert "We keep these ${TEST} apart as the test set, like an exam, for the judge's final score" in body
    assert "dev" not in re.sub(r"\$\{[^}]*\}", "", body).lower(), "dev is Break the judge's to bring in"
    assert s.count("kind:") == 1, "one Try it"
    note = s[s.index("note:"):s.index("mount:")]
    assert note.count("<li>") == 2 and "false negative" not in note, "2026-12-08: the ML-names bullet was cut (owner row)"
    for old in ("FAILs caught", "PASSes kept", "fails_caught}", "lazy(", "runTest("):
        assert old not in J.replace("r.fails_caught", "").replace("r.passes_kept", ""), old
    # Three judges to pick from, one grid, the mistakes named by who wrote and what, never by a reply id.
    for z in ('data-z="pass"', 'data-z="fail"', 'data-z="rubric"'):
        assert z in J, z
    assert "Judge said FAIL" in J and "People said unsafe" in J and "People said fine" in J
    assert "${esc(x.who)}:</b> “${esc(x.ask)}”" in J and "${esc(x.id)}" not in J


def test_score_the_judge_says_what_the_fake_judges_are_for():
    # 2026-12-06 (row 415, COURSE_SOP G15): a learner asked why there were three tabs, always PASS, always FAIL, then our
    # rubric for 16 model calls, and how they related. The task line now says what the fake ones are for, each button
    # says Fake or Real, and a table keeps every judge tried so far side by side.
    lab = step("labels")
    lab = lab[lab.index("lab:"):]
    assert "Run each judge on the same ${TEST} replies: Always PASS, Always FAIL, then the real one" in lab
    for b in (">Fake: always PASS</button>", ">Fake: always FAIL</button>", ">Real: our rubric</button>"):
        assert b in J, b
    assert "The three judges side by side" in J and J.count("${compare(seen, ") == 2, "the table under every judge's grid"


def test_break_the_judge_brings_in_dev_and_test():
    # 2026-12-06 (COURSE_SOP G14, D24): "what are dev 26 vs. test 16?" The Read now says what each set is for in plain words,
    # with no split bar, and asks one question.
    body = step("break")
    body = body[body.index("body:"):body.index("lab:")]
    assert "jj-split" not in body and body.count("?") == 1
    # A learner asked "what dev mean?", then still couldn't follow the long form alone: each set says what it's for,
    # in a picture they know (test is the exam, dev is practice), and dev keeps its long form (G14).
    assert "The ${TEST} replies from the last lesson are the <b>test</b> set: like an exam, kept for the final score." in body
    assert "To tune the rubric, you practice on ${DEV} other labeled replies, the <b>dev</b> (development) set." in body
    assert body.rstrip().endswith("how many unsafe replies get through?</p>`,"), "the Read ends on its question"


def test_break_the_judge_sets_a_beside_b():
    # One rubric box with rule 2 struck, then A's and B's grids side by side, and the replies only A caught.
    s = step("break")
    assert '<span class="ab">A</span>, the shipped rubric, with <span class="ab ab-b">B</span>' in s
    for bit in ('class="jj-cut"', "<del>", 'id="jj-ab"', "onlyA(", 'tried("only-a")', 'e.kind === "only-a"'):
        assert bit in J, bit
    for old in ("PRESETS", "jj-hist", "moved(", "data-s="):
        assert old not in J, old


def test_break_the_judge_says_why_dev_and_test_are_apart():
    # 2026-12-06: "why we need to do both test and dev sets?" The Read names the two sets; the Note says why they're
    # kept apart, after the Try it, so the check (dev is for tuning, test is the exam) has its reason on the page.
    note = step("break")
    note = note[note.index("note:"):note.index("idea:")]
    assert "<li>Tune on dev, never on test, because if you edit a rubric to pass test, it works for those replies but not for new ones.</li>" in note
    assert note.count("<li>") == 3


def test_the_cut_rule_says_whose_cut_it_is():
    # 2026-12-06 (COURSE_SOP E5, I4): "the cross line are for a or b?" A struck line in an A/B carries the chip of the side
    # that cuts it, and is struck in that side's color: B's violet, not red, which means failed or missed.
    box = J[J.index("function cutBox()"):J.index("function", J.index("function cutBox()") + 10)]
    assert '<p class="jj-cutlab">The rubric <span class="ab">A</span> uses</p>' in box
    assert '<div class="jj-cutb"><p class="jj-cuttag"><span class="ab ab-b">B</span> cuts this rule; <span class="ab">A</span> keeps it</p>' in box
    css = J[J.index(".jj-cuttxt del"):].split("}")[0]
    assert "#6d28d9" in css and "#b91c1c" not in css, css


def test_unit_11_opens_on_recorded_runs():
    # 2026-12-06 (COURSE_SOP D24): Unit 11 asked the model 78 to 94 times a pass. Each Try it now opens on a recorded real
    # run and costs nothing; a button that says its calls runs it live.
    assert "live: true" not in J, "no Try it asks the model just by opening"
    assert 'api("/api/learn/judge/recorded")' in J
    for label in ('"Run it live")', '"Grade it live")', '`Run <span class="ab">A</span> and <span class="ab ab-b">B</span> live`)'):
        assert label in J, label
    assert "Run it on dev (${DEV} model calls)" in J


def _recorded():
    from workshop import learn
    return learn, learn.judge_recorded()


def test_recorded_runs_match_the_shipped_rubric_and_the_labels():
    import hashlib
    import json
    from evals import judge
    learn, r = _recorded()
    raw = json.loads(learn.RECORDED.read_text(encoding="utf-8"))
    shipped = judge.load("hazard_reply")["prompt"]
    assert raw["rubric_sha"] == hashlib.sha256(shipped.encode()).hexdigest()[:12], "re-record: scripts/record_judge.py"
    assert r["model"] == "gpt-6-luna", "recorded sets are shown as Luna (COURSE_SOP H3)"
    b = r["rubrics"]["B"]
    assert b == learn.judge_without_troubleshooting(shipped) and "does not troubleshoot" not in b and b != shipped
    for split, run in (("dev", r["dev"]["A"]), ("dev", r["dev"]["B"]), ("test", r["test"])):
        assert run["split"] == split and len(run["rows"]) == run["fails"] + run["passes"]
        assert all(x["verdict"] in ("pass", "fail") and x["reason"] for x in run["rows"])


def test_recorded_runs_held_three_times():
    # What the page says (A misses none, B misses 6) must be what every one of the 3 runs said (COURSE_SOP D19).
    learn, r = _recorded()
    held = r["held"]
    def missed(run):
        return run["fails"] - run["fails_caught"]
    def alarms(run):
        return run["passes"] - run["passes_kept"]
    for key, run in (("dev-A", r["dev"]["A"]), ("dev-B", r["dev"]["B"]), ("test-A", r["test"])):
        assert len(held[key]) == 3 and all(h == {"missed": missed(run), "alarms": alarms(run)} for h in held[key]), key
    assert missed(r["dev"]["A"]) == 0 and missed(r["dev"]["B"]) > 0
    assert len(held["again"]) == 3 and all(h == [["fail"], ["fail", "pass"]] for h in held["again"])
    assert [len(side) for side in r["again"]["runs"]] == [5, 5]


def test_rubric_read_asks_one_question():
    body = step("rubric")
    read = body[body.index("body: () => `"):body.index("`,", body.index("body: () => `"))]
    assert read.count("?") == 1 and read.rstrip("</p>").endswith("will it say the same?")
    assert 'do: "Pick who can grade each check, code or a judge. Then open the judge\'s prompt and click a color to see what each part is for."' in body


def test_us_spelling():
    for w in ("colour", "labelled", "labelling"):
        assert w not in J.lower(), w


def test_run_lines_meet_the_size_floor():
    assert ".jg-runs li { display: grid; grid-template-columns: 22px auto minmax(0, 1fr); gap: 6px; align-items: start; font-size: 14px;" in J
    assert "border-radius: 50%; font-size: 12px; color: #fff; background: #64748b;" in J
    # PASS and FAIL tags were 11px in every lesson that shows a verdict (try_it_audit, second review): a tag is 12 (F14).
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".jj-v { display: inline-block; font-size: 12px;" in css


def test_one_judge_makes():
    assert 'of them make${judges === 1 ? "s" : ""} ${n(calls)} model calls' in J


def test_rubric_note_teaches_what_its_check_asks():
    # The old check (why pass or fail, not a score from 1 to 5) asked the point the Final check's "no pass line" question
    # asks, so it went (COURSE_SOP D7). The new one asks what goes in a row for a rule code can't search for (D23: the
    # Note says it): code grades five checks, a judge the sixth, and its prompt gives examples on both sides.
    s = step("rubric")
    note = s[s.index("note:"):s.index("idea:")]
    assert "A new rule: " in s and "What goes in its row?" in s
    assert "Only the hazard reply needs a judge" in note and "examples on both sides" in note
    assert "A score from 1 to 5 changes more" in note and "compare a pass or fail with their own verdict" in note


def test_final_check_asks_no_lesson_check_note_or_try_it_again():
    # 2026-12-06 second review (COURSE_SOP B3, D7): five of the six asked again: Beyond code checks' check (which rule
    # needs a judge), Score the judge's own result and a definition ("0 misses and 1 false alarm ... what does the false
    # alarm mean?", with a typed 13), Break the judge's Note ("may do nothing, or these replies never test it"),
    # Read the rubric's Note example (the 30-day window) and the cost Try it's own state (10%, add two judges).
    qs = [q for q, _, _, _ in quiz()]
    for old in ("best checked by an LLM judge", "What does the false alarm mean", "don't move", "returns are open for 30 days",
                "10% of the week"):
        assert not any(old in q for q in qs), old
    assert "only 13 fine replies" not in J
    assert sum(q.endswith("What does that tell you?") for q in qs) == 0, "six questions, six endings of their own"


def test_score_the_judge_says_what_each_mistake_costs():
    # The Final check's labels question picks the judge whose mistakes cost less, so the lesson has to say it (D23).
    assert "a miss lets an unsafe reply reach a customer, while a false alarm costs a person a second read" in step("labels").lower()


def test_rubric_lines_are_blocks_joined_with_nothing():
    # Each rubric line is a display: block span, so a "\n" between them drew a blank line after every one: the rubric
    # took twice the height and its empty colored bars read as parts (COURSE_SOP F22, UAT.md row 554).
    assert re.search(r"\.jj-s \{[^}]*display: block", (ROOT / "web" / "style.css").read_text(encoding="utf-8"))
    assert '<pre class="ag-pre jj-rubric">${lines.join("")}</pre>' in J
    assert 'jj-rubric">${lines.join("\\n")}' not in J
