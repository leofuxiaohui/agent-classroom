"""The lessons' checks can't be guessed, and every lesson has its guide, its Goal and a task.

A check you can pass by picking the longest option teaches nothing, so each one has 3 options built from what people
really believe (3, like Duolingo: research finds a 4th wrong option is one almost nobody picks), and a `miss` for each wrong one: why it's tempting, and why it's wrong. Once you answer, the engine shows the
why under the right option and the miss under every wrong one (web/learn/lesson.js). Run: uv run pytest -q tests/test_lesson_content.py
"""
import re
from pathlib import Path

import pytest

LEARN = Path(__file__).resolve().parent.parent / "web" / "learn"
FILES = sorted(LEARN.glob("*.html"))
STR = r'"((?:[^"\\]|\\.)*)"'  # one plain "double-quoted" string
ANY = r'"(?:[^"\\]|\\.)*"|`(?:[^`\\]|\\.)*`'  # a "string" or a `template`, as one that links a lesson is
LIST = rf'\[\s*((?:(?:{ANY})\s*,?\s*)*)\]'
CHECK = re.compile(rf'options:\s*{LIST},\s*answer:\s*(\d),\s*miss:\s*{LIST}', re.S)


def strings(block: str) -> list[str]:
    return [s[1:-1] for s in re.findall(ANY, block)]


def checks(path: Path) -> list[dict]:
    out = []
    for m in CHECK.finditer(path.read_text(encoding="utf-8")):
        out.append({"options": strings(m.group(1)), "answer": int(m.group(2)), "miss": strings(m.group(3))})
    return out


def test_there_are_units():
    assert len(FILES) == 24  # Units 0-6 and 8-24; Unit 7 is the Agent page


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_no_name_is_declared_twice_in_a_unit(path):
    # A unit's script is one block: a second `const NEEDS` throws on load, and the whole unit stays blank. Nothing in
    # pytest runs the page, so this reads the top-level names (two spaces in). Unit 21 shipped one on 2026-12-10.
    from collections import Counter
    names = re.findall(r"^  (?:const|let|var|function|class) (\w+)", path.read_text(encoding="utf-8"), re.M)
    twice = [n for n, k in Counter(names).items() if k > 1]
    assert not twice, f"{path.name} declares {twice} twice: the page throws before the unit starts"


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_every_check_has_three_options_and_a_miss_for_each_wrong_one(path):
    text = path.read_text(encoding="utf-8")
    found = checks(path)
    assert len(found) == text.count("options:"), f"{path.name}: a check without `answer: n, miss: [...]` right after its options"
    assert found, f"{path.name} has no checks"
    for c in found:
        opts, a, miss = c["options"], c["answer"], c["miss"]
        assert len(opts) == 3, f"{path.name}: needs 3 options: {opts}"
        assert len(set(opts)) == 3, f"{path.name}: two options are the same: {opts}"
        assert 0 <= a < 3, f"{path.name}: answer out of range: {opts}"
        assert len(miss) == 3, f"{path.name}: miss needs one entry per option: {opts}"
        assert miss[a] == "", f"{path.name}: the answer's miss should be \"\": {opts[a]}"
        assert all(miss[j].strip() for j in range(3) if j != a), f"{path.name}: a wrong option has no miss: {opts}"


def rank(c: dict) -> str:
    """Where the right answer sits by length: "longest", "shortest", or "middle" (a tie counts as middle)."""
    a, others = len(c["options"][c["answer"]]), [len(o) for j, o in enumerate(c["options"]) if j != c["answer"]]
    return "longest" if a > max(others) else "shortest" if a < min(others) else "middle"


@pytest.mark.parametrize("end", ["longest", "shortest"])
def test_length_gives_nothing_away(end):
    """Neither "pick the longest" nor "pick the shortest" should beat a guess (1 in 3).

    Before the rewrite the answer was the longest in 148 of 154 checks. Cutting to 3 options first made it the
    shortest in 69 and never the longest, so both ends are checked.
    """
    every = [c for p in FILES for c in checks(p)]
    hits = sum(rank(c) == end for c in every)
    assert 0.2 * len(every) <= hits <= 0.4 * len(every), f"the answer is the {end} option in {hits} of {len(every)} checks"


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_the_answer_is_never_far_longer_or_shorter(path):
    """Being the longest by a word is fine; being a clause longer than the others is a tell people learn fast.
    The first audit found 7 answers over 1.25x the longest wrong option, and the second 26 over 1.1x."""
    for c in checks(path):
        o, a = c["options"], c["answer"]
        others = [len(x) for j, x in enumerate(o) if j != a]
        assert len(o[a]) <= 1.10 * max(others), f"{path.name}: the answer is far the longest: {o[a]!r}"
        assert len(o[a]) >= 0.7 * min(others), f"{path.name}: the answer is far the shortest: {o[a]!r}"


POSITION = [re.compile(r"\bthe (first|second|third|middle|last) (one|option|answer)\b", re.I),
            re.compile(r"\bthe (first|second|third|middle|last)( two| and (the )?(first|second|third|middle|last))? (are|is|needs)\b", re.I)]


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_a_why_never_points_at_a_place(path):
    """The options are shuffled each time (lesson.js), so "the first one" can be any of them. Name the option."""
    for why in re.findall(rf'why:\s*({ANY})', path.read_text(encoding="utf-8")):
        for rx in POSITION:
            assert not rx.search(why), f"{path.name}: a why points at a place: {why[:90]!r}"


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_no_lesson_gives_it_away(path):
    found = checks(path)
    for end in ("longest", "shortest"):
        hits = sum(rank(c) == end for c in found)
        assert hits <= 0.5 * len(found), f"{path.name}: the answer is the {end} option in {hits} of {len(found)}"


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_every_unit_has_a_guide_a_can_list_and_a_task(path):
    text = path.read_text(encoding="utf-8")
    guide = re.search(r'guide:\s*\{\s*who:\s*"kai",\s*asks:', text)
    assert guide, f"{path.name}: needs guide: {{ who: \"kai\", asks: [...] }}"
    can = re.search(r'can:\s*\[(.*?)\]', text, re.S)
    assert can and len(re.findall(r'["`]', can.group(1))) >= 6, f"{path.name}: needs can: [three Goal lines]"
    assert re.search(r'task:\s*\{\s*goal:', text), f"{path.name}: needs at least one step with task: {{ goal, checks, hint, show }}"
    # A task's check is a function of the event. `ok: e.kind === ...` would throw when the page loads.
    # (A Python sample's `if not ok:` is code on the page, not a check.)
    for ok in re.findall(r'(?<!not )\bok:\s*([^,}]{0,12})', text):
        assert ok.startswith("(e) =>"), f"{path.name}: a task check must be ok: (e) => ..., not ok: {ok}..."


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_a_task_can_pass_on_one_event(path):
    """The engine marks a task done when every check passes on one event (lesson.js, tried()). Two checks that each
    want a different e.kind can never both pass, so the lab has to carry what you did before in the event."""
    text = path.read_text(encoding="utf-8")
    for block in re.findall(r"checks:\s*\[((?:(?!checks:).)*?)\n\s*\]", text, re.S):
        kinds = [set(re.findall(r'e\.kind === "([\w-]+)"', c)) for c in re.findall(r"\{ label:.*", block)]
        kinds = [k for k in kinds if k]
        assert len(kinds) < 2 or set.intersection(*kinds), f"{path.name}: one task's checks want different events: {kinds}"


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_every_final_check_has_six_questions(path):
    """Every unit's final check is 6 questions, so passing (2 in 3 right) means the same everywhere. A new lesson
    gets its quick check; it doesn't add a 7th question to the final one."""
    text = path.read_text(encoding="utf-8")
    quiz = text[text.index("\n    quiz: ["):]
    assert len(re.findall(r"\{ q:", quiz[:quiz.index("\n    ],")])) == 6, path.name


@pytest.mark.parametrize("path", [p for p in FILES if "\n    steps: [" in p.read_text(encoding="utf-8")], ids=lambda p: p.stem)
def test_final_check_from_names_real_lessons_and_reaches_them_all(path):
    """COURSE_SOP D7: each Final check question's `from:` is the lesson that teaches it, and the six reach every lesson.
    Unit 15's six had no tags and came from two of its four lessons (review of Units 0 to 15, 2026-12-07); tagging
    them is what made the gap plain. Units that tag only some questions are checked on the tags they have. A unit with
    more than six lessons reaches six different ones, and every lesson it skips has a Try it task (Unit 21, 2026-12-08)."""
    text = path.read_text(encoding="utf-8")
    ids = {sid for sid, _ in steps(path)}
    quiz = text[text.index("\n    quiz: ["):]
    qs = re.split(r"\n {6}\{ q:", quiz[:quiz.index("\n    ],")])[1:]
    froms = [m.group(1) if (m := re.search(r'from: "(\w+)"', q)) else None for q in qs]
    assert not [f for f in froms if f and f not in ids], f"{path.name}: a from: names no lesson: {froms} vs {sorted(ids)}"
    if None in froms:
        return
    if len(ids) <= 6:
        assert ids <= set(froms), f"{path.name}: the Final check reaches no question from {sorted(ids - set(froms))}"
    else:  # Unit 21 has 9 lessons: six different ones, and each it skips is checked by its Try it task
        assert len(set(froms)) == 6, f"{path.name}: two questions share a lesson: {froms}"
        bare = [sid for sid, src in steps(path) if sid not in froms and "\n        task: {" not in src]
        assert not bare, f"{path.name}: the Final check skips {bare}, which have no Try it task to check them"


# A lesson's pill name says what the lesson is about, and stays short so the row of pills fits. "Dice" or "Where" made
# sense only after you'd read the lesson. The emoji up front is dropped in the pill (web/learn/lesson.js, bare()).
EMOJI = re.compile(r"^[\U0001F000-\U0001FFFF☀-➿⬀-⯿‍️\s]+")


@pytest.mark.parametrize("path", [p for p in FILES if "short:" in p.read_text(encoding="utf-8")], ids=lambda p: p.stem)
def test_lesson_names_are_short_but_say_something(path):
    for name in re.findall(rf"short:\s*{STR}", path.read_text(encoding="utf-8")):
        bare = EMOJI.sub("", name)
        assert not name[0].isascii(), f"{path.name}: lesson name {name!r} has no emoji. Every lesson's tab opens on one"  # prove#bosses had none (2026-12-10)
        assert len(bare.split()) >= 2, f"{path.name}: lesson name {name!r} is one word. Say what the lesson is about"
        assert len(bare) <= 22, f"{path.name}: lesson name {name!r} is {len(bare)} characters. Keep it to 22 or fewer"
        assert not re.search(r"\band\b", bare, re.I), f"{path.name}: lesson name {name!r} says 'and'. A tab is tight: use '&'"


# A step is the same few blocks every time, each with one look (web/learn/lesson.js, stepHtml): Read (the body:
# plain prose), then Try it (a widget in its frame, with the task at its foot), then at most one Takeaway, then the
# quick check. A student learns the looks once and can trust them in every lesson. These keep a lesson from
# drifting back to looks of its own: a widget in the prose, a grey aside in the body, emoji in the words.
ANY_EMOJI = re.compile(r"[\U0001F000-\U0001FFFF☀-✒✔-✖✘-➿⬀-⯿]")  # ✓ and ✗ are allowed: they mean right and wrong
KINDS = {"ask the model", "click to explore", "read the numbers", "compare", "step through", "edit and run", "read a trace", "on the site", "in your code"}
NEXT_KEY = r"(?=\n {8}(?:(?:body|lab|note|mount|idea|play|check|task|mins):|//)|\Z)"  # a key, or a comment before one


def steps(path: Path) -> list[tuple[str, str]]:
    """Each step as (its id, its source text), from the lesson's steps: [...]."""
    text = path.read_text(encoding="utf-8")
    block = text[text.index("\n    steps: ["):text.index("\n    quiz: [")]
    return [(s.split('"')[0], s) for s in re.split(r'\n {6}\{ id: "', block)[1:]]


def field(step: str, name: str) -> str | None:
    m = re.search(rf"\n {{8}}{name}:(.*?){NEXT_KEY}", step, re.S)
    return m.group(1) if m else None


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_every_widget_is_in_a_try_it_frame(path):
    for sid, step in steps(path):
        lab = field(step, "lab")
        if field(step, "mount") is not None:
            assert lab, f"{path.name}, step {sid}: it mounts a widget, so it needs lab: {{ kind, live, do, html }}"
        if not lab:
            continue
        kinds = re.findall(rf"kind:\s*{STR}", lab)
        assert kinds, f"{path.name}, step {sid}: each lab needs a kind"
        for k in kinds:
            assert k in KINDS, f"{path.name}, step {sid}: kind {k!r} is not one of {sorted(KINDS)}"
        assert len(re.findall(r"\bdo:", lab)) == len(kinds), f"{path.name}, step {sid}: each lab needs a do: line, what to do"
        if "ask the model" in kinds:
            assert "live: true" in lab, f"{path.name}, step {sid}: an \"ask the model\" lab calls the model, so it's live: true"


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_a_step_body_is_plain_prose(path):
    for sid, step in steps(path):
        body = field(step, "body") or ""
        assert "ls-note" not in body and "<aside" not in body, f"{path.name}, step {sid}: an aside goes in note: (one per step)"
        assert not re.search(r'<div id="', body), f"{path.name}, step {sid}: a widget goes in lab: {{ html }}, not in the body"
        # The one exception: a small illustration you play with while you read (Unit 1's word game) may sit in the
        # Read as a <figure>, with no frame of its own. Anything that runs your code or the model is a Try it.
        for fig in re.findall(r"<figure\b[^>]*>", body):
            assert 'class="gw-fig"' in fig, f"{path.name}, step {sid}: only Unit 1's word game is a figure in the Read; a widget goes in lab"
        for name, words in (("body", body), ("lab", field(step, "lab") or ""), ("note", field(step, "note") or "")):
            hit = ANY_EMOJI.search(re.sub(r"<[^>]+>", "", words))
            assert not hit, f"{path.name}, step {sid}: no emoji in the {name} ({hit.group()!r}). The step's one emoji is in its name"


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_no_emoji_on_buttons_headings_or_the_lead(path):
    text = path.read_text(encoding="utf-8")
    lead = re.search(r"\n {4}lead:(.*?)\n {4}\w+:", text, re.S)
    words = [("the lead", lead.group(1) if lead else "")]
    words += [("a button", b) for b in re.findall(r"<button[^>]*>([^<]*)", text)]
    words += [("a heading", h) for h in re.findall(r"<h4[^>]*>([^<]*)", text)]
    words += [("a label", lb) for lb in re.findall(r'class="ls-lab"[^>]*>([^<]*)', text)]
    for where, w in words:
        hit = ANY_EMOJI.search(w)
        assert not hit, f"{path.name}: no emoji on {where} ({w.strip()[:40]!r}). A label says it in words"


# The course levels: a file in web/learn/ is a "unit" (Unit 1 · LLM & prompt) and what the code calls a step is a
# "lesson" (Lesson 3 of 8). The old labels must not come back: "Lesson 5" in a page's words means the unit now.
@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_a_unit_page_does_not_use_the_old_names(path):
    text = path.read_text(encoding="utf-8")
    old = re.search(r"(?<![\w.])(Lessons? \d+|Steps? \d+ of|Steps? \d+ ·)", text)
    assert not old, f"{path.name}: {old.group()!r} is the old name. A cross-reference says 'Unit N'"


def test_the_engine_labels_use_the_new_names():
    js = (LEARN / "lesson.js").read_text(encoding="utf-8")
    assert not re.search(r"Step \$\{|Step \d|Steps? in this|Earlier steps|How steps work", js), "lesson.js still shows 'Step N of'"
    assert "Lesson ${at + 1} of ${S}" in js and "Unit ${L.n} ·" in js
    assert not re.search(r"Lesson \$\{(L\.n|k)\}", js), "a unit is 'Unit N', a lesson is 'Lesson N of M'"
    # The unit's last questions are its Quiz (the owner, 2026-12-15: shorter than "Final check"); a lesson's one
    # question stays its Quick check. Comments may still say final check; the words on the page may not.
    shown = "\n".join(line.split("//")[0] for line in js.splitlines())
    assert not re.search(r"[Ff]inal check", shown), "the unit's last questions are the Quiz on the page, not the Final check"
    assert '"Quick check"' in js and 'Take the quiz' in js


def test_every_unit_opens_on_an_intro_that_says_what_you_will_learn_and_points_to_kai():
    """The Intro says what the unit teaches, not where to click: plain goals, Kai, and a foot that starts the next
    lesson. The pills are the menu."""
    js = (LEARN / "lesson.js").read_text(encoding="utf-8")
    assert 'data-at="-1"' in js and '"intro"' in js, "the Intro is the first pill, screen -1, at #intro"
    intro = js[js.index("const introHtml"):js.index("function draw()")]
    for words in ('"Goal")', "Ask Kai about this unit", "Ask something else"):
        assert words in intro, f"the Intro is missing {words!r}"
    assert "questions on the whole unit" not in js and "du-goal final" not in js and '"final")' not in intro, \
        "no Final check card on the Intro: the final check is the last pill, and the foot points there once the lessons are done"
    foot = js[js.index("const introFoot"):js.index("// The bottom bar:")]
    assert "Start lesson ${i + 1}" in foot and "Next: <b>" in foot, "the Intro's foot names the first lesson not done and starts it"
    assert "Take the quiz" in foot and "Next unit →" in foot, "then the quiz, then the next unit"
    assert 'data-kai="${esc(q)}"' in intro, "each of Kai's question chips asks Kai that question"
    # A unit's concept map (mapHtml, COURSE_SOP B9) opens each lesson from its term in the picture: that's the one
    # way in from the Intro besides the foot. No lesson chips, no list of Start buttons.
    body = intro[intro.index("const introHtml"):intro.index("const mapHtml")] + intro[intro.index("// \"Builds from Penny's spec\""):]
    assert not any(w in body for w in ("data-at=", "du-lchip", "du-start", "canFrom")), \
        "the Intro is not a menu: no lesson chips or Start buttons, only the goals or the unit's map"
    assert '<ul class="du-goals">' in body and "L.can.map" in body, "one plain line per goal"
    assert "data-final" in foot, "the final check opens from the foot once the lessons are done"
    kai = (LEARN.parent / "kai.js").read_text(encoding="utf-8")
    assert "ask(b.dataset.kai)" in kai, "a data-kai chip with a question asks it"


def test_each_time_label_shows_once():
    """A lesson's minutes are on its tab; the unit's are one chip on the Intro (the total, then "N min left" once
    begun); the next step's are in the Intro's foot. Not again on the Intro tab, the lesson chips, the core pill, the
    or the lesson's header. Minutes left count the lessons not done, the foot's rule."""
    js = (LEARN / "lesson.js").read_text(encoding="utf-8")
    intro = js[js.index("const introHtml"):js.index("function draw()")]
    assert "min in all" not in js, "the Intro tab has no minutes: the Intro's own chip says them"
    assert "${time[i]} min" not in intro and "coreMins" not in js, "no minutes on the lesson chips, the core pill or Start"
    assert "du-left" not in js and "min left</b>" not in js, "the lesson header is 'Lesson N of M', with no minutes"
    assert "`${mins} min left` : `${total} min`" in intro, "one time chip: the total, then the minutes left"
    assert "stepDone(i) ? 0 : time[i]" in js, "minutes left count the lessons not done, not the ones not opened"
    assert "${time[i]} min</small>" in js[js.index("const pillList"):js.index("// When the pills don't fit")], \
        "each lesson's tab keeps its minutes"


# On the Intro, the Goal is a short list of plain goals, and Kai offers three questions to ask
# (guide.asks). The goals don't point at lessons: the pills do that.
@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_the_goals_are_a_short_list_and_kai_offers_three_questions(path):
    text = path.read_text(encoding="utf-8")
    can = strings(re.search(r'\n    can:\s*\[(.*?)\],\n', text, re.S).group(1))
    assert 2 <= len(can) <= 3, f"{path.name}: {len(can)} goals; the Intro wants 2 or 3"
    assert "canFrom" not in text, f"{path.name}: goals no longer list lessons"
    asks = re.search(r'guide:\s*\{[^\n]*asks:\s*\[(.*?)\]\s*\}', text)
    assert asks and len(strings(asks.group(1))) == 3, f"{path.name}: guide needs asks: [three questions for Kai]"
    for q in strings(asks.group(1)):
        assert q.endswith("?") and len(q) <= 60, f"{path.name}: {q!r} should be a short question"

def test_the_trophy_bump_does_not_push_a_phone_sideways():
    """The 🏆 bumps to 1.22x. As a full-width block that overflowed a 390px screen by 23px; sized to the emoji, it can't."""
    css = (LEARN.parent / "style.css").read_text(encoding="utf-8")
    rule = css[css.index(".du-trophy {"):]
    assert "width: fit-content" in rule[:rule.index("}")]


def test_across_chats_puts_the_three_ways_to_sort_right_above_the_sort():
    # Remember, Look it up and Forget are the sort's own legend, not the Read's. The sort comes first, since its cards
    # say what each pile means; then the Look it up pile at work (the lookup), then the Remember pile (the sketch).
    step = dict(steps(LEARN / "memory.html"))["across"]
    body, lab = field(step, "body"), field(step, "lab")
    assert "ls-cards3" not in body and "sort it" not in body
    cards, sort, rec, mem = (lab.index(s) for s in ('class="ls-cards3"', 'id="ac-sort"', 'id="ac-rec"', 'id="ac-mem"'))
    assert cards < sort < rec < mem, "the cards, the facts to sort, then the lookup, then the sketch"
    for b in ("Remember", "Look it up", "Forget"):
        assert f"<b>{b}</b>" in lab[cards:sort]
    # The task checks the sort, so it sits under the sort's Try it, not under the sketch at the end.
    assert lab.index("taskHere: true") < sort and lab.count("taskHere") == 1


def test_a_try_it_can_hold_its_lessons_task():
    # By default the task sits under the last Try it with a widget; a Try it marked taskHere takes it instead.
    js = (LEARN / "lesson.js").read_text(encoding="utf-8")
    assert "const marked = ls.findIndex((lb) => lb.taskHere);" in js
    assert "const taskAt = marked >= 0 ? marked : ls.reduce((k, lb, i) => lb.html ? i : k, ls.length - 1);" in js


UK = re.compile(r"\b(behaviour|colour|favourite|neighbour|honour|labell|modell|travell|cancell|judgement|catalogue|centre|licence"
                r"|organis|recognis|realis|apologis|prioritis|summaris|customis|analys(?:e|ed|es|ing)\b)\w*", re.I)
SAID_BY_A_CUSTOMER = ("can I swap it for another colour", "Want to swap it for another colour")  # a customer's own words, a key in recorded vectors


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_the_pages_spell_the_us_way(path):
    """The store and Penny write US English (color, behavior), and the course teaches behavior evals, so a unit never
    says "behaviour". Unit 10 had it three times and Unit 13 once; the 2026-12-17 wording pass found neighbour in Unit 0,
    favourite in Unit 1 and judgement in two more, so the check reads every common UK spelling (COURSE_SOP C12). Code
    comments may say colour."""
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"/\*.*?\*/|<!--.*?-->|(?<![:\"'])//[^\n]*", "", text, flags=re.S)
    for quote in SAID_BY_A_CUSTOMER:
        text = text.replace(quote, "")
    assert not UK.search(text), f"{path.name}: write the US way, not {UK.search(text) and UK.search(text).group(0)}"


def test_a_count_and_a_quoted_message_say_whose_they_are():
    """The 2026-12-06 cold reads of Units 0 to 12: plan#kit's "0 of 5 given" didn't say given what, with nine cards to
    pick from, and knowledge#unread's Read said "Maya's kettle light" over a message that says "My kettle's light", so
    the reader didn't know who "my" was (COURSE_SOP G8)."""
    plan = (LEARN / "plan.html").read_text(encoding="utf-8")
    assert "of 5 given" not in plan and "of the 5 she needs" in plan
    know = (LEARN / "knowledge.html").read_text(encoding="utf-8")
    assert "Maya writes in: her kettle light" in know, "the Read says Maya is the one writing the message"


def test_the_words_match_what_the_screen_draws():
    """The 2026-12-06 cold reads of Units 0 to 12: memory#tools said a call sends what's "ringed", over a violet dashed
    outline; plan#kit's "Chats never passed to a person" read two ways; loop#limit said "tokens in altogether" and
    "not 6,498", a sum no one had made (COURSE_SOP G8)."""
    pages = {p.name: p.read_text(encoding="utf-8") for p in LEARN.glob("*.html")}
    for name, text in pages.items():
        body = re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)  # the code's own comments may say ringed
        assert "ringed" not in body, f"{name}: the screen draws a dashed outline, so say that"
        assert "in altogether" not in body, f"{name}: say tokens in all"
    assert "Chats never passed to a person" not in pages["plan.html"] and "Chats Penny handled alone" in pages["plan.html"]
    assert "a dashed outline" in pages["loop.html"]


def test_a_number_the_course_picks_says_it_is_a_pick():
    """2026-12-06: a learner asked why Unit 15 counts a reopen within 48 hours, and whether that's a standard. It's
    a pick (teams use 24 hours to 7 days), so the Note says so and what a longer window trades (COURSE_SOP C14)."""
    value = (LEARN / "value.html").read_text(encoding="utf-8")
    note = value[value.index('{ id: "resolved"'):]
    note = note[note.index("note: `"):]
    note = note[:note.index("`,")]
    assert "window is your choice" in note and "not a standard" in note, "Unit 15's Note says the window is a pick"
    assert "blender label" in note, "and what a longer window would catch"
    glossary = (LEARN.parent.parent / "GLOSSARY.md").read_text(encoding="utf-8")
    row = next(r for r in glossary.splitlines() if r.startswith("| **Reopen** |"))
    assert "window you pick" in row and "no standard" in row, "the glossary row says the window is a pick"


def test_a_block_a_unit_renders_hidden_stays_hidden():
    # A class with its own display (grid, flex) beats the hidden attribute unless a [hidden] rule says otherwise: Unit 16's
    # four-parts key showed before its button was pressed (found in the 2026-12-09 review).
    shared = (LEARN.parent / "style.css").read_text(encoding="utf-8")
    bad = []
    for f in sorted(LEARN.glob("*.html")) + sorted(LEARN.glob("*.js")):
        src = f.read_text(encoding="utf-8")
        css = src + shared
        for cls in sorted(set(re.findall(r'class="([\w-]+)[^"]*" hidden', src))):
            if re.search(r"\." + re.escape(cls) + r"\s*\{[^}]*display\s*:", css) and not re.search(r"\." + re.escape(cls) + r"\[hidden\]", css):
                bad.append(f"{f.name}: .{cls}")
    assert not bad, bad
