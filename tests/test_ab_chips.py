"""A Try it's task line reads as plain text, and A and B are the colored chips the two sides are headed with (UAT row 299).

The task line was semi-bold, so the words it bolds ("Behind the scenes", "not run") hardly stood out. And the sides were
named "on the left" and "on the right" in some lessons, which is wrong on a phone, where they stack."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
JS = (LEARN / "lesson.js").read_text(encoding="utf-8")


def read(name: str) -> str:
    return (LEARN / name).read_text(encoding="utf-8")


def test_the_task_line_is_plain_text():
    assert re.search(r"\.du-do \{[^}]*font-weight: 400", CSS)
    assert not re.search(r"\.du-do \{[^}]*font-weight: [6-9]00", CSS)


def test_a_bold_a_or_b_becomes_its_sides_chip():
    # lesson.js turns every <b>A</b> and <b>B</b> in a lesson into the heading's chip, glued to the word after it.
    assert 'chip.className = k === "B" ? "ab ab-b" : "ab"' in JS
    assert 'wrap.className = "du-ab"' in JS
    assert ".du-ab { white-space: nowrap; }" in CSS
    assert re.search(r"\.du-ab \.ab \{[^}]*height: 18px", CSS)
    # The nodes it adds aren't news: a Try it's answer still scrolls to what came in, not to a chip (UAT row 210).
    assert "[...m.addedNodes].filter((x) => !mine.has(x) && !tidied.has(x))" in JS  # nor the order numbers tidy() keeps whole


# Each comparison's task line names its sides A and B, as their headings do.
TASKS = {
    "prompt.html": ["3 times each way: <b>A</b> with no prompt, <b>B</b> with this one",
                    "<b>A</b> has just the rule; <b>B</b> has the same rule and 3 examples",
                    "watch what the model does in <b>A</b>, with only the prompt and the tool list",
                    "Pick one change for <b>B</b>, then run both"],
    "knowledge.html": ["<b>A</b> gets your question alone, <b>B</b> gets it with Penny's top 3 chunks pasted in"],
    "memory.html": ["two ways: <b>A</b> as a new request, <b>B</b> with call 1 sent along"],
    "connect.html": ["to ${esc(bot)}'s loop (<b>A</b>), and the loop passes it to the model (<b>B</b>)",
                     "two versions of <code>lookup_order</code>, <b>A</b> and <b>B</b>: what does Riley get from each?"],
    "beyond.html": ["Pick a part: <b>A</b> is ${esc(bot)}'s code, <b>B</b> the same part in the SDK"],
    "observe.html": ["for the reply: <b>A</b> spans sent first, <b>B</b> sent after",
                     "<b>A</b> Skills off against <b>B</b> Skills on"],
    "tools.html": ["ask both, <b>A</b> the FAQ bot and <b>B</b> ${esc(bot)}"],
    "voice.html": ["Ask the same question <b>A</b> as typed, then <b>B</b> as voice"],
    "judge.html": ["${TIMES} times each way: <b>A</b> with the shipped rubric, <b>B</b> with a vague one"],
}


def test_every_comparison_names_its_sides_a_and_b():
    for name, lines in TASKS.items():
        html = read(name)
        for line in lines:
            assert line in html, (name, line)


# Two versions side by side get a teal A and a violet B on their headings (COURSE_SOP E5). These five had headings
# with names and no chips, found in the Dec 6 2026 sweep of every unit.
HEADS = {
    "observe.html": ['<span class="ab">A</span>Inline: ${esc(bot)} sends the spans', '<span class="ab ab-b">B</span>Background: ${esc(bot)} replies',
                     '<dt><span class="ab">A</span>Skills off</dt>', '<dt><span class="ab ab-b">B</span>Skills on</dt>',
                     '<th><span class="ab">A</span>Off</th><th><span class="ab ab-b">B</span>On</th>'],
    "change.html": ['<span class="ab">A</span>Cut or reworded (v1)', '<span class="ab ab-b">B</span>New (v2,',
                    '<span class="ab">A</span>v1, the week', '<span class="ab ab-b">B</span>v2</div>'],
    "beyond.html": ['<h4><span class="ab">A</span>${esc(bot)}, no framework', '<h4><span class="ab ab-b">B</span>OpenAI Agents SDK'],
    "vectors.html": ['<h4><span class="ab">A</span>Keywords (${esc(bot)})</h4>', '<h4><span class="ab ab-b">B</span>Vector search</h4>'],
}


def test_two_versions_side_by_side_are_headed_a_and_b():
    for name, heads in HEADS.items():
        html = read(name)
        for h in heads:
            assert h in html, (name, h)


def test_two_rubrics_are_a_and_b_not_the_same_chip_twice():
    # Unit 11 headed both rubrics "The model": true of both, so it told them apart from nothing (UAT row 330).
    html = read("judge.html")
    assert '<h4><span class="${ab === "B" ? "ab ab-b" : "ab"}">${ab}</span>${title}</h4>' in html
    assert '${againSide("A", "The shipped rubric", r.runs[0])}${againSide("B", ' in html
    assert "<b>A</b>, the shipped rubric, said ${v(a)} every time; <b>B</b>, the vague one, said ${said(b)}." in html
    assert 'ring("model")} ${title}' not in html


def test_no_side_is_on_the_left_or_right():
    # On a phone the two sides stack, so "on the left" points nowhere.
    assert "On the left we send" not in read("prompt.html") and "In <b>A</b> we send" in read("prompt.html")
    assert "watch what the model does on the left" not in read("prompt.html")
    assert "<b>B</b>, on the right" not in read("knowledge.html")


# A side named in what the page shows is its chip, never a bare letter: "B still said “30 days”, like A" read as plain
# text next to a summary that had chips (UAT row 311). Comments, code and a task's goal, hint and checks (never shown) don't count.
BARE_B = re.compile(r"(?<![\w$.<>{(\[='\"/-])(?<!Plan )(?<!Reply )B(?=['’]s\b| [a-z])")
BARE_A = re.compile(r"(?<![\w$.<>{(\[='\"/-])A(?=['’]s\b| in \$\{| in none| didn't| \$\{)|\b(?:like|as|still|from) A\b(?![\w/])")


def shown(html: str) -> str:
    keep = [ln for ln in html.splitlines() if not re.match(r"\s*(//|/\*|\*|goal:|hint:)", ln) and "ok: (e)" not in ln]
    return re.sub(r"<b>[AB]</b>|A/B", "", "\n".join(keep))


def test_no_bare_side_letter_in_any_lesson():
    for page in sorted(LEARN.glob("*.html")):
        text = shown(page.read_text(encoding="utf-8"))
        for rx in (BARE_B, BARE_A):
            for m in rx.finditer(text):
                line = text[:m.start()].count("\n")
                raise AssertionError(f"{page.name}: bare side letter in {text.splitlines()[line].strip()[:120]!r}")


def test_compare_prompts_names_both_sides_with_chips():
    html = read("prompt.html")
    for line in ("What's different from <b>A</b>", "Same as <b>A</b>.", "none yet: <b>B</b> is still <b>A</b>.",
                 '", like <b>A</b>"', "<b>B</b>'s dots bunch together", "The labels in <b>B</b>'s examples"):
        assert line in html, line


def test_one_steps_two_ends_are_numbered_not_a_and_b():
    # Unit 19, lesson 3 headed what the order system sends and what the model gets A and B, so they read as two
    # versions, and the check between them was never on screen (2026-12-13). They're 1 and 2 now, with the check.
    html = read("connect.html")
    whose = html[html.index("function whose(el)"):html.index("// ---- 4. when the system is down")]
    assert 'class="ab' not in whose and "<b>A</b>" not in whose
    assert "<h4>1. The order system sends your code</h4>" in whose and "<h4>2. Your code checks it, then tells the model</h4>" in whose
    assert 'class="rs-check"' in whose and "customerId</mark> is <code>cust_maya</code>" in whose
