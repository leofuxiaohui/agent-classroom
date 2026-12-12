"""Every chat between a customer and Penny in the course is drawn with one shared bubble (COURSE_SOP.md G10).

Units 9 and 11 drew a chat as full-width boxes stacked on the left, labeled CUSTOMER and PENNY'S REPLY in capitals,
with the colors the other way round from Unit 10's bubbles; the trace had a third look. Now `Lesson.say()` and
`Lesson.talk()` (`.ls-bub` in web/style.css) draw them all: the customer on the right in violet, Penny on the left in
gray, each name in normal case in the bubble's label, and the tool she used in hers. `.ls-msg`, labeled by role (user,
assistant, tool), stays for the messages the model gets: Memory's history and the API views in lesson.js.
Run: uv run pytest -q tests/test_chat_bubbles.py
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
LESSON = (LEARN / "lesson.js").read_text(encoding="utf-8")
UNITS = sorted(LEARN.glob("*.html"))

# The units that show a customer and Penny talking, and so must draw the shared bubble.
CHATS = ["errors", "tests", "judge", "watch", "trace", "change", "beyond", "guardrails", "voice"]

# A message box labeled with a person ("Customer", "Penny", "Maya, message 1") rather than by role from the data.
PERSON_LABEL = re.compile(r'class="ls-msg (?:user|assistant)"[^>]*><span>(?!\$\{esc\(m\.role\))')


def rule(sel):
    m = re.search(re.escape(sel) + r" \{([^}]*)\}", CSS)
    assert m, f"no rule for {sel} in web/style.css"
    return m.group(1)


def test_one_shared_bubble_the_customer_right_in_violet_penny_left_in_gray():
    c, p = rule(".ls-bub.c"), rule(".ls-bub.p")
    assert "justify-self: end" in c and "#f3e8ff" in c and "#3b0764" in c
    assert "justify-self: start" in p and "#f1f4f7" in p
    small = rule(".ls-bub > small")
    assert "display: block" in small and "text-transform" not in small, "the name is in normal case, in the label"
    assert "max-width: 30em" in rule(".ls-bub") and "display: grid" in rule("div.ls-chat")


def test_the_chat_links_stay_in_the_line():
    # chatLink() is an <a class="ls-chat"> inside a sentence. A bare .ls-chat rule (599a459) made it a grid, so "(", the id,
    # the arrow and ") into" each took a line and Unit 10's Trace to eval case Read ran to 5 lines (COURSE_SOP F16).
    assert 'class="ls-link ls-chat"' in LESSON, "chatLink still marks its links ls-chat"
    bare = [m.group(0) for m in re.finditer(r"(?m)^[^{}]*(?<![\w-])\.ls-chat\b[^{]*\{[^}]*\}", CSS) if not re.search(r"(?<![\w-])div\.ls-chat\b", m.group(0))]
    assert not bare, f"scope the chat box's rule to div.ls-chat, so the chat links stay inline: {bare}"


def test_say_and_talk_are_the_course_helpers():
    assert "const say = (side, who, html" in LESSON and "const talk = (...bubs)" in LESSON
    assert "⚙ " in LESSON[LESSON.index("const say = "):LESSON.index("const talk = ")], "the tool goes in Penny's label"
    exports = LESSON[LESSON.index("window.Lesson = {"):]
    assert " say," in exports and " talk," in exports
    # Units 9 and 12 pass a chat as turns, [[customer, Penny], ...]: one level of flat() left a comma between them
    assert "bubs.flat(Infinity).join(\"\")" in LESSON


@pytest.mark.parametrize("unit", CHATS)
def test_each_chat_unit_draws_the_shared_bubble(unit):
    page = (LEARN / f"{unit}.html").read_text(encoding="utf-8")
    assert re.search(r"\bsay\(\"[cp]\"|ls-bub [cp]\b|class=\"ls-bub \$\{", page), f"{unit}.html: draw its chat with Lesson.say()/talk()"


@pytest.mark.parametrize("page", UNITS, ids=lambda p: p.name)
def test_no_chat_is_drawn_as_labeled_role_boxes(page):
    text = page.read_text(encoding="utf-8")
    hits = [text[m.start():m.start() + 80] for m in PERSON_LABEL.finditer(text)]
    assert not hits, f"{page.name}: a customer or Penny in a role box; use Lesson.say()/talk() (G10): {hits}"


@pytest.mark.parametrize("page", UNITS, ids=lambda p: p.name)
def test_no_unit_paints_its_own_bubbles(page):
    """A unit keeps hook classes for its own layout (.ft-p, .gd-c, .rt-bub) but takes the look from .ls-bub."""
    style = "".join(re.findall(r"<style>(.*?)</style>", page.read_text(encoding="utf-8"), re.S))
    for m in re.finditer(r"([^{}]+)\{([^}]*)\}", style):
        sel, body = m.group(1), m.group(2)
        if re.search(r"\.(ft-[cp]|gd-[cp]|gt-chat|ea-turn|jj-case|sh-msg)\b", sel):
            assert not re.search(r"background:\s*#(f3e8ff|f1f4f7|e0f2fe)", body), f"{page.name}: {sel.strip()} paints a bubble"


@pytest.mark.parametrize("unit", ["trace", "errors"])  # Unit 9's sample peek draws a chat the way the trace does
def test_the_trace_has_no_column_of_names_or_reversed_colors(unit):
    page = (LEARN / f"{unit}.html").read_text(encoding="utf-8")
    assert '<div class="ls-bub ${side === "user" ? "c" : "p"}">' in page
    assert '<span class="rt-by">' not in page
    assert ".rt-by {" not in CSS
    bub = CSS[CSS.index(".rt-bub {"):CSS.index(".rt-bub {") + 400]
    assert "#e0f2fe" not in bub and "uppercase" not in bub


def test_the_shop_lab_is_the_store_chat_not_the_api_view():
    beyond = (LEARN / "beyond.html").read_text(encoding="utf-8")
    assert 'id="sh-msgs" class="ls-msgs"' not in beyond
    assert 'say("c", "You"' in beyond and "say(\"p\", bot" in beyond
