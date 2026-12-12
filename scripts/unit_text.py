"""A unit's prose as plain text, for copy-lint (COURSE_SOP.md rule C5). No server, no model.

A unit's lessons are JS strings that lesson.js renders, so copy-lint run on web/learn/<unit>.html sees one word.
This pulls the page text and every string that reads as prose (four words or more) out of the file, strips tags,
and writes one line each:

    uv run python scripts/unit_text.py memory > /tmp/memory.txt
    node ~/.claude/skills/design-taste-frontend/scripts/copy-lint.mjs /tmp/memory.txt --kind software
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODE = re.compile(r"\$\{[^}]*[?&|(]|[?:]\s*[\"'`]")  # a slot with logic in it, or a ternary
STRING = re.compile(r'"((?:[^"\\\n]|\\.)*)"|`((?:[^`\\]|\\.)*)`|\'((?:[^\'\\\n]|\\.)*)\'')


def plain(s: str) -> str:
    s = re.sub(r"\$\{[^}]*\}", " ", s)  # template slots
    s = re.sub(r"<li>", "\n", s)  # a note's bullets are separate sentences
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s.replace("\\n", " ").replace('\\"', '"').replace("\\'", "'"))
    return re.sub(r"[ \t]+", " ", s).strip()


def prose(s: str) -> bool:
    words = re.findall(r"[A-Za-z][A-Za-z'’]+", s)
    return len(words) >= 4 and not CODE.search(s) and not re.search(r"\s[?:]\s*$|^\s*[?:!]", s) and not re.search(r"[{};=]|=>|\bfunction\b|\bconst\b|^[\w.#\-\[\]= >:]+$", s)


def unit_text(name: str) -> str:
    src = (ROOT / "web" / "learn" / f"{name}.html").read_text(encoding="utf-8")
    src = re.sub(r"<style\b.*?</style>", " ", src, flags=re.S)
    scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", src, flags=re.S)
    page = re.sub(r"<script\b.*?</script>", " ", src, flags=re.S)
    out = [line for line in (plain(x) for x in page.splitlines()) if prose(line)]
    for js in scripts:
        out += strings(js)
    return "\n".join(dict.fromkeys(out)) + "\n"


def strings(js: str, depth: int = 0) -> list[str]:
    """Prose strings in JS. A template literal with code in its slots (a ternary picking one of two lines) is
    split at the slots' own strings, so the code between them stays out."""
    found = []
    for m in STRING.finditer(js):
        raw = next(g for g in m.groups() if g is not None)
        if depth < 4 and CODE.search(raw):
            found += strings(raw, depth + 1)
            raw = STRING.sub(" ", raw)
        for part in plain(raw).splitlines():
            if prose(part.strip()):
                found.append(part.strip())
    return found


if __name__ == "__main__":
    sys.stdout.write(unit_text(sys.argv[1]))
