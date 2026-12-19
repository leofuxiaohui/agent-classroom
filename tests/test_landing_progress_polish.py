"""Landing and Progress polish. The landing page greets a returning student with Continue, keeps the header
button out of the way until the hero's button scrolls off, and shows the course as one journey line (since the
2026-12-10 redesign, the five numbered stages of the learning journey). Your
progress (/you) shows your level once, in words, and its hero line wraps instead of running off the card.
Run: uv run pytest -q tests/test_landing_progress_polish.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANDING = (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
SCORE = (ROOT / "web" / "you.html").read_text(encoding="utf-8")  # Your progress: your level, badges and the hard cases


# --- Landing: Continue for a returning student --------------------------------------------------------------

def test_new_visitor_starts_the_course():
    # Without JS, or on a first visit, every course button says Start and goes to the map: the bar's, the phone
    # menu's (2026-12-19), the hero's and the closing card's (since the 2026-12-10 redesign it says *Start your
    # first lesson*, HOME_SOP D4).
    starts = [re.sub(r"<[^>]+>", "", t) for t in re.findall(r'<a class="ld-btn[^"]*" href="/units" data-go[^>]*>(.*?)</a>', LANDING)]
    assert starts == ["Start the free course", "Start the free course", "Start the free course", "Start your first lesson"], \
        "bar, menu, hero and closing buttons all start the course"


def test_returning_student_continues_where_they_left_off():
    # Reads the same keys xp.js and lesson.js write, and swaps every course button to Continue.
    assert 'get("learn.last")' in LANDING and "get(`learn.done.${u.id}`)" in LANDING
    assert "a[data-go]" in LANDING and "Continue Unit" in LANDING and "Continue the course" in LANDING
    # A finished or stale "last" falls back to the map, never to a dead link.
    assert "!last.done" in LANDING and "learn.done.${last.id}" in LANDING
    # A thin progress line under the hero button: required units done, out of the required ones (as the sidebar
    # counts them; the optional Grow units come after).
    assert 'id="ld-prog" hidden' in LANDING and "units done" in LANDING
    assert "L.units.filter((u) => !u.optional)" in LANDING and "of ${req.length}</b> units done" in LANDING


def test_header_button_waits_for_the_hero_button_to_scroll_off():
    assert "IntersectionObserver" in LANDING
    assert 'id="ld-go"' in LANDING and ".ld-bar.watch:not(.show) .ld-top > .ld-btn" in LANDING
    assert "prefers-reduced-motion" in LANDING


# --- Landing: the learning journey, stage by stage ----------------------------------------------------------

def test_what_you_build_is_one_line_of_five_stages():
    # The journey (2026-12-10): five numbered stages on one line, each opening to its units.
    assert 'class="ld-stages" id="ld-stages"' in LANDING
    stages = re.findall(r'<li class="ld-stage" data-g="(plan|build|run|launch|grow)"><span class="ld-num \w+" aria-hidden="true">(\d\d)</span>'
                        r'<details[^>]*><summary><span class="ld-st"><span class="ld-meta">[^<]*</span><h3>([A-Za-z]+)</h3>', LANDING)
    assert stages == [("plan", "01", "Plan"), ("build", "02", "Build"), ("run", "03", "Pilot"),
                      ("launch", "04", "Launch"), ("grow", "05", "Grow")]
    # Grow is Advanced, and says so.
    assert "UNITS 16 TO 24 · ADVANCED" in LANDING
    # The global .opt class in style.css must not leak in.
    assert 'class="opt"' not in LANDING and "li.opt" not in LANDING


def test_the_stages_stack_top_to_bottom_on_a_phone():
    assert re.search(r"@media \(max-width: ?760px\)[^@]*\.ld-stage \{ grid-template-columns: 40px", LANDING, re.S)


def test_the_landing_wears_its_own_fixed_look():
    # Since the 2026-12-10 redesign the page draws the look of the owner's mockup, fixed (no Look button, HOME_SOP G2):
    # ink and cream, a soft dot grid, ink-outlined cards with a hard shadow, pill buttons.
    for token in ("--ink: #22252a", "--paper: #f8f5ec", "radial-gradient(#b7ab8f52 .85px, transparent .85px)", "background-size: 17px 17px"):
        assert token in LANDING, token
    assert "Georgia" not in LANDING and "ld-eyebrow" not in LANDING
    assert "/static/art/kai.svg" not in LANDING, "Kai wears his paper face where he shows"
    pennies = re.findall(r"/static/art/penny/[\w.-]*", LANDING)
    assert "/static/art/penny/wave.webp" in pennies and not any("paper" in p for p in pennies), "Penny's avatar never takes a skin"


def test_the_landing_motion_is_cheap_and_answers_a_press():
    # A press pushes a button into its shadow; under less motion nothing lifts, slides or opens with a transition.
    assert re.search(r"\.ld-btn:active \{ transform: translate\(2px, 3px\); box-shadow: 0 0 0 var\(--ink\); \}", LANDING)
    assert "--ease-out: cubic-bezier(.23, 1, .32, 1)" in LANDING
    rm = LANDING[LANDING.index("@media (prefers-reduced-motion: reduce)"):]
    assert ".ld-btn, .ld-mmore svg, .lv-tab .lv-tt, .lv-tab small, .lv-nav, .lv-nav svg, .lv-row, .lv-tr, .lv-scene, .ld-chev, .ld-qs summary .ld-ico, .ld-stage details, .ld-nav a, .ld-units a { transition: none !important; }" in rm
    assert ".ld-btn:hover, .ld-btn:active { transform: none !important; }" in rm


# --- Learn's You section: level once, and the hero wraps -----------------------------------------------------------------

def test_progress_hero_shows_the_level_once():
    me = SCORE[SCORE.index("function me("):]
    me = me[: me.index("function seps(")]
    # No coin on the avatar and no separate Level pill.
    assert "LV" not in me and "me-level" not in me
    # One small line, then the level name big, both from XP.level(), never hardcoded.
    assert "Level ${l.n} of ${X.LEVELS.length}" in me and "<h2>${esc(l.name)}</h2>" in me
    assert "X.level()" in SCORE
    # Up next links to the lesson that earns your next badge.
    assert '<a class="me-next" href="${esc(at.href)}">' in me and "Next badge" in me


def test_progress_hero_line_can_wrap():
    # The line used to be one nowrap run with " · " drawn by CSS, so it ran off the card at 1440.
    assert 'span + span::before { content: none' in SCORE
    assert "white-space: normal" in SCORE
    # Where a part wraps, its " · " becomes a line break instead of dangling at a line end.
    assert "function seps(" in SCORE and ".me-sep.br" in SCORE


def test_each_badge_links_to_the_lesson_that_earns_it():
    assert '<a class="sc-badge' in SCORE and "href=\"${esc(at.href)}\"" in SCORE
    assert "How to take it on:" in SCORE, "a boss not beaten yet links to its lesson"


def test_continue_uses_todays_unit_number_not_the_saved_one():
    # Units get renumbered (Deploy went from 16 to 18); a save from before must not say the old number.
    assert "L.units.find((u) => u.id === last.id)" in LANDING and "n: unit.n, name: unit.name" in LANDING


# --- Shared CSS never reaches into the landing page by id ------------------------------------------------------

def test_shared_css_ids_dont_style_landing_sections():
    # style.css loads on every page. A bare #compare (meant for the Review page's button) once boxed the landing's
    # #compare section in a white card with a border and no gap above it. A rule there that names an id the landing
    # also uses must say what element it is for.
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    ids = set(re.findall(r'<section[^>]*\bid="([\w-]+)"', LANDING))
    bare = {i for i in ids if re.search(rf'(^|[\s,{{}}>+~])#{re.escape(i)}(?![\w-])', css, re.M)}
    assert not bare, f"style.css styles the landing section(s) {sorted(bare)} by a bare id: name the element"
