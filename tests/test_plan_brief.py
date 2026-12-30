"""Unit 0 writes Penny's spec. Test first has one test for each topic Her role sorts, in its order and in its
words, the nevers too, and each is checked by real cases in evals/, so the two lessons and the evals can't drift apart.
Test first comes right after Her role, and Permissions & handbook then gives her what those tests need."""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "web/learn/plan.html").read_text(encoding="utf-8")


def cases():
    out = {}
    for f in ("evals/cases.yaml", "evals/catalog_cases.yaml"):
        for c in yaml.safe_load((ROOT / f).read_text(encoding="utf-8")):
            out[c["id"]] = c
    return out


def inbox():
    block = PAGE[PAGE.index("const INBOX = ["):PAGE.index("const TOP")]
    return re.findall(r'\{ text: "((?:[^"\\]|\\.)*)", n: \d+, is: "(job|never)"', block)


def page_tests():
    block = PAGE[PAGE.index("const TESTS = ["):PAGE.index("const ORDER")]
    return [(t, re.findall(r'"([a-z-]+)"', ids), re.findall(r'\["([^"]+)", "', picks))
            for t, ids, picks in re.findall(r'topic: "((?:[^"\\]|\\.)*)", ids: \[([^\]]*)\],\s*picks: \[(.*?)\] \}', block, re.S)]


def test_test_first_has_one_test_per_inbox_topic_in_its_order_the_nevers_too():
    topics = inbox()
    assert len(topics) == 6 and [k for _, k in topics].count("never") == 3, topics
    assert [t for t, _, _ in page_tests()] == [t for t, _ in topics], "same topics, same words, same order as Her role"
    assert "INBOX.find((m) => m.text === t.topic).is" in PAGE, "each card's Her job / She never tag comes from the inbox"


def test_each_test_is_checked_by_real_eval_cases():
    known = cases()
    for topic, ids, _ in page_tests():
        assert ids, topic
        for cid in ids:
            assert cid in known, f"{topic}: {cid} isn't a case in evals/"


def test_the_right_line_is_never_the_longest():
    for topic, _, picks in page_tests():
        assert len(picks) == 3, topic
        assert len(picks[0]) < max(len(p) for p in picks[1:]), f"{topic}: the right line gives itself away"


def test_test_first_comes_right_after_her_role_and_the_handbook_serves_its_tests():
    """Job description, then interview answers, then day-one access: the six topics are still fresh for the tests,
    and each permission or article she needs points back to the test that needs it."""
    steps = PAGE[PAGE.index("steps: ["):PAGE.index("quiz: [")]
    assert re.findall(r'\{ id: "([a-z]+)", short:', steps) == ["what", "job", "tryout", "kit", "number"]  # What is an agent? comes first (2026-12-22)
    kit = PAGE[PAGE.index("const KIT = ["):PAGE.index("const KIT_ROWS")]
    topics = [t for t, _ in inbox()]
    needed = re.findall(r'label: "([^"]+)", need: true, why: "([^"]+)"', kit)
    assert len(needed) == 5, needed
    for label, why in needed:
        if label != "Chat history":  # every job needs it, not one test
            assert any(f"“{t}”" in why for t in topics), f"{label}: say which test needs it"
    assert "what her tests need" in steps


def test_customer_words_are_quoted_in_italics_in_both_lessons():
    assert '<b>“${esc(m.text)}”</b>' in PAGE and re.search(r"\.pi-top b \{[^}]*font-style: italic", PAGE)
    assert '<span class="pt-say">“${esc(t.topic)}”</span>' in PAGE and re.search(r"\.pt-say \{[^}]*font-style: italic", PAGE)


def test_the_spec_saves_in_the_browser_and_copies_or_downloads_as_markdown():
    assert "SPEC.KEY" in PAGE and "SPEC.written()" in PAGE
    assert "navigator.clipboard" in PAGE and "Copy as Markdown" in PAGE and "Download .md" in PAGE
    for part in ('"job"', '"kit"', '"tryout"', '"number"'):
        assert f"mark({part})" in PAGE, part


def test_the_spec_is_what_unit_0_hands_you_on_its_end_screen():
    """The spec isn't on Unit 0's Intro: it's the unit's output, whole on the end screen with Copy and Download.
    /learn/plan#spec opens it there once the final check is done, and before that the next part to write."""
    assert re.search(r'output: \{\s*id: "spec"', PAGE) and "intro: {" not in PAGE
    js = (ROOT / "web/learn/lesson.js").read_text(encoding="utf-8")
    assert "L.output.html()" in js and "toOut" in js and "quizDone() === Q ? last :" in js
    assert '<section class="du-output"' in js, "its own class: .du-out is the hidden Back to Learn link"
    out = PAGE[PAGE.index("output: {"):]
    out = out[:out.index("mount:")]
    assert "SPEC.doc(W)" in out and "copyRow()" in out, "the end screen shows the whole spec, with Copy and Download"
    assert 'if (location.hash !== "#spec") return;' in PAGE, "before the final check, #spec shows the spec so far on top of a lesson"
    # One name per part everywhere, the hiring steps (the lesson's tab and title, the spec, SPEC.md, the docs). The
    # whole spec is her job description, a phrase every learner knows; Lesson 1 is only her role, a part of it.
    names = ["📝 Her role", "🧪 Tests before build", "🔑 Permissions & handbook", "🎯 Success metric"]
    assert re.findall(r'short: "([^"]+)", title: "([^"]+)"', PAGE)[1:] == [(n, n) for n in names]  # after What is an agent?, which writes no part
    spec = (ROOT / "web/learn/spec.js").read_text(encoding="utf-8")
    spec_titles = re.findall(r'\{ id: "[a-z]+", title: "([^"]+)", lesson:', spec)
    assert spec_titles == [n.split(" ", 1)[1] for n in names], spec_titles
    md = (ROOT / "SPEC.md").read_text(encoding="utf-8")
    assert re.findall(r"(?m)^## (.+)$", md) == spec_titles and "one-page job description" in md
    # The Intro: its POV says you write her job description, the way you would for a person; the lead names it her spec.
    assert "you write her job description, the same way you would for a person" in PAGE and "Whether she's doing her job" in PAGE
    assert "That job description is her <b>spec</b>. You write it in four steps" in PAGE
    # Say what you leave with: the spec, not "a copy" of something unnamed.
    assert "at the end you have it on one page." in PAGE and "leave with a copy" not in PAGE
    for f in ("web/learn/plan.html", "web/learn/spec.js", "SPEC.md", "GLOSSARY.md", "WORKSHOP.md", "web/landing.html", "web/units.html", "workshop/learn.py"):
        text = (ROOT / f).read_text(encoding="utf-8")
        for old in ("Day-one kit", "day-one kit", "The tryout", "the tryout", "The job\"", "her kit", "hiring plan", "Hiring plan", "📝 Job description", "## Job description", "ogins"):
            assert old not in text, f"{f}: old name {old!r}"


def test_spec_js_has_no_cards_left():
    spec = (ROOT / "web/learn/spec.js").read_text(encoding="utf-8")
    assert "cards(" not in spec and "hook:" not in spec and "sum:" not in spec
    assert "du-start" not in (ROOT / "web/learn/lesson.js").read_text(encoding="utf-8")


def test_every_group_has_a_short_name_for_the_intro_line():
    """A later unit's Intro says "Builds from Penny's spec: her three jobs and what she never does." from these."""
    spec = (ROOT / "web/learn/spec.js").read_text(encoding="utf-8")
    groups = re.findall(r'\{ title: "([^"]+)", short: "([^"]+)"', spec)
    assert len(groups) == 7, groups  # Permissions & handbook has two: her permissions, her handbook
    for title, short in groups:
        assert short == short.lower() and len(short) <= 26, f"{title}: {short!r} should be short and lowercase"
    assert "short: g.short" in spec
    js = (ROOT / "web/learn/lesson.js").read_text(encoding="utf-8")
    assert "l.short" in js and "du-specline" in js


def test_the_last_part_is_the_success_metric_and_the_intro_has_no_stamp():
    """One name for part 4 everywhere: the lesson, the card, SPEC.md and the glossary. The written spec says so in its
    own words ("All four parts written"), with no extra stamp on the heading."""
    spec = (ROOT / "web/learn/spec.js").read_text(encoding="utf-8")
    assert 'title: "Success metric"' in spec and 'short: "🎯 Success metric", title: "🎯 Success metric"' in PAGE
    assert "## Success metric" in (ROOT / "SPEC.md").read_text(encoding="utf-8")
    assert "**Success metric**" in (ROOT / "GLOSSARY.md").read_text(encoding="utf-8")
    for f in ("web/learn/plan.html", "web/learn/spec.js", "SPEC.md", "GLOSSARY.md", "WORKSHOP.md"):
        assert "success number" not in (ROOT / f).read_text(encoding="utf-8").lower(), f
    assert "Hired on paper" not in PAGE and "sp-stamp" not in PAGE


def test_the_inbox_says_what_its_numbers_are():
    # A bare "41" on a card reads like a score. Each count says "messages", and the week's total and the bar's scale
    # come from the cards, so changing a count can't leave the Try it line or the bars behind.
    assert '${m.n === 1 ? "message" : "messages"}' in PAGE
    assert "${WEEK} messages, grouped by topic" in PAGE
    assert "m.n / TOP" in PAGE and "m.n / 41" not in PAGE
    assert "what customers really asked for last week" in PAGE


def test_permissions_and_handbook_are_two_rows_each_with_a_wrong_pick():
    # One pile of chips didn't say which were permissions and which the handbook; each row needs a wrong pick, or the
    # Handbook row would give itself away. The spec splits the same way, under the same chip names.
    kit = PAGE[PAGE.index("const KIT = ["):PAGE.index("function kit(el)")]
    rows = re.findall(r'\{ g: "(can|know)", label: "([^"]+)", need: (true|false)', kit)
    assert {g for g, _, _ in rows} == {"can", "know"}
    for g in ("can", "know"):
        assert {need for gg, _, need in rows if gg == g} == {"true", "false"}, g
    assert sum(need == "true" for _, _, need in rows) == 5
    assert '["can", "🔑 Permissions", "what she can see and do"], ["know", "📖 Handbook", "what she knows"]' in kit
    assert rows[0][1] == "Chat history" and "The chat so far" not in kit
    spec = (ROOT / "web/learn/spec.js").read_text(encoding="utf-8")
    md = (ROOT / "SPEC.md").read_text(encoding="utf-8")
    for head in ("Her permissions: what she can see and do", "Her handbook: what she knows"):
        assert f'title: "{head}"' in spec and f"### {head}" in md, head
    assert '{ text: "Chat history", units: [2] }' in spec and '"The chat so far"' not in spec


def test_each_success_metric_says_how_she_could_make_it_go_up():
    # "Chats with no person", "Rewards never handing off" and "push this up" left learners guessing: each number
    # now says, in one plain line, how she could make it go up, and "fixed" says why 2 days.
    nums = PAGE[PAGE.index("const NUMBERS"):PAGE.index("function number(el)")]
    assert "Chats with no person" not in PAGE and "Rewards" not in nums and "push" not in nums and "gives up" not in PAGE
    assert '"Chats Penny handled alone"' in nums
    for x in ("Chats answered", "Chats Penny handled alone", "Problems fixed"):  # each names its own metric, not "this number"
        assert f'label: "{x}", n: ' in nums and f'says: "{x} goes up ' in nums, x
    assert "This number" not in PAGE and "Tap each number" not in PAGE
    assert "We wait 2 days. If the customer hasn't written back about it, it counts as fixed." in nums


def test_the_done_card_unfolds_the_whole_spec_on_the_page():
    # Picking Problems fixed finishes the spec: read it right there, no copy and paste needed.
    done = PAGE[PAGE.index('<div class="pn-done">'):]
    done = done[:done.index("</div>`")]
    assert '<details class="pn-spec"><summary>Read the whole spec</summary>${SPEC.doc(W)}</details>' in done
    assert done.index("pn-spec") < done.index("copyRow()"), "the spec, then Copy and Download"
    draw = PAGE[PAGE.index("function number(el)"):PAGE.index('<div class="pn-done">')]
    assert 'if (done) mark("number");' in draw, "the success metric is marked written before the spec is drawn"


def test_no_spec_bar_on_unit_0s_lessons():
    """Unit 0's lessons have no spec bar on top: its four chips were the four lesson tabs again, and its count said
    what the tabs and "Lesson 4 of 4" already say. Each lesson's Try it shows what it writes, Success metric unfolds the
    whole spec, and the end screen has it. Only a later unit's "Open the spec" before the final check (#spec) puts the
    spec so far on top of the lesson it lands on."""
    for gone in ("drawStrip", "ps-bar", "ps-parts", "ps-open", "Open spec", "Close spec"):
        assert gone not in PAGE, f"the spec bar is back: {gone}"
    mounts = re.findall(r"mount: \(el\) => \{ (\w+)\(el, \"(\w+)\"\)", PAGE)
    assert mounts == [("soFar", k) for k in ("job", "job", "tryout", "kit", "number")], mounts  # What is an agent? lands on the first part
    so_far = PAGE[PAGE.index("function soFar("):]
    assert so_far.index('if (location.hash !== "#spec") return;') < so_far.index("el.prepend("), "only when you come in on #spec"
