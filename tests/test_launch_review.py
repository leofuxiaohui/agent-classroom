"""Unit 14's second review (2026-12-06, COURSE_SOP I2, G8; UAT rows 426 and 432).

Limits that hold's spend lab first got a lead chip that moved with the note. Then you found it hard to follow, and the
filled chip looked picked beside the pressed one: option B keeps only the two limits, with a day bar and two scores.
The browser checks are scripts/uat/launch_review.py and scripts/uat/limits_b.py."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
L = (ROOT / "web" / "learn" / "launch.html").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def spend():
    a = L.index("function spend(")
    return L[a: L.index("\n  // ----", a)]


def test_the_spend_lab_moves_only_the_two_limits():
    """You picked option B (2026-12-06, UAT row 432): seven controls were too many, so the model (the bigger one) and the
    script (back at 6 pm) are fixed, and only the rate limit and the cap move. The chip rows, and the lead chip that
    looked picked beside the pressed one, are gone."""
    sp = spend()
    assert "data-m=" not in sp and "data-s=" not in sp and "ls-pick" not in sp
    assert sp.count('type="checkbox"') == 1 and sp.count('type="range"') == 1
    assert "Every message runs on a bigger model, like Sonnet: about 1¢ each." in sp
    assert "ln-lead" not in L and "ln-lead" not in CSS


def test_the_day_bar_shows_when_each_limit_bites():
    sp = spend()
    assert '<div class="ln-day" aria-hidden="true">' in sp, "the bar is a picture; the key under it carries the words"
    assert "Chat off from ${clock(off)}: the cap is spent" in sp
    assert '<small>The day\'s bill</small>' in sp and "<small>Customers' messages answered</small>" in sp
    # the ticks sit where their hour falls in an 18-hour day, not evenly spaced
    assert 'const TICKS = [[0, "6 am"], [RUNS[0], "8 am"], [HOURS - RUNS[1], "6 pm"], [HOURS, "midnight"]];' in L
    assert "left:${(100 * h / HOURS).toFixed(2)}%" in sp


def test_each_note_names_the_next_press():
    sp = spend()
    for nxt in ("Tick the rate limit to slow it.", "Tick the rate limit too.", "Set a daily cap too.", "Raise it a little.", "Bring it down."):
        assert nxt in sp, nxt


def test_no_chip_group_shows_a_lead_beside_a_pick():
    """You caught it (2026-12-06): a filled lead chip next to a tinted pressed one read as two picks (COURSE_SOP I2).
    A chip only ever shows its pick; no rule paints an .ls-pick button solid brand."""
    rules = [CSS] + [f.read_text(encoding="utf-8") for f in (ROOT / "web" / "learn").glob("*.html")]
    for text in rules:
        for sel, body in re.findall(r"([^{}]*\.ls-pick button[^{}]*)\{([^}]*)\}", text):
            assert not re.search(r"background:\s*var\(--brand\)", body), sel.strip()


def test_a_file_name_in_a_table_stays_whole_on_a_laptop():
    """The cold read's laptop shot (2026-12-06) had agent/guardrails.py broken after its .p (COURSE_SOP F3)."""
    assert "@media (min-width: 561px) { .ls-table .cp-chip code { overflow-wrap: normal; white-space: nowrap; } }" in CSS


def test_the_task_line_says_what_runs_and_the_goal():
    assert "A runaway script hits at 6 am and again at 6 pm. Set limits so the day costs <b>$${TARGET} or less</b>" in L
    assert "a program sending message after message as one customer" in L
    assert 'show: "Tick the rate limit, then set the cap to $30, $35 or $40." }' in L


def test_the_gate_lines_say_what_they_are():
    """You caught it (2026-12-06): "3 skipped" needed the course's insides, "the Slow Burn" was defined three screens
    up, and "kept back" didn't say what a hard case is. Each hard case line names its customer; no line needs the course's files."""
    gate = L[L.index("const GATE = ["): L.index("];", L.index("const GATE = ["))]
    assert "skipped" not in gate
    assert "Hidden hazard: Maya's hot plug." in gate and "Final-sale push: Sam's final-sale mugs." in gate
    assert "kept back" not in L and "never practiced on them" in L


def test_a_wrong_pick_names_the_answer_plainly():
    # "✗ Fine as it is." put the cross next to the right answer; every sorter now says "✗ The answer: …"
    for name in ("launch", "voice", "memory"):
        page = (ROOT / "web" / "learn" / f"{name}.html").read_text(encoding="utf-8")
        assert "`✗ The answer: ${esc(buckets[c.answer])}.`" in page, name


def test_each_gate_line_opens_with_where_its_from_and_its_result():
    """You picked option B (2026-12-06): a tag for where each line comes from (the Read's names) and one for its result,
    so no result hides inside the sentence; short buttons that fit one row on a phone (UAT row 430)."""
    gate = L[L.index("const GATE = ["): L.index("];", L.index("const GATE = ["))]
    tags = re.findall(r'tags: \[([^\]]*)\]', gate)
    assert len(tags) == 6 and all(t.split(",")[0].strip('"') in ("Launch check", "Hard case", "Person check") for t in tags), tags
    texts = re.findall(r'text: "([^"]*)"', gate)
    assert not any(re.search(r"FAIL|WARN|passed \d of 3", t) for t in texts), "a result is still inside a sentence"
    for tone in ("is-from", "is-who", "is-fail", "is-warn", "is-pass"):
        assert f".pl-tag.{tone}" in CSS, tone


def test_the_gate_buttons_are_short_and_still_named_in_full():
    mount = L[L.index('sorter(el.querySelector("#ln-gate")'):]
    mount = mount[: mount.index("\n")]
    assert 'short: ["Blocks", "Risk", "Fine"]' in mount and '"Blocks the launch", "A risk to decide", "Fine as it is"' in mount
    assert 'aria-label="${esc(b)}"' in L, "a screen reader hears the full bucket name"
    assert "does it <b>Block</b> the launch, is it a <b>Risk</b> to decide on, or is it <b>Fine</b> as it is?" in L


def test_the_hand_off_check_is_a_case_the_note_never_shows():
    # Unit review (2026-12-16, B3): the check was the Note's own example, nobody on the Desk until Monday. Now the
    # Desk is staffed and the queue shows a 3-hour wait: the hand-off still says when, honestly.
    real = L[L.index('{ id: "real"'): L.index('{ id: "monitor"')]
    assert "Saturday night and nobody is on the Desk" not in real
    assert "the queue shows about a 3-hour wait. What should the hand-off say?" in real
    assert '"A person will reply in about 3 hours"' in real
