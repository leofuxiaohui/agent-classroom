"""A chat id like w034 means nothing to a student who skipped the unit that showed it (COURSE_SOP H5). Lesson words name
the chat first ("Maya's kettle chat"); an id they keep is a link that opens the whole chat in Review, in a new tab.
Error analysis is the exception: its ids label the chats listed on that same screen, where a press opens each one.
Run: uv run pytest -q tests/test_chat_ids.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEARN = ROOT / "web" / "learn"
# An id in words: not part of a name (my-w034), a URL (id=w034), a JS key or string ("w034", w034:, C.w034).
BARE = re.compile(r"(?<![\w\"'/=#.-])w\d{3}(?![\w\"':])")


def bare(path):
    out = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("//"):
            continue
        line = re.sub(r'chatLink\("w\d{3}"\)', "", line)
        out += [(i, m.group()) for m in BARE.finditer(line)]
    return out


def test_lesson_words_link_or_drop_a_chat_id():
    found = {f.name: bare(f) for f in sorted(LEARN.glob("*.html")) if f.name != "errors.html"}
    assert not any(found.values()), f"say who and what, or use chatLink(id): {found}"


def test_error_analysis_names_only_the_chats_on_its_screen():
    t = (LEARN / "errors.html").read_text(encoding="utf-8")
    shown = set()
    for name in ("REVIEW", "WRONG"):
        shown |= set(re.findall(r'"(w\d{3})"', re.search(rf"const {name} = \[(.*?)\];", t).group(1)))
    assert {w for _, w in bare(LEARN / "errors.html")} <= shown


def test_the_link_opens_the_whole_chat_in_review_in_a_new_tab():
    js = (LEARN / "lesson.js").read_text(encoding="utf-8")
    m = re.search(r"const chatLink = .*", js).group()
    assert 'href="/review?set=first_week&id=${encodeURIComponent(id)}"' in m and 'target="_blank"' in m and 'rel="noopener"' in m
    assert "chatLink," in js.split("window.Lesson = {")[1], "units get it from Lesson"


def test_unit_10_names_maya_s_chat_in_words():
    t = (LEARN / "tests.html").read_text(encoding="utf-8")
    assert "Maya's Tuesday kettle chat ran on v1 of Penny's prompt" in t
    assert '<p class="gd-who"><b>${c.who} · ${c.day}</b> · ${chatLink(c.id)}</p>' in t, "each golden chat names who and the day, then links its chat"
