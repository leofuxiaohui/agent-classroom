"""The 2026-12-08 review of Units 16 to 23 (COURSE_SOP Review log), as machine checks: one lead press per Try it,
short Try-its on a phone, sorts that keep to the cards that teach, and no off-scale text.
Run: uv run pytest -q tests/test_advanced_review.py
"""
import re
from pathlib import Path

LEARN = Path(__file__).resolve().parents[1] / "web" / "learn"
ADVANCED = ["fix", "prove", "host", "connect", "voice", "vectors", "skills", "observe", "beyond"]  # Units 16 to 24


def page(name):
    return (LEARN / f"{name}.html").read_text(encoding="utf-8")


def lesson(src, lid, nxt=None):
    part = src.split(f'{{ id: "{lid}", short:', 1)[1]
    return part.split(f'{{ id: "{nxt}", short:', 1)[0] if nxt else part


def cards(src, name):
    """How many entries a `const NAME = [ ... ];` list has, counted by its { text: or [ openers."""
    body = re.search(rf"const {name} = \[(.*?)\n  \];", src, re.S).group(1)
    return len(re.findall(r"^\s{4}[\[{]", body, re.M))


def test_no_off_scale_text_in_advanced():  # I9: the review found 14.4, 14.72 and 13.5px in Units 19, 20, 21 and 23
    on_scale = {"12.5px", "14.5px"}  # F14's half sizes; anything else with a decimal is between two sizes
    hits = [(n, m) for n in ADVANCED for m in re.findall(r"font-size:\s*(\d+\.\d+px)", page(n)) if m not in on_scale
            and float(m[:-2]) >= 5]  # a drawing's own units (vectors' map labels at 3.6) scale with the SVG
    assert not hits, f"COURSE_SOP F14: off-scale font sizes: {hits}"


def test_what_you_built_links_every_unit():  # the course's last end screen
    src = page("beyond")
    built = re.search(r"const BUILT = \[(.*?)\n  \];", src, re.S).group(1)
    keys = re.findall(r'\["([a-z]+)", "[^"]+"\]', built)
    assert len(keys) == 25 and len(set(keys)) == 25, keys
    assert 'output: {\n      id: "built"' in src


def test_skills_meter_opens_on_the_finding():  # G29, the owner's go (2026-12-15): returns loaded at 4 skills
    src = page("skills")
    assert 'let at = 0, loaded = new Set(["returns"])' in src  # the student's first press is 40 or 400


def test_voice_has_one_lead_press():  # I2
    v = page("voice")
    assert '<button type="submit" data-as="typed">Ask as typed</button><button type="submit" class="ls-sec" data-as="voice">' in v
    pauses = lesson(v, "pauses", "test")
    assert "data-q" not in pauses, "Pauses has one job: the kettle turn"
    assert cards(v, "HEARD") == 4, "Misheard keeps 4 cards"
    misheard = lesson(v, "misheard", "pauses")
    assert "<table" not in misheard.split("lab:", 1)[0], "Misheard's Read asks; it doesn't hand over the table"



def test_voice_unit_asks_you_to_try_the_mic():  # row 635: say it to Penny in lesson 1, find it on Traces in lesson 6
    src = page("voice")
    same = src[src.index('id: "same"'):src.index("mount:", src.index('id: "same"'))]
    first, second = same.split("\n          { kind:", 1)
    assert "taskHere: true" in first, "the task checks the step-through, so it stays under it"
    assert "waits: true" in second and 'href="/shop"' in second and "press the mic" in second, "a second Try it in the store, after the step-through"
    assert "Chrome, Edge or Safari" in second, "say which browsers have the mic (Firefox has none)"
    assert "C P one oh oh seven" in second and "return" not in second, "a lookup with a number, nothing that changes Riley's orders"
    test = src[src.index('id: "test"'):src.index("lab:", src.index('id: "test"'))]
    assert "marks every voice turn with a mic" in test and "yours from the store" in test, "lesson 6 says your own voice turns are on Traces"


def test_misheard_sort_has_one_card_per_pair():  # I11: two questions, a card for each pair of answers (2026-12-14)
    body = re.search(r"const HEARD = \[(.*?)\n  \];", page("voice"), re.S).group(1)
    heard = re.findall(r'text: "([^"]+)", answer: (\d)', body)
    assert sorted(a for _, a in heard) == ["0", "0", "1", "1"], "two to act on, two to read back"
    numbered = [(a, t) for t, a in heard if "C P" in t]
    assert len(numbered) == 3, "a lesson on misheard numbers: three of four cards say one"
    assert {a for a, _ in numbered} == {"0", "1"}, "a number that matches and changes nothing is acted on; one that would change something is read back"
    assert not any("zero six zero" in t for _, t in numbered), "recognition drops or merges digits; it rarely swaps them"

def test_host_sorts_keep_the_cards_that_teach():  # D7, I8
    h = page("host")
    assert cards(h, "KEYS") == 4 and cards(h, "PAGES") == 5
    keys = lesson(h, "keys", "host")
    assert 'link(19' not in keys, "the keys Note doesn't point ahead to Unit 19"


def test_orders_only_keeps_five():  # Unit 16, I8
    assert cards(page("fix"), "ORDERS") == 5


def test_connect_one_lead_press_each():  # Unit 19, I1 and I2
    c = page("connect")
    seam = c.split("function seam(el)", 1)[1].split("\n  }\n", 1)[0]
    assert "data-order" not in seam and "data-b" in seam, "The tool is a seam has one thing to press: the backends (2026-12-11)"
    whose = c.split("function whose(el)", 1)[1].split("\n  }\n", 1)[0]
    assert whose.count("<button") == 1 and 'class="ls-btn${ran ? "" : " main"}" data-maya' in whose, "A real order API has one filled button"


def test_beyond_one_lead_press_each():  # Unit 24 (Unit 19's last four lessons until 2026-12-08), I1 and I2
    c = page("beyond")
    names = lesson(c, "names", "framework")
    assert "PARTS.length" not in names.split("task:", 1)[1].split("note:", 1)[0], "Framework names asks for one pick"
    assert 'const FW_FIRST = ["loop", "guard"]' in c and "data-fcmore" in c, "Penny in a framework shows 2 parts, the rest folded"
    fw = lesson(c, "framework", "foryou")
    assert "e.first" in fw and "four" not in fw.split("task:", 1)[1].split("note:", 1)[0]


def test_connect_final_check_has_no_repeat_of_a_lesson_check():  # D7
    c = page("connect")
    quiz = c.split("quiz:", 1)[1]
    assert "Who should pick whose orders lookup_order searches?" not in quiz
    assert "sells only one key" in quiz, "Q4: with no narrower key, the code is the lock (Unit 19 review, 2026-12-16)"
