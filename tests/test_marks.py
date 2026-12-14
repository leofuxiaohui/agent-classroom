"""Marks on code: one name, one color, in every unit (COURSE_SOP F23).

A unit's code and its key pick a mark kind by name (data-k="rule"); the colors live in one list in web/style.css,
so `rule` can't be teal in one unit and red in another.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = re.sub(r"/\*.*?\*/", "", (ROOT / "web" / "style.css").read_text(encoding="utf-8"), flags=re.S)
UNITS = sorted((ROOT / "web" / "learn").glob("*.html"))
JS = sorted((ROOT / "web" / "learn").glob("*.js"))
RULE = re.compile(r'([^{}]*)\{([^}]*)\}')


def colors():
    """kind -> list of (background, color) the shared list gives it."""
    out = {}
    for sel, body in RULE.findall(CSS):
        if "hv-m" not in sel or "data-k" not in sel:
            continue
        bg = re.search(r'background:\s*([^;]+)', body)
        fg = re.search(r'(?<![-\w])color:\s*([^;]+)', body)
        if not (bg or fg):
            continue
        for k in re.findall(r'data-k="([a-z]+)"', sel):
            out.setdefault(k, []).append(((bg.group(1) if bg else "").strip(), (fg.group(1) if fg else "").strip()))
    return out


def test_each_kind_has_one_color():
    c = colors()
    assert c, "no mark colors found in web/style.css"
    two = {k: v for k, v in c.items() if len(v) > 1}
    assert not two, f"a mark kind is colored twice: {two}"


def test_rule_is_teal_and_must_is_amber():
    c = colors()
    assert c["rule"] == [("#ccfbf1", "#115e59")]
    assert c["must"] == [("#fef3c7", "#92400e")]


def test_no_unit_colors_a_mark_itself():
    for f in UNITS:
        t = f.read_text(encoding="utf-8")
        for style in re.findall(r"<style>(.*?)</style>", t, re.S):
            style = re.sub(r"/\*.*?\*/", "", style, flags=re.S)
            for sel, body in RULE.findall(style):
                if "data-k=" in sel and re.search(r'(?<![-\w])(background|color):', body):
                    raise AssertionError(f"{f.name} colors a mark kind itself: {sel.strip()} — add it to the list in web/style.css")


def test_every_kind_a_unit_uses_is_in_the_list():
    c = colors()
    marks = set()
    for f in UNITS + JS:
        t = f.read_text(encoding="utf-8")
        marks |= set(re.findall(r'<mark class="hv-m[^"]*" data-k="([a-z]+)"', t))
    marks |= set(re.findall(r'\bk: "([a-z]+)"', (ROOT / "web" / "learn" / "marks.js").read_text(encoding="utf-8")))
    missing = marks - set(c)
    assert not missing, f"a mark kind has no color in web/style.css: {missing}"



def test_code_read_line_by_line_wraps_under_its_indent():
    """Unit 19's seam swaps line 2 of five, and on a phone line 3's ctx.customer_id (the key's teal mark) sat past the
    edge (cold read, 2026-12-13). A spec with lines: true draws each line as a block that wraps two levels in
    (COURSE_SOP F10), so a wrapped line never sits where the body does."""
    marks = (ROOT / "web" / "learn" / "marks.js").read_text(encoding="utf-8")
    code = (ROOT / "web" / "learn" / "code.js").read_text(encoding="utf-8")
    assert '["connect", "seam", "Try it", { pre: "def lookup_order", lines: true,' in marks
    assert "s.lines" in code and 'class="cp-ln"' in code and "--in:" in code and 'classList.add("cp-lines")' in code
    line = re.search(r"\.cp-lines \.cp-ln \{([^}]*)\}", CSS).group(1)
    assert "display: block" in line and "calc(var(--in) + var(--hang, 8ch))" in line and "calc(-1 * (var(--in) + var(--hang, 8ch)))" in line
    # a line that opens a block hangs 8, any other 4: at 8, line 2's orders_api.get(order_id) broke mid-name on a phone
    assert ';--hang:4ch' in code and '/:\\s*$/.test(raw)' in code
    for sel in (r"\.cp-mk > pre\.cp-lines", r"#rs-seam \.ag-pre\.cp-lines"):  # the seam's own rule kept it from wrapping
        body = re.search(sel + r" \{([^}]*)\}", CSS).group(1)
        assert "white-space: pre-wrap" in body and "overflow-wrap: anywhere" in body, sel


def test_seam_shows_both_sides_and_swaps_one():
    """Unit 19, lesson 1 (2026-12-13): the owner asked why it shows three ways to look up an order. The Try it drew only
    code, so the model's side never showed. Now it is Unit 4's two cards: what the model sees, read from what Penny sends
    (never typed here), and what your code runs. Two backends, not three (a database taught what the API does); the
    answer waits for the press, and the code marks only the call that swaps."""
    c = (ROOT / "web" / "learn" / "connect.html").read_text(encoding="utf-8")
    seam = c.split("function seam(el)", 1)[1].split("\n  }\n", 1)[0]
    assert 'A.tools.find((t) => t.name === "lookup_order").schema.function' in seam, "the model's card comes from /api/agent"
    assert "What the model sees" in seam and "What your code runs" in seam
    assert "signed-in customer" not in c, "the tool's description is read live, not typed into the unit"
    assert "db.get_order" not in c and "A database" not in c
    assert "a press swaps line 2" not in c, "the line under the code gave the answer before any press"
    assert 'const after = seen.has("api")' in seam and "rs-same" in seam and "What it showed" in seam
    task = c.split('id: "seam"', 1)[1].split('id: "inputs"', 1)[0]
    assert 'e.seen.includes("api")' in task and "e.seen.length === 3" not in task
    marks = (ROOT / "web" / "learn" / "marks.js").read_text(encoding="utf-8")
    spec = marks.split('["connect", "seam", "Try it",', 1)[1].split("}] }],", 1)[0]
    assert "key:" not in spec and "ctx\\.customer_id" not in spec and 'k: "hit"' in spec
