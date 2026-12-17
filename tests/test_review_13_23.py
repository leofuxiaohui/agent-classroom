"""Units 13 to 23 review (2026-12-06): the small fixes from the cold reads, kept here so they don't slip back.
The browser side is UAT rows 427 and 431 (scripts/uat/review_13_23.py), and 435 (scripts/uat/reopen_four.py).
Run: uv run pytest -q tests/test_review_13_23.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEARN = ROOT / "web" / "learn"
read = lambda name: (LEARN / name).read_text(encoding="utf-8")


def test_the_resolution_rate_moves_on_the_real_reopens_not_the_picks():
    """A wrong pick lowered the rate, so the rate read like a score (Unit 15, value#resolved)."""
    src = read("value.html")
    line = src[src.index("const reopenLine"): src.index("// ---- 2. CSAT")]
    assert "REOPEN[i].answer === 0" in line, "count the chats that really are reopens"
    assert "p === 0" not in line, "never count the reader's own picks"
    assert "reopens you marked" not in line


def test_the_reopen_sort_has_one_chat_per_case():
    """You asked why it took 8 chats (2026-12-06, COURSE_SOP I11, UAT row 435): they taught three cases, two or three
    times each. Now one chat per case the 48-hour rule decides, and each of the hint's two questions is tested once."""
    src = read("value.html")
    block = src[src.index("const REOPEN = ["): src.index("const reopenLine")]
    cards = re.findall(r'later: "([^"]*)", answer: (\d)', block)
    assert len(cards) == 4, cards
    nexts = [later for later, _ in cards]
    assert nexts[0] == "Next: nothing.", "a chat nothing came after"
    assert "30 hours later" in nexts[1] and "napkins" in nexts[1], "the same thing inside 48 hours"
    assert "20 hours later" in nexts[2] and "knife" in nexts[2], "a different thing, inside 48 hours, so only 'same thing?' decides it"
    assert "3 days later" in nexts[3] and "same lid" in nexts[3], "the same thing past 48 hours"
    assert [a for _, a in cards] == ["1", "0", "1", "1"], "one reopen"
    for gone in ("Has my refund", "Dutch oven", "air fryer", "link has expired"):
        assert gone not in block, gone
    assert 'show: "The reopen: CP-1004. The skillet\'s follow-up asks about a knife, a different thing, and the blender lid came back after 72 hours, so the rule counts neither." }' in src


def test_the_redact_box_opens_on_a_sample():
    """An empty box sent nothing on the first press of Show (Unit 23, observe#redact)."""
    src = read("observe.html")
    body = src[src.index("function redact(el)"): src.index("Lesson.start(")]
    assert "box.value = SAMPLES[0][1]" in body, "the box opens on the first sample"
    assert 'dispatchEvent(new Event("input"))' in body, "so its sample chip shows pressed"


def test_other_shapes_opens_with_no_pick():
    """The outage was picked for you, so the first press changed nothing (Unit 8, trace#ends)."""
    src = read("trace.html")
    body = src[src.index("function ends(el)"): src.index("Lesson.start(")]
    assert '"data-e", null)' in body
    assert not re.search(r'go\("outage",\s*false\)', body)


def test_check_again_always_says_it_ran():
    """A Check again that changed nothing looked broken (Unit 16, the Your work box)."""
    src = read("lesson.js")
    body = src[src.index("function checkWork(b)"): src.index("// Share a finished unit")]  # the whole function
    assert "du-checked" in body and 'aria-live", "polite"' in body
    # the result, not "no change yet": after an edit that left it passing, that read as the edit going unseen
    assert "the same result as before" in body and "updated, now" in body and "no change yet.`" not in body


def test_where_the_key_lives_names_no_script():
    """Unit 18's sort said go_live.py: the launch check is named as Unit 14 names it."""
    src = read("host.html")
    keys = src[src.index("const KEYS = ["): src.index("];", src.index("const KEYS = ["))]
    assert "go_live" not in keys
    assert "launch check from Unit 14" in keys


# ---- UAT row 431: the second batch of small fixes ----

def test_the_framework_legend_names_the_line_its_number_is_on():
    """❷ sat on max_steps while the legend said check_return (Unit 24, beyond#framework; Unit 19 until 2026-12-08)."""
    src = read("beyond.html")
    body = src[src.index("function fwCode(el)"): src.index("function fwCode(el)") + 2500]
    assert "first = {}" in body and "shortMark(first[k])" in body, "the legend is built from the marked lines"
    paint = src[src.index("function paint("): src.index("const shortMark")]
    assert "first[r.k] = m[0]" in paint


def test_a_box_that_scrolls_sideways_shows_its_edge():
    """Code ran off the right of a phone with no cue that it scrolls (Unit 19). Penny in a framework's code wraps
    now, so nothing hides (tests/test_framework_code.py); the sketch, seam and MCP boxes still scroll and shade."""
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    head = "#rs-sketch .ag-pre, #rs-seam .ag-pre, #rs-mcp .ag-pre {  /*"
    rule = css[css.index(head): css.index(head) + 700]
    assert "local" in rule and "scroll" in rule and "radial-gradient" in rule


def test_write_a_skill_never_shows_a_send_that_didnt_happen():
    """With no description the message stayed pressed and the error sat far below it (Unit 22, skills#write)."""
    src = read("skills.html")
    body = src[src.index("function write(el)"): src.index("function write(el)") + 3500]
    empty = body[body.index("if (!desc)"): body.index("return; }", body.index("if (!desc)"))]
    assert "pressed(" in empty and ", null)" in empty, "nothing sent, nothing pressed"
    assert 'aria-invalid", "true"' in empty, "the empty box itself is marked"
    assert body.index("if (!desc)") < body.index("pressed(el.querySelector(\".ls-pick\"), b)")


def test_on_a_phone_a_skill_line_takes_the_width():
    """Delete squeezed each line into a tall column on a phone (Unit 22, skills#enforce)."""
    src = read("skills.html")
    assert re.search(r"@media \(max-width: 560px\) \{ \.sk-lines li \{ grid-template-columns: minmax\(0, 1fr\); \}", src)


def test_refresh_says_it_ran():
    """Refresh on Unit 23's live lesson changed nothing on screen, so it looked broken (rule I10)."""
    src = read("observe.html")
    body = src[src.index("function status(el)"): src.index("function status(el)") + 2200]
    assert "du-checked" in body and "nothing new since the last check" in body and "updated" in body
    assert "check(true)" in body and "check(false)" in body, "the first load writes no note; a press does"


def test_unit_21_says_what_comes_next_and_names_its_lines():
    src = read("vectors.html")
    assert "Now pick a second sentence" in src, "one pick says what's next (numbers)"
    assert '<span class="q">Customer asks</span><span class="m">${esc(bot)} replies</span><span class="r">Cosine similarity</span>' in src, \
        "the columns are named, so a row is plainly a question and what the bot says back (cutoff, COURSE_SOP E18)"
    assert "“Sorry, I can't help with that.”" in src and "Over the line:" not in src and 'class="vx-cex"' not in src, \
        "the line flips the bot's reply; no side headers or proof sentence to decode (cutoff, COURSE_SOP E18)"
    assert '"doesn\'t answer it" : "it had the answer"' in src and 'mistake${n > 1 ? "s" : ""}' in src, \
        "a row on the wrong side says why, and one count names the mistakes (cutoff, COURSE_SOP E18)"
    assert '<span class="m">${rep}${Chunk.button({ article: p.article, section: p.section, q: p.q })}</span>' in src, \
        "each row's reply has its closest chunk's Full chunk, over the line or under it (cutoff, COURSE_SOP F33)"
    assert """her prompt's rule does the rest, as in ${link(3, "Unit 3, lesson 2", "chunks")}""" in src, \
        "the Note's fix for a wrong chunk over the line leads to Unit 3, lesson 2, where the student asks the model with that rule (cutoff)"
    assert "The dashed line is" not in src and "penny-at" not in src, "no second, dashed line to name (cutoff, COURSE_SOP E18)"
    assert 'class="nlab"' in src, "the three closest dots are numbered like the list (map)"
    assert "The two asks above don't change it" in src, "which control changes the store (switch)"


def test_units_15_to_20_small_wording():
    value = read("value.html")
    cost = value[value.index("function cost(el)"): value.index("// ---- 4. the business case")]
    assert '<p class="no">' not in cost, "a sum isn't an error: gray, not red"
    assert "Total ${usd(total)} ÷" in cost, "the sum is shown"
    assert "Max steps 1 (one model call per reply)" in read("fix.html")
    prove = read("prove.html")
    red = prove.split('{ id: "red"', 1)[1].split('{ id: "break"', 1)[0]
    assert "steps: [" in red and red.count("`,") >= 2, "the red Try it is a numbered list, of three presses (row 488)"
    assert 'caseLink("d25", ' in red and '">d25 in Review</a>' in red and "label at least 10" not in red  # fills the case in (row 569)
    assert "numbers in the Takeaway" not in prove and "on a bigger model" in prove and 'cost: "1×"' in prove  # Luna is the cheapest row of the table
    assert "Pick a case to see what it sees" in read("host.html")
    voice = read("voice.html")
    assert "🎧 What you hear" in voice and "the moment you stop" in voice and "while the model writes the rest" in voice  # two lanes, switches that say what they do (row 630)
    assert "a few written lines on how to talk out loud" in voice


def test_the_star_never_covers_a_map_number():
    """On a phone the closest dot's 1 sat under the star (Unit 21, vectors#map)."""
    src = read("vectors.html")
    body = src[src.index("const nlab = "): src.index("const draw = (M)")]
    assert "x - sx" in body and "y - sy" in body, "the number sits on the far side from the star"
    draw = src[src.index("const draw = (M)"): src.index("const draw = (M)") + 2500]
    assert draw.index('class="star"') < draw.index("nlab("), "numbers are drawn after the star, on top"


def test_unit_23_says_up_top_it_needs_a_terminal():
    """A unit that needs a terminal says so in needs:, the pill beside the unit's time; lead: isn't on the page.
    Unit 23 needs none since 2026-12-16: Trace export sends from the page and Find the worst reads the site's own
    receiver, so Phoenix and the .env builders are folds, and a pill saying a lesson needs one was false (C11)."""
    src = read("observe.html")
    assert "    needs:" not in src
    lead = src[src.index("    lead:"): src.index("    pov:", src.index("    lead:"))]
    assert "terminal" not in lead, "the lead is only in Kai's index: the page never shows it"
    js = read("lesson.js")
    assert 'L.needs ? `<span class="du-needs">${esc(L.needs)}</span>`' in js, "the Intro's facts line shows it"


def test_when_skills_pay_counts_the_whole_chat():
    """Unit 22, skills#label counted one message, where Skills on always read less, so why Penny's switch is off sat only
    in the Note. The owner kept that look (a skill's name to load it, 4, 40 or 400 skills, two bars), and the bars now
    count Riley's return chat: 2 calls off, and on one more per load, with a loaded skill in every call after its load.
    So with returns loaded off wins at 4 and on at 40, and a line under the bars says why (G27)."""
    src = read("skills.html")
    body = src[src.index("  const COUNTS"): src.index("  // ---- 3.")]
    assert "const COUNTS = [4, 40, 400];" in body and 'data-s="${esc(s.name)}"' in body, "the old look: load buttons, three sizes"
    assert "const off = 2 * (base + bodies * k), calls = 2 + loads.length;" in body, "off: every line in both calls"
    assert "calls * (base + head + lines * k) + load" in body and "t * (loads.length + 1 - i)" in body, "on: one call per load"
    assert body.index('class="sk-bars"') < body.index('data-row="verdict"'), "the finding sits under the bars"
    for line in ("Skipping four short skills saves less than ${more}.", "Skipping ${c} skills' lines in every call saves more than ${more}."):
        assert line in body, line
    lesson = src[src.index('{ id: "label"'): src.index('{ id: "enforce"')]
    assert "Over that whole chat" in lesson and "23%" in lesson
    assert "how many skills" in lesson and "5 pages" in lesson, "the check is a new case on what she skips, not the Read's words"


def test_asks_not_enforces_shows_both_runs_side_by_side():
    """Unit 22, skills#enforce: the only result was the code's refusal, the same both runs, so the owner couldn't follow
    it, even with a same-answer cue. Now the run with the window line opens in its column and one press fills the
    other: what Penny tells Jordan changes, what the code does stays the same (COURSE_SOP G28)."""
    src = read("skills.html")
    body = src[src.index("  function enforce(el)"): src.index("  // ---- 5.")]
    assert "With the window line" in body and "Without it" in body, "two columns, one per run"
    assert 'class="ef-tag diff">changed' in body and 'class="ef-tag same">same' in body, "each row says which one changes"
    assert 'K("enforce", { drop: [] })' in body and 'K("enforce", { drop: [WIN] })' in body, "the code is asked both ways"
    assert "What she reads" not in body and "Ask the code" not in body and "sk-same" not in body, "the old result is gone"
    assert "Real replies, recorded" in body, "the replies say they were recorded"


def test_the_made_up_csat_view_says_so_where_you_press_it():
    """Everyone, if all had answered read like a real report; its one caveat sat under the reopens (Unit 15, rule A10)."""
    src = read("value.html")
    body = src[src.index("function csat(el)"): src.index("// ---- 3. cost per resolution")]
    assert "`All ${all} (made up)`" in body, "the button says made up"
    assert "if all had answered" not in src
    line = body[body.index('class="vl-madeup"'): body.index("</p>", body.index('class="vl-madeup"'))]
    assert "You can't see this in a real week" in line and "reopens" in line, "why you can't, and what to read instead"
    assert body.index('class="vl-madeup"') < body.index('class="vl-bars"'), "under the score, before the bars"
    assert "A made-up view" not in body, "the caveat at the foot is gone"


def test_skills_names_the_description_once_and_never_has_her_fill_in_a_skill():
    """Unit 22 review (2026-12-15): Which skill? asked “did she fill it in right?”, where *it* read as the skill, while
    the Final check says a skill has no inputs; and the unit called the description a *label* in three places, a word
    no lesson defines (COURSE_SOP A1, C1). The inputs are the tool's, and the description keeps its one name."""
    src = read("skills.html")
    assert "fill it in" not in src, "a skill has no inputs: say the tool's inputs"
    assert src.count("fill in the tool's inputs right") == 3, "the Read, the idea and the map node"
    page = re.sub(r"//[^\n]*", "", src).split("Lesson.start(", 1)[1]  # code comments and keys may say label
    assert not re.findall(r'(?<!")\b[Ll]abel\b(?!"|\s*:)', page), "the description is called a description, never a label"


def test_unit_22_review_order_meter_and_write():
    """The owner's go on the Unit 22 review (2026-12-15): Which skill? comes before When skills pay, so use_skill is
    seen before it's priced; the meter opens on its finding (returns loaded, four skills); and four wording fixes.
    Write a skill keeps its old layout (the owner liked the Before): the lines open, the send under the file."""
    src = read("skills.html")
    ids = re.findall(r'\{ id: "(\w+)", short:', src)
    assert ids == ["ctx", "sort", "pick", "label", "enforce", "write"], ids
    meter = src[src.index("  function meter(el)"): src.index("  // ---- 3.")]
    assert 'loaded = new Set(["returns"])' in meter and "let at = 0," in meter and "picked" not in meter
    w = src[src.index("  function write(el)"): src.index("const val = (id)")]
    assert w.index('id="sk-w-desc"') < w.index('id="sk-w-body"') < w.index('id="sk-w-file"') < w.index('class="ls-pick"') and "<details" not in w
    assert "prompt, tool, search, skill or never" in src and src.count("skill or never") == 2, "the idea and its map node"
    assert "With the Skills switch on" not in src and "Every help article" not in src
    assert "Code can't stop her saying a number" not in src and "Code checks what she does, not every word she says" in src


def test_recorded_skill_chats_grade_as_the_lesson_says():
    """workshop/skills_chats.json (scripts/skill_examples.py chats) holds 3 recordings a message: each passes every level
    the lesson grades, and the yes line deleted fails, so the count line reads 3 of 3 and 0 of 3. The shown mugs chat asks
    before Riley's "Yes, 2 sets", so it reads in order."""
    import json
    from workshop import skill_lab
    rec = skill_lab._chats()
    assert rec["credit_limit"] == 15 and set(rec["shown"]) == set(rec["chats"])
    calls = lambda chat: [(i, x) for i, t in enumerate(chat) for x in t["tools"]]
    for key, chats in rec["chats"].items():
        assert len(chats) == 3, key
        for chat in chats:
            did = calls(chat)
            skills = [x["arguments"]["name"] for _, x in did if x["name"] == "use_skill"]
            if key == "Where's my kettle?":
                assert not skills and re.search(r"in transit|tacoma", chat[-1]["penny"], re.I)
                continue
            tool = {"no_yes": "start_return", "Return my pan": "start_return", "Put 2 mugs in my cart": "add_to_cart",
                    "Can I get credit for a late box?": "request_credit"}[key]
            turn, call = next((i, x) for i, x in did if x["name"] == tool)
            assert len(skills) == 1
            if key == "Return my pan":
                assert turn == 1 and call["arguments"]["order_id"] == "CP-1006" and "warp" in call["arguments"]["reason"].lower()
            elif key == "no_yes":
                assert turn == 0, "started before Riley's yes"
            elif key == "Put 2 mugs in my cart":
                assert call["arguments"]["quantity"] == 2 and call["result"]["added"]
            else:
                assert call["arguments"]["order_id"] == "CP-1006" and call["result"]["credited"]
    mugs = rec["chats"]["Put 2 mugs in my cart"][rec["shown"]["Put 2 mugs in my cart"]]
    assert mugs[0]["penny"].rstrip().endswith("?")
    assert json.loads(skill_lab.CHATS.read_text(encoding="utf-8"))["model"]
