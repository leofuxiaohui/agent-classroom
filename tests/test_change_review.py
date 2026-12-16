"""Unit 13 (Releases) first review, 2026-12-04 (UAT.md row 413): a Final check that reaches every lesson and asks
none again, lesson checks in scenes of their own, figures read from the pilot data, Lesson 1 left v3 for Roll back,
chats named by who, a failed call said in words, no code names in prose (COURSE_SOP B2, B3, C11, D7, D8, G8, H5)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = (ROOT / "web" / "learn" / "change.html").read_text(encoding="utf-8")
LESSONS = {"diff", "release", "back"}  # The missing eval was cut on 2026-12-07 (see the last test)


def step(sid):
    a = W.index(f'{{ id: "{sid}",')
    b = W.find("\n      { id: ", a + 1)
    return W[a: b if b > 0 else W.index("\n    quiz:")]


def quiz():
    q = W[W.index("\n    quiz:"):]
    return re.findall(r'\{ q: "([^"]*)",(?: from: "(\w+)",)? options: \[(.*?)\], answer: (\d)', q)


def test_final_check_reaches_every_lesson_and_repeats_none():
    # The old six asked the lessons again (safe to keep?, when should this eval have run?, when do you choose the
    # number, the first move, what a canary means) or one figure (2.3 s against 2.6 s); none said its lesson.
    qs = quiz()
    assert len(qs) == 6
    for old in ("Safe to keep?", "When should this eval have run?", "When do you choose the number",
                "What's the first move?", "A canary release means", "2.3 s"):
        assert old not in W[W.index("\n    quiz:"):], old
    assert {f for _, f, _, _ in qs} == LESSONS, "every question says its lesson, and between them they reach all three"


def test_lesson_checks_are_scenes_of_their_own():
    # Each lesson's check is a new scene, not the Try it's result asked back.
    # The unit review (2026-12-16): the check trimmed “Ask before you start a return”, the very rule the Try it shows v2
    # cutting, and asked what the line was stopping, the idea's own words. It now cuts a line v2 kept, and asks which
    # eval case you need. Before that it was a cheaper model passing all but one, which Unit 17 asks.
    assert "Ask before you start a return" not in step("diff")
    assert "“Never ask for passwords or full card numbers.” Which eval case do you need" in step("diff")
    assert "a tool that can change a delivery address" in W[W.index("\n    quiz:"):]  # The missing eval's, now in the Final check
    assert "The 5% stage shows 4.3%" in step("release")
    assert "hand-offs double" in step("back")


def test_answers_dont_give_themselves_away():
    for q, f, opts, ans in quiz():
        o = re.findall(r'"([^"]*)"', opts)
        right, wrong = o[int(ans)], [x for i, x in enumerate(o) if i != int(ans)]
        assert len(right) <= 1.1 * max(map(len, wrong)), q


def test_figures_come_from_the_data():
    # v2's 5% stage typed 4.8 and the over-line message said "nearly twice v1"; the note typed v1's 2.7%.
    assert "flagged: per100(V.v2)" in W
    assert "V1 = pc(per100(V.v1))" in W
    assert "nearly twice v1" not in W
    for typed in ("2.7%", "4.8%"):
        assert typed not in W, typed


def test_lesson_one_leaves_v3_to_roll_back():
    # Lesson 1's chart showed v3's bar, Roll back's finding, before the student got there (B2).
    d = W[W.index("async function worse("):W.index("async function", W.index("async function worse(") + 1)]
    assert '["v1", "v2", "v3"]' not in d and 'const ks = ["v1", "v2"];' in d


def test_chats_named_by_who_and_when():
    assert "WHO[c.customer]" in W and "'s chat, ${day} ${esc(c.at)} · v2" in W
    assert "${esc(c.id)}" not in W


def test_failed_calls_are_said_in_words():
    # The chart, the chats, the eval run and the rollback chart each say what failed in words, never the raw error.
    assert W.count("catch (err)") == W.count("Lesson.oops(err,") == 3
    assert "${esc(err" not in W and "err.message" not in W


def test_no_stray_slow_end_line():
    # Roll back's box ended on v3's p95, which answers nothing the lesson asks (a wall).
    assert "The slow end: v3's p95" not in W


def test_no_code_names_in_prose():
    # The worse note once said "The thick bars count return_without_yes"; the flag's name is the code's, not the student's.
    # It may stay in the code that reads the flags (lines with includes( or marks[), never in a template a page shows.
    shown = [l for l in W.splitlines() if "return_without_yes" in l and not l.strip().startswith("//")
             and "includes(" not in l and "flags?." not in l]
    assert shown == [], shown
    assert "--repeat" not in W


# ---- Second review, 2026-12-06 (UAT.md row 422; COURSE_SOP I2, I4, I5, I7, G10)

def test_a_color_means_one_thing_on_the_page():
    # Lesson 1 drew v2's tokens orange (a warning color) under the table that already said it; the charts gave each
    # version its own color (v3 green, passed); the release habits had green, amber and blue edges that meant nothing.
    assert "VCOL" not in W and "tokens_per_turn, text:" not in W
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert ".rl-phase:nth-child" not in css and "border-left: 4px solid var(--line)" in css[css.index(".rl-phase {"):]


def test_course_css_colors_nothing_by_its_place():
    # A color picked by position (the 2nd block amber, the 3rd blue) means nothing (I4). Color says what a thing is.
    pos = re.compile(r"nth-(?:child|of-type)\([^)]*\)[^{]*\{[^}]*\b(?:color|background|border[\w-]*)\s*:[^;}]*(?:#[0-9a-f]{3,8}|rgb|var\(--(?:ok|bad|accent|brand)\))", re.I)
    files = [ROOT / "web" / "style.css", ROOT / "web" / "skins.css", *sorted((ROOT / "web" / "learn").glob("*.html"))]
    hits = [f"{f.name}: {m.group(0)[:80]}" for f in files for m in pos.finditer(f.read_text(encoding="utf-8"))]
    assert hits == [], hits


def test_each_chart_title_says_what_it_found():
    # I5: "…, by day" said what the chart plots; the title now states the finding with its numbers.
    assert "const found = onlyV2 ? `Returns started on the customer's first message: ${v2first} on v2's ${v2days.length} days, ${v3first} after Sunday's rollback`" in W
    assert "const found = b > a ? `v2 started ${b} returns on the customer's first message, before Penny asked; v1 started ${a}`" in W
    # G10: Roll back's difference box said on load what the bars show; one note links the chats instead.
    back = W[W.index("async function rollback"):W.index("Lesson.start(")]
    assert "fs-sum" not in back and '<p class="ls-note">Read ${list(firstV' in back

# ---- Third review, 2026-12-06 (UAT.md row 425; COURSE_SOP I2, G8, D7, the cold read)

def test_safe_release_fills_one_button_the_next_step():
    # Every button was plain, so once a rule was picked nothing said to press Start (the cold read stalled there).
    st = W[W.index("function stages"):W.index("Lesson.start(")]
    assert 'const lead = back ? "" : fired ? "back" : started || rule ? "go" : "";' in st
    assert st.count('${lead === "go" ? " main" : ""}') == 1 and st.count('${lead === "back" ? " main" : ""}') == 1
    assert '<div class="ls-pick">${back ||' not in st


def test_the_difference_line_fits_both_chats():
    # Maya's Friday chat asks for the return outright (“Return CP-1001 please”), so “returns that customers only asked
    # about” didn't fit it. Both chats fit: Penny starts it before she confirms with the customer.
    assert "only asked about" not in W and "starts returns before she confirms with the customer" in W


def test_roll_back_note_says_its_links_are_chats():
    assert "${word(first.length)} chats: ${list(first.map((f) => chatLink(f.id)))}" in W


def test_roll_back_check_leaves_the_final_check_its_point():
    # D7: the check's why said the patch waits “for the evals, like any change”, which the Final check's last
    # question (“When does it go live?”) asks.
    back = step("back")
    assert "like any change" not in back and "like any change" in W[W.index("\n    quiz:"):]
    assert 'idea: "Roll back first, since the old text stops the harm at once, then add the failure to your golden dataset."' in back


# ---- Review of Units 0 to 15, 2026-12-07 (UAT.md row 448; COURSE_SOP B6, B7, I8)

def test_the_missing_eval_is_cut_and_its_parts_moved():
    # B6: The missing eval ran Unit 10's case from Maya's kettle chat on the same v1 and v2, and its idea was Unit 10's
    # golden dataset again. B7: its id goes to Safe release, habit 2 links the case, its check is in the Final check.
    assert '{ id: "evals"' not in W and "function evals" not in W and "/api/learn/case" not in W
    assert 'moved: { evals: "release" }' in W
    rel = step("release")
    assert 'Habit 2 is your kettle case (${link(10, "Unit 10, lesson 2", "redgreen")}): run on Thursday, it would have caught v2.' in rel
    assert [f for q, f, _, _ in quiz() if "change a delivery address" in q] == ["release"]
    assert "You have 20 eval cases" not in W  # the greeting question asked the address one's point again


def test_release_habits_are_one_row_of_chips():
    # I8: three boxed blocks of two habits ran a phone screen before the stop rule; one chip row lets the Try it start on screen.
    rel = step("release")
    assert "rl-flow" not in rel and "rl-phase" not in rel and '<ol class="cs-habits">' in rel
    assert W.count('"Run the evals: green holds, climbing rises"') == 1 and "(a canary)" in W
    for page in ("value", "watch"):  # Roll back is lesson 3 now
        src = (ROOT / "web" / "learn" / f"{page}.html").read_text(encoding="utf-8")
        assert "Unit 13, lesson 4" not in src
        # 2026-12-08: Unit 15's last question is a stop line you didn't cross now, so its roll-back link went with it.
        assert ('link(13, "Unit 13, lesson 3", "back")' in src) == (page == "watch")
    # Review of Units 0 to 15, round 2 (2026-12-08): habit 1 links where it was learned. The habit is the link, so the
    # chips keep their two lines on a laptop ("(Unit 1, lesson 5)" after it made a third).
    assert 'const HABITS = [link(1, "Change one thing at a time", "playground"),' in W
