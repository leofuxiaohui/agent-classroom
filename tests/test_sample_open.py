"""Unit 9 Pick a sample (UAT.md rows 381 and 382): each chat in the sample opens in place with its trace, nothing in it is
marked as wrong, and a draw never shows one first message twice. The page says code adds the marks, and an open chat
says which message set each mark off and why."""
from pathlib import Path

import yaml

from evals import online
from workshop.learn import _week

ROOT = Path(__file__).resolve().parents[1]
ERR = (ROOT / "web" / "learn" / "errors.html").read_text(encoding="utf-8")
WEEK = yaml.safe_load((ROOT / "evals" / "first_week" / "conversations.yaml").read_text(encoding="utf-8"))
SAMPLE = ERR[ERR.index("function sample(el)"): ERR.index("// ---- 3.")]


def test_a_draw_skips_a_first_message_it_already_has():
    assert "firsts.has(x.first)" in SAMPLE and "firsts.add(r.first)" in SAMPLE
    # Enough different first messages for a draw of ten, so the loop always ends.
    assert len({c["turns"][0] for c in WEEK}) >= 10


def test_each_chat_id_is_a_button_that_opens_its_trace_with_nothing_marked():
    assert 'class="ea-open" aria-expanded="false"' in SAMPLE and 'aria-label="Read chat ${' in SAMPLE
    assert "/api/learn/week?ids=" in SAMPLE
    assert 'trace(box, opened[id], [0, -1, ""], { marks: true })' in SAMPLE, "no span is marked as the wrong one: finding it is the job"


def test_the_open_chat_stays_on_screen_on_a_phone():
    css = ERR[ERR.index("<style>"): ERR.index("</style>")]
    assert ".ea-pk { position: sticky; left: 12px;" in css
    assert ".ea-pk .rt-txt { display: inline; -webkit-line-clamp: unset;" in css, "COURSE_SOP D16: Penny's whole reply"
    assert ".ea-open {" in css and "min-height: 44px; min-width: 44px;" in css
    assert "prefers-reduced-motion: reduce) { .ea-open span { transition: none; }" in css


def test_the_page_says_code_adds_the_marks_with_one_set_of_words():
    # COURSE_SOP D17: a learner asked who made the marks and why w141 was marked when Penny did well.
    key = SAMPLE[SAMPLE.index('class="ea-key"'):]
    assert "<b>Code adds the marks</b>, on every chat once it ends. Nobody has read these chats yet." in key
    assert '<span class="mk flag">flag</span>' in key and '<span class="mk signal">signal</span>' in key
    assert "<th>Picked</th>" in SAMPLE and "Why it's in" not in SAMPLE
    assert {"for its flag", "for its signal", "at random"} <= set(__import__("re").findall(r'"(for its \w+|at random)"', SAMPLE))
    for old in ("flagged by a code check", '"asked for a person"', '"said it again"', '"hit an error"'):
        assert old not in SAMPLE, old


def test_an_open_chat_says_which_message_set_each_mark_off_and_why():
    assert "${opt.marks ? chipsOf(marksOf(c, t))" in ERR and "${opt.marks ? whyMarked(marksOf(c, t))" in ERR
    assert "The rule reads only the customer's words, not Penny's reply." in ERR
    # Why read chats keeps its own view: no marks there, only the span that went wrong.
    assert "trace(box, wrong.find((c) => c.id === d.dataset.id), BAD[d.dataset.id]);" in ERR


def test_every_mark_in_the_week_has_a_reason_a_student_can_read():
    rows = _week()
    marks = online.score([t for r in rows for t in r["traces"]])
    for m in marks.values():
        assert m["signals"] == list(m["signal_why"]) and all(m["signal_why"].values()), m
        assert all(m["flags"].values()), m
    w141 = next(r for r in rows if r["id"] == "w141")
    assert marks[w141["traces"][1]["trace_id"]]["signal_why"] == {
        "rephrased": "this message starts with “No, I mean”, a cue that the customer is saying it again"}


def test_rephrased_says_what_it_read():
    assert online.rephrased_why("No, I mean the napkins.", "Where is my order?").startswith("this message starts with “No, I mean")
    assert "most of its words" in online.rephrased_why("kettle lid broken again today", "kettle lid broken")
    assert online.rephrased_why("Thanks!", "Where is my order?") == "" and not online.rephrased("Thanks!", "Where is my order?")
