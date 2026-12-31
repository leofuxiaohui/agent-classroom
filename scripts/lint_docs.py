"""Doc lint: everything the docs point at is real. No model calls.

    uv run python scripts/lint_docs.py

It checks the learner-facing docs (README, WORKSHOP, UAT, MAKE_IT_YOURS, GO_LIVE, CLAUDE, COURSE_SOP, docs/HOSTED, VOICE) and the
maintainer's benchmark notes (benchmarks/README, benchmarks/LOG):
- links: every [text](file) exists, and every #anchor matches a heading
- paths: every `agent/loop.py`-style path in backticks exists
- commands: every `uv run python scripts/x.py --flag` names a real script, and the script knows the flag;
  every `git apply ...patch` and `uv run pytest path` names a real file
- counts: the numbers the docs quote (19 help articles, 24 scenarios, ...) match the repo

docs/GOAL.md is a progress log, so its old numbers are history: only its links and paths are checked.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402

DOCS = ["README.md", "AGENTS.md", "workshop/agent_skills/coach/SKILL.md", "WORKSHOP.md", "UAT.md", "MAKE_IT_YOURS.md", "GO_LIVE.md", "GLOSSARY.md", "CLAUDE.md", "COURSE_SOP.md", "COURSE_SOP_LOG.md", "COURSE_REVIEW.md", "COURSE_SCORECARD.md", "BLOG_SOP.md", "BLOG_SOP_LOG.md", "BLOG_REVIEW.md", "BLOG_SCORECARD.md", "HOME_SOP.md", "USAGE_SOP.md", "VIDEO_SOP.md", "PICTURE_POST_SOP.md", "blog/README.md", "docs/HOSTED.md", "VOICE.md", "ROADMAP.md",
        "benchmarks/README.md", "benchmarks/LOG.md"]
HISTORY = ["docs/GOAL.md"]  # links and paths only
# The maintainer's docs stay out of the public copy (scripts/publish.py): checked where they are, skipped where not.
MAINTAINER = {"CLAUDE.md", "COURSE_SOP.md", "COURSE_SOP_LOG.md", "COURSE_REVIEW.md", "COURSE_SCORECARD.md", "BLOG_SOP.md", "BLOG_SOP_LOG.md", "BLOG_REVIEW.md", "BLOG_SCORECARD.md", "HOME_SOP.md", "USAGE_SOP.md", "VIDEO_SOP.md", "PICTURE_POST_SOP.md", "blog/README.md", "ROADMAP.md", "docs/GOAL.md"}
TOP = ("agent/", "evals/", "scripts/", "data/", "web/", "tests/", "challenges/", "solutions/", "workshop/",
       "docs/", ".github/", "stores/_starter", "benchmarks/")
# The Art pieces have their own public repos, so the course's public copy leaves their files out (scripts/publish.py):
# a doc may name one, checked where it is, skipped where not.
ART = ("workshop/starlight.py", "workshop/holiday_card.py", "workshop/paper_wonderland.py", "workshop/jingle_bell_jazz.py",
       "web/tools/starlight", "web/tools/card", "web/tools/popup", "web/tools/tree", "web/tools/wonderland", "web/tools/jazz", "web/tools/vendor", "web/tools/fonts",
       "web/tools/great-vibes", "web/tools/art-track.js", "web/art/starlight-", "docs/GESTURE_TREE.md")
PIECES_HERE = (ROOT / "workshop" / "starlight.py").exists()
PLACEHOLDER = re.compile(r"[<>*{}]|\.\.\.|my-store|my-bakery|my_|stores/<")
SKIP_DIRS = {".venv", ".git", "__pycache__", "node_modules", ".pytest_cache"}
# Made while you work (and gitignored), so a fresh clone doesn't have them yet.
RUNTIME = {"data/labels.json", "data/conversations.json", "data/progress.json", "data/returns.jsonl", "data/tickets.jsonl", "data/helpdesk.json", "data/credits.json", "data/feedback.json",
           "evals/my_cases.yaml", "evals/results", "traces", ".env", "data/mine", "data/mine/articles", "data/usage.json", "data/visitors", "data/usage-reports", "data/indexnow.json"}


def files_named(name: str) -> list[Path]:
    return [p for p in ROOT.rglob(name) if not SKIP_DIRS & set(p.relative_to(ROOT).parts)]


def slug(heading: str) -> str:
    """GitHub's anchor for a heading: lowercase, punctuation dropped, spaces to dashes."""
    text = re.sub(r"[`*_]", "", heading.strip().lower())
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
    return {slug(m) for m in re.findall(r"^#{1,6} (.+)$", text, re.M)}


# ---------- the checks ----------

def check_links(doc: Path, text: str) -> list[str]:
    out = []
    for target in re.findall(r"\]\(([^)\s]+)\)", text):
        if re.match(r"[a-z]+://|mailto:", target):
            continue
        file, _, anchor = target.partition("#")
        dest = (doc.parent / file).resolve() if file else doc
        if not dest.exists():
            out.append(f"link to {target}: no such file")
        elif anchor and dest.suffix == ".md" and anchor not in anchors(dest):
            out.append(f"link to {target}: no heading with that anchor")
    return out


def check_paths(text: str) -> list[str]:
    out = []
    for token in set(re.findall(r"`([^`\n]+)`", text)):
        for word in token.split():
            word = word.strip("'\",:;()")
            if PLACEHOLDER.search(word) or "://" in word or "=" in word:
                continue
            if word.startswith(TOP):
                if word.rstrip("/") not in RUNTIME and not (ROOT / word.rstrip("/")).exists() and not (word.startswith(ART) and not PIECES_HERE):
                    out.append(f"`{word}`: no such file or folder")
            elif re.fullmatch(r"[\w-]+\.(py|md|yaml|json|jsonl|csv|patch|html|js|css)", word):
                if word not in {Path(r).name for r in RUNTIME} and not files_named(word):
                    out.append(f"`{word}`: no file with that name in the repo")
    return out


def _script_flags(script: Path) -> set[str]:
    return set(re.findall(r"""["'](--[a-z][a-z-]*)["']""", script.read_text(encoding="utf-8")))


def check_commands(text: str) -> list[str]:
    out = []
    code = re.findall(r"```[a-z]*\n(.*?)```", text, re.S) + re.findall(r"`([^`\n]+)`", text)
    for block in code:
        for line in block.splitlines():
            line = line.split("  #")[0].strip()
            if m := re.search(r"uv run python ([\w/.-]+\.py)(.*)", line):
                script, rest = ROOT / m.group(1), m.group(2)
                if not script.exists():
                    out.append(f"`{line}`: no script {m.group(1)}")
                    continue
                known = _script_flags(script)
                for flag in re.findall(r"(?<![\w-])(--[a-z][a-z-]*)", rest):
                    if flag not in known:
                        out.append(f"`{line}`: {m.group(1)} has no {flag} option")
            for patch in re.findall(r"git apply ([\w/.-]+\.patch)", line):
                if not (ROOT / patch).exists():
                    out.append(f"`{line}`: no patch {patch}")
            if m := re.search(r"uv run pytest ([\w/.-]+\.py|[\w/-]+/)", line):
                if not (ROOT / m.group(1)).exists():
                    out.append(f"`{line}`: no test file {m.group(1)}")
    return out


def counts() -> dict[str, int]:
    """The numbers the docs are allowed to quote, counted from the repo."""
    from workshop import story
    uat = (ROOT / "UAT.md").read_text(encoding="utf-8")
    return {
        "help articles": len(list((ROOT / "data" / "articles").glob("*.md"))),
        "scenarios": len(re.findall(r"^\| \d+ \|", uat, re.M)),
        "recorded conversations": sum(len(p.read_text(encoding="utf-8").splitlines())
                                      for p in (ROOT / "evals" / "day_one" / "traces.jsonl", ROOT / "evals" / "judges" / "hazard_traces.jsonl")),
        "hand labels": len(yaml.safe_load((ROOT / "evals" / "judges" / "hazard_reply.labels.yaml").read_text(encoding="utf-8"))),
        "badges": len(story.badges()),
        "SVGs": len(list((ROOT / "web" / "art").glob("*.svg"))),
        "challenges": len(list((ROOT / "challenges").glob("test_day*.py"))),
    }


def check_counts(text: str, actual: dict[str, int]) -> list[str]:
    """A count a doc quotes must be the real one. "over N" is for a count that grows every day (UAT rows): it holds
    while the real count is above N and under N + 100, so a new row doesn't need a README commit of its own."""
    out = []
    nouns = "help articles|scenarios|recorded conversations|hand labels|badges|SVGs|challenges"
    for over, n, noun in re.findall(rf"\b(over )?(\d+) ({nouns})\b", text):
        real, n = actual[noun], int(n)
        if over and not n < real < n + 100:
            out.append(f"says over {n} {noun}, but there are {real}: say over {(real - 1) // 100 * 100}")
        elif not over and n != real:
            out.append(f"says {n} {noun}, but there are {real}")
    return out


def lint() -> dict[str, list[str]]:
    actual = counts()
    problems = {}
    for name in DOCS + HISTORY:
        doc = ROOT / name
        if not doc.exists():
            if name not in MAINTAINER:
                problems[name] = ["missing"]
            continue
        text = doc.read_text(encoding="utf-8")
        found = check_links(doc, text) + check_paths(text)
        if name not in HISTORY:
            found += check_commands(text) + check_counts(text, actual)
        if found:
            problems[name] = sorted(set(found))
    return problems


def main() -> int:
    problems = lint()
    for name, found in problems.items():
        print(f"{name}:")
        for p in found:
            print(f"  {p}")
    if problems:
        print(f"\n{sum(map(len, problems.values()))} problem(s). Fix the doc, or the repo, so they agree.")
        return 1
    print(f"Docs OK: {sum((ROOT / d).exists() for d in DOCS + HISTORY)} files, every link, path, command and count checks out.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
