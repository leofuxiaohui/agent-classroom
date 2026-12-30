"""Unit 12 (Monitoring) first review, 2026-12-04 (UAT.md row 412): a Final check that reaches every lesson and asks
none again, lesson checks in scenes of their own, numbers read from the pilot data, a signals line true for every row,
no .env or code file in prose, chats named by who, and US spelling (COURSE_SOP A1, B3, C11, C12, D7, D8, G8, G9, H5)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = (ROOT / "web" / "learn" / "watch.html").read_text(encoding="utf-8")
# Watch your Penny moved to Unit 14, lesson 4 on 2026-12-08 (review of Units 0 to 15, round 2): she's live only there.
L = (ROOT / "web" / "learn" / "launch.html").read_text(encoding="utf-8")
LESSONS = {"three", "cost", "quality", "alerts"}


def step(sid, page=None):
    page = W if page is None else page
    a = page.index(f'{{ id: "{sid}",')
    b = page.find("\n      { id: ", a + 1)
    return page[a: b if b > 0 else page.index("\n    quiz:")]


def monitor():
    return step("monitor", L)


def quiz():
    q = W[W.index("\n    quiz:"):]
    return re.findall(r'\{ q: "([^"]*)",(?: from: "(\w+)",)? options: \[(.*?)\], answer: (\d)', q)


def test_final_check_reaches_every_lesson_and_repeats_none():
    # Five of the six asked a lesson again: the three questions (the Read's definition), why p95 (Lesson 1's idea),
    # what tokens per turn is for (the cost check), a sensitive line (the alerts check), what runs on every trace (the
    # quality Note). None reached Watch your Penny.
    qs = quiz()
    assert len(qs) == 6
    for old in ("What are the three questions to ask", "Why watch p95 and not only the median", "A tokens-per-turn number is useful",
                "Your alert line is too sensitive", "Which runs on every live trace, for free?"):
        assert old not in W, old
    assert {f for _, f, _, _ in qs} == LESSONS, "every question says its lesson, and between them they reach all four"


def test_watch_your_penny_moved_to_launch():
    # Unit 12 taught a week-one sort for a Penny who wasn't live until Unit 14, and its Read had to link ahead to her
    # launch. The lesson is Unit 14's fourth now, and an old link lands there.
    assert '{ id: "monitor"' not in W and "const WATCH" not in W and "function sorter" not in W
    assert 'moved: { monitor: "/learn/launch#monitor" }' in W
    assert L.index('{ id: "real"') < L.index('{ id: "monitor"') < L.index("\n    quiz:")
    m = monitor()
    assert "is live, and week one starts" in m and "Unit 14, lesson 3" not in m
    assert "A <b>reopen</b> is" not in m, "Unit 15 defines a reopen; the Read doesn't again"


def test_lesson_checks_are_scenes_of_their_own():
    # The alerts check asked the Try it's own result (3% fires on five of seven days); the monitor check asked the
    # sorter's first card (every safety hand-off).
    assert "Your hand-off alert at 3% fires" not in W and "Which do you look at every day?" not in W
    assert "Saturday's count of hand-offs is 31" in monitor() and "When do you read it?" not in monitor() and "Which do you look at every day?" not in L
    # The unit review (2026-12-16): the alerts check then asked about a line set too high, the Note's own "Too high, and it
    # never fires". It now places a line from a week of new numbers, which won the blind read.
    assert "sets every alert line high" not in step("alerts")
    assert "Errors ran between 0.5% and 1% of turns on six quiet days" in step("alerts")


def test_alert_fatigue_is_named_in_the_note():
    a = step("alerts")
    note = a[a.index("note: `"):a.index("`,", a.index("note: `"))]
    assert "<b>alert fatigue</b>" in note and note.count("<li>") <= 3


def test_answers_dont_give_themselves_away():
    for q, f, opts, ans in quiz():
        o = re.findall(r'"([^"]*)"', opts)
        right, wrong = o[int(ans)], [x for i, x in enumerate(o) if i != int(ans)]
        assert len(right) <= 1.1 * max(map(len, wrong)), q


def test_numbers_come_from_the_data():
    # The POV typed "under 2.6 seconds" (the week's median is 2.4 s; 2.6 was v1's alone), the alerts Read 2%, the
    # task's hint 25% and its answer "Five of the seven days".
    assert "under 2.6 seconds" not in W and "half of Penny's turns took under ${secs(T.p50_ms)}" in W
    assert "more than ${pc(LINES.errors.line)} of a day's turns" in step("alerts")
    assert "the shipped ${pc(LINES.hand_offs.line)}" in step("alerts")
    assert "Five of the seven days" not in W and "${DAYS.filter((d) => handoff(d) * 100 > 3).length} of the ${DAYS.length} days" in W


def test_signals_line_is_true_for_every_row():
    # The table's rows include hand-offs, safety hand-offs and errors, which the customer doesn't do.
    assert "things customers do that hint at trouble" not in W
    assert "some are what the customer did" in W and "some are what happened to the chat" in W
    assert "A signal counts what the customer did, not why" not in W


def test_signals_say_who_marks_them():
    # A learner asked who gives the signal, code or an LLM: the page now says code, and names the one the model chose.
    assert "Code adds every mark here, without a model call" in W
    assert "<i>Handed to a person</i> was Penny's own choice, and the code only reads that choice from the trace." in W


def test_no_env_or_code_file_in_prose():
    for s in (".env", "LLM_PRICE_IN", "<code>evals/monitor.py"):
        assert s not in W, s


def test_chats_named_by_who_and_read_right():
    assert "${esc(c.id)}: marked" not in W
    assert "'s chat: marked “" in W
    # w017: Sam asks for a person in the first message; Penny offers one and asks what it's about.
    assert "Penny asked questions first, and the customer wanted a person." not in W


def test_us_spelling():
    for w in ("colour", "labelled", "favourite", "behaviour"):
        assert w not in W.lower(), w


def test_not_on_its_own_cards_say_what_to_read_them_next_to():
    # 2026-12-06 (COURSE_SOP D25): a learner asked why Total chats and CSAT are "not on its own". CSAT's why named
    # its partner (reopens); Total chats' only said it proves nothing, and the hint called the bucket "what looks good
    # but proves nothing", which reads as "never look". Each card there says what it means something next to.
    cards = re.findall(r'\{ text: "([^"]*)", answer: 2, why: "([^"]*)" \}', L[L.index("const WATCH"):L.index("Lesson.start(")])
    assert {t for t, _ in cards} == {"Total chats", "CSAT, the survey score"}
    for t, why in cards:
        assert re.search(r"next to|a rate|out of all", why), t
    assert "Not on its own: what means something only next to another number." in L
    assert "proves nothing." not in monitor().split("hint:")[1].split("show:")[0]


CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def test_second_review_figures_are_labeled_as_figures_and_one_job_each():
    # 2026-12-06, second review (UAT.md row 423; COURSE_SOP I1, I6, I8). Three daily questions' first Try it and
    # Quality signals' table have nothing to press, but were labeled "click to explore"; Quality signals held the table
    # and the two chats in one Try it, 2.3 phone screens, with a "see traces" line under every row.
    labs = re.findall(r'kind: "([^"]+)"', step("three").split("mount:")[0])
    assert labs == ["click to explore"]  # 2026-12-07: the day charts moved to Set alerts; its press is Leave out the two slowest (row 420)
    assert re.findall(r'kind: "([^"]+)"', step("alerts").split("mount:")[0]) == ["click to explore", "click to explore"]
    q = step("quality")
    assert re.findall(r'kind: "([^"]+)"', q.split("mount:")[0]) == ["read the numbers", "compare"]
    assert '<div id="wl-ex"' in q.split("mount:")[0]  # the chats are a Try it of their own
    assert 'quality(el.querySelector("#wl-q"), el.querySelector("#wl-ex"))' in q
    assert '"see traces"' not in W and "Compare two real ones:" not in W
    assert 'tracesLink(`signal=${k}`, t)' in W  # the signal's name is the link


def test_second_review_colors_and_sizes():
    # I4: v2, the new version, drew amber, the color of p95 one lesson before; now violet as the B chip, and v3 gray.
    assert 'const VCOL = { v1: "mid", v2: "vb", v3: "" };' in W and '?? "mid"' in W
    assert ".wl-track i.vb { background: #6d28d9; }" in CSS
    # I4: a signal cell drew blue, a color with no meaning here; only a failed code check is red.
    assert ".wl-grid td.has { background: #f1f5f9;" in CSS and ".wl-grid td.has.bad { background: #fdecec;" in CSS
    # I9: Watch your Penny's tile labels were .85rem (13.6px), off the type scale.
    assert ".vl-rate span, .vl-tile span { color: var(--muted); font-size: 14px; }" in CSS


def test_second_review_takeaway_and_final_check():
    m = monitor()
    # The Note said nothing of what the sort showed, and the idea said a chat count proves nothing (D25).
    note = re.search(r"note: `(.*?)`,\n", m).group(1)
    # Review of Units 0 to 15 (2026-12-07): its bullet on evals versus monitoring and the golden dataset went, since
    # Units 10 and 11 teach it.
    assert note.startswith("<li>The daily ones are rare") and note.count("<li>") == 1 and "golden dataset" not in note
    assert 'idea: "In week one, read every safety hand-off and flagged turn the same day; read a total or a score only next to another number."' in m
    assert "proves nothing" not in m.split("idea:")[1].split("check:")[0]
    # B3: the reopen question set out the Read's own definition as its scene. 2026-12-08: the lesson moved to Unit 14
    # and Unit 12's last question is on alert lines: one shared line for every number (D7, a point no check asks).
    qs = {q: (frm, opts, a) for q, frm, opts, a in quiz()}
    assert not any("kettle" in q for q in qs) and not any(q.startswith("Monday's chats all look fine") for q in qs)
    q6 = next(q for q in qs if q.startswith("To keep it simple, a teammate gives every number the same 4% alert line."))
    frm, opts, a = qs[q6]
    opts = re.findall(r'"([^"]*)"', opts)
    assert frm == "alerts" and opts[int(a)] == "Hand-offs fire daily; errors can triple unseen"
    assert len(opts[int(a)]) <= max(len(o) for i, o in enumerate(opts) if i != int(a))  # D6: not the longest


def test_the_review_of_0_to_15_trims():
    # Watch the bill's Read glossed tokens again (Unit 1 does), and Q3 and Q4 both asked signal versus code check:
    # the code check stays, and Q3 is a new cost scene, price times tokens per turn (D7).
    assert "A model charges for <b>tokens</b>, counted going in and coming out." in step("cost")
    assert "pieces of words" not in W and "talk to a real person" not in W
    qs = {q: (frm, opts, a) for q, frm, opts, a in quiz()}
    q = next(q for q in qs if q.startswith("One model charges $1 per million tokens"))
    frm, opts, a = qs[q]
    assert frm == "cost" and re.findall(r'"([^"]*)"', opts)[int(a)] == "The $3 one: it uses far fewer tokens a turn"
    assert 800 * 3 < 3000 * 1, "the numbers in the scene make the $3 model the cheaper one"
