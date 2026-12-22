"""Print a unit as one story: its POV, then each lesson's Read, in order, and nothing else (COURSE_SOP G12).

A review walks a unit lesson by lesson, and each Read can pass every rule on its own while the thread between them
breaks: a name that stands for two things, or a change the page never mentions. Found 2026-12-03 in Unit 10: the POV
showed Tuesday's recorded chat failing on v1, then Flaky evals ran today's v1, fixed since, and passed, with no word
on the page that v1 had changed. Read this printout top to bottom as a student would, and ask of each Read: does it
follow from the one before, and is every version, customer and day it names the same one as before?

    uv run python scripts/course_story.py tests        # one unit, by its file name in web/learn/
"""
import re
import sys
from pathlib import Path

LEARN = Path(__file__).resolve().parent.parent / "web" / "learn"
NEXT_KEY = r"(?=\n {8}(?:(?:body|lab|note|mount|idea|play|check|task|mins|builders):|//)|\Z)"  # a key, or a comment before one


def plain(html: str) -> str:
    """The words a student reads: tags gone, ${chatLink("w034")} and ${link(...)} shown as their id or label."""
    html = re.sub(r'\$\{chatLink\("(\w+)"\)\}', r"\1", html)
    html = re.sub(r'\$\{link\((\d+)(?:, "([^"]*)")?[^}]*\)\}', lambda m: m.group(2) or f"Unit {m.group(1)}", html)
    html = re.sub(r"\$\{[^}]*\}", "…", html)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html)).strip()


def story(name: str) -> list[tuple[str, str]]:
    text = (LEARN / f"{name}.html").read_text(encoding="utf-8")
    start = text[text.index("Lesson.start({"):]
    out = []
    for key in ("lead", "pov"):
        m = re.search(rf"\n    {key}: `(.*?)`,\n", start, re.S)
        if m:
            out.append((key.upper(), plain(m.group(1))))
    block = start[start.index("\n    steps: ["):start.index("\n    quiz: [")]
    for s in re.split(r'\n {6}\{ id: "', block)[1:]:
        title = re.search(r'title: "([^"]*)"', s)
        body = re.search(rf"\n {{8}}body:\s*\(\)\s*=>\s*`(.*?)`,?{NEXT_KEY}", s, re.S)
        out.append((title.group(1) if title else s.split('"')[0], plain(body.group(1)) if body else ""))
    return out


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    for head, words in story(sys.argv[1]):
        print(f"## {head}\n{words}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
