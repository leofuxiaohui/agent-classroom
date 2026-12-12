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
