"""Unit 1's sorting Try it (Prompt & examples) shows what examples do: the model copies their labels and length (UAT row 221).

It used to open on a message that fits two labels (a dent and a refund), so the examples side could split, and its
summary counted how often the answers matched, which made the rule-only side look better. Now the default fits one
label, the summary is one paragraph that counts answers that use one of the labels, the mixer message is the next try
(and on it the paragraph names the label picked and says a rule settles it), and the two sides are named zero-shot and
few-shot.
"""
import re
from pathlib import Path

HTML = (Path(__file__).resolve().parent.parent / "web" / "learn" / "prompt.html").read_text(encoding="utf-8")
LAB = HTML[HTML.index("// ---- 2. and examples (few-shot)"):HTML.index("// ---- 3. facts:")]


def js_regex(name):
    src = re.search(rf"const {name} = .*?/(.+?)/(\w*)", LAB).group(1)
    return src


def label_of(x):  # the page's asLabel(), in Python
    x = re.sub(r"^\s*(category|label)\s*:\s*", "", x, flags=re.I).lower()
    return re.sub(r"[^\w ]", "", x).strip()


def test_the_first_message_fits_one_label_and_the_two_label_one_comes_next():
    first = re.search(r'const FS_FIRST = "(.+?)";', LAB).group(1)
    two = re.search(r'const FS_TWO = "(.+?)";', LAB).group(1)
    assert "kettle" in first and "money back" not in first and "refund" not in first
    assert "dent" in two and "money back" in two
    assert '<textarea id="fs-q" class="ls-line" rows="1" aria-label="A customer message">${esc(FS_FIRST)}</textarea>' in LAB and "data-two>${esc(FS_TWO)}</button>" in LAB


def test_the_summary_counts_labels_and_length_not_sameness():
    assert "different answers" not in LAB and "the same answer" not in LAB
    # the counts are in the difference line only; the paragraph under it names the labels and the lengths
    assert "The labels in <b>B</b>'s examples: ${labels.map(esc).join(\", \")}. <b>A</b>, the rule only, wrote ${span(a)}; <b>B</b>, with" in LAB
    assert "${uses(" not in LAB and "Uses one of the ${labels.length} labels" not in LAB


def test_the_summary_is_one_paragraph_that_answers_its_own_question():
    # one line on what differed (worked out from the run), then one <p>, never a list of stat lines; the old
    # "Do the examples settle it?" is answered, not asked
    assert 'sum.innerHTML = `<div class="fs-sum"><p class="fs-diff"><b>The difference:</b> ${diff}</p><p>${p}</p></div>`;' in LAB
    assert "picked(b).length === picked(a).length ? `both sides used a label" in LAB  # it says so when nothing differed
    assert "Do the examples settle it?" not in LAB and "<p>Length:" not in LAB
    # the mixer is offered only before it has run; on the mixer the paragraph says what the model picked and why
    assert "else if (q !== FS_TWO || fits.length < 2)" in LAB and LAB.count("data-two>${esc(FS_TWO)}</button>") == 1
    # it says what happened, with no rule line: the Takeaway says why (overlap fix, Units 0-4)
    assert "no example says which wins" in LAB and "The examples fix the format, not the choice" not in LAB
    assert "The examples set the format" not in LAB and "the model copied them" not in LAB
    assert "“If a message fits two labels, pick ${other || \"returns\"}”, and ask again." in LAB
    # after the student adds a rule and every answer agrees, the paragraph says the change settled it
    assert "systems[1].trim() !== SHOTS" in LAB and "With your change to the examples box, all ${b.length} of <b>B</b>'s answers picked the same label" in LAB


def test_an_echoed_category_prefix_still_counts_as_the_label():
    assert js_regex("asLabel").startswith(r"^\s*(category|label)\s*:\s*")
    for raw in ["damaged", "Damaged.", "Category: damaged", "category:Damaged", "  DAMAGED  "]:
        assert label_of(raw) == "damaged", raw
    assert label_of("Product defect: handle broke") != "damaged"


def test_the_labels_come_from_the_examples():
    shots = re.search(r"const SHOTS = `\$\{RULES\}(.+?)`;", LAB).group(1).replace("\\n", "\n")
    labels = re.findall(r"^\s*Category:\s*(.+?)\s*$", shots, flags=re.M | re.I)
    assert labels == ["shipping", "damaged", "returns"]
    assert "Labels it has seen:" in LAB


def test_every_example_shows_without_scrolling():
    assert 'rows="${rows}"' in LAB and "const rows = SHOTS.split(\"\\n\").length;" in LAB
    # long lines wrap in a narrow column, so the box grows to its text, not to a line count
    css = (Path(__file__).resolve().parent.parent / "web" / "style.css").read_text(encoding="utf-8")
    assert ".fs-sys { field-sizing: content;" in css and 'CSS.supports("field-sizing", "content")' in LAB


def test_one_word_is_singular():
    assert "const wd = (k) => `${k} word${k === 1 ? \"\" : \"s\"}`;" in HTML
    assert "`${lo} words each`" not in HTML and "${wd(lo)} each" in HTML


def test_it_is_called_few_shot_on_the_page():
    assert '<h4><span class="ab">A</span>Rule only <span class="fs-term">zero-shot</span></h4>' in LAB
    assert '<h4><span class="ab ab-b">B</span>Rule + 3 examples <span class="fs-term">few-shot</span></h4>' in LAB
    note = HTML[HTML.index('{ id: "narrow"'):HTML.index('{ id: "facts"')]
    assert "<b>few-shot</b> prompting, the rule alone <b>zero-shot</b>" in note
    assert "When a message fits two labels, the model picks" in note
    # the Read names neither term, so it gives nothing away before the Try it
    body = re.search(r"body: \(\) => `(.+?)`,", note).group(1)
    assert "shot" not in body


def test_the_task_line_is_plain():
    # The sides are A and B, as their headings are: "on the left" is wrong on a phone, where they stack (UAT row 291).
    assert "Now a sorting job. <b>A</b> has just the rule, and <b>B</b> has the same rule and 3 examples." in HTML
    assert "On the left" not in HTML
    assert "one rule, against the same rule" not in HTML
