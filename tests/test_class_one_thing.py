"""COURSE_SOP F16: one class name means one thing.

A class whose own rule gives it a fixed size in px is a small mark (a bar, a
dot, a chip). If the same class also names a box elsewhere in the unit, that
box takes the mark's size too: Unit 23's token-change bar (`span.ob-bar`,
72 by 10 px) once squeezed Send it live's wait sides (`div.ob-bar`) into a
pile of overlapping words (2026-12-16).
"""
import re
from pathlib import Path

import pytest

LEARN = Path(__file__).resolve().parent.parent / "web" / "learn"
SIZED = re.compile(r"(?<![-\w])(width|height)\s*:\s*\d+px")


def sized_classes_on_two_tags(page: str) -> dict:
    css = "".join(re.findall(r"<style>(.*?)</style>", page, re.S))
    sized = set()
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if SIZED.search(body):
            for one in sel.split(","):
                one = one.strip()
                if re.fullmatch(r"\.[\w-]+", one):
                    sized.add(one[1:])
    tags: dict = {}
    for tag, cls in re.findall(r'<(\w+)[^<>]*?\sclass="([^"$]*)"', page):
        for name in cls.split():
            tags.setdefault(name, set()).add(tag.lower())
    return {name: sorted(tags[name]) for name in sized if len(tags.get(name, ())) > 1}


@pytest.mark.parametrize("unit", sorted(p.name for p in LEARN.glob("*.html")))
def test_a_sized_class_names_one_kind_of_thing(unit):
    page = (LEARN / unit).read_text(encoding="utf-8")
    assert sized_classes_on_two_tags(page) == {}, "give the small mark its own class (F16)"


def test_the_check_catches_the_bar_that_squeezed_send_it_live():
    page = """<style>.ob-bar { position: relative; width: 72px; height: 10px; }</style>
    <div class="ob-bar" data-side="inline"><h4>Inline</h4></div>
    <span class="ob-bar"><i></i></span>"""
    assert sized_classes_on_two_tags(page) == {"ob-bar": ["div", "span"]}
