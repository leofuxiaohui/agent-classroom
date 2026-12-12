"""Skills: know-how Penny loads only when she needs it (Unit 22).

A tool is something your code does for her: it runs and returns facts. A skill is know-how: steps and rules
written for her to follow. Both are picked the same way, by a name and a description. Each skill is a Markdown
file here: a name and a description at the top, then its lines. from_prompt: says which lines of agent/prompt.md
it holds (how each one starts), so the prompt drops those lines even after you edit the skill's own.

With the Skills switch off (the default) every line is in agent/prompt.md, as always. With it on:
- the prompt keeps only each skill's name and description (the lines that are a skill's are taken out),
- she gets a use_skill(name) tool, and
- when she calls it, the loop adds the skill's lines to her instructions (the system prompt), not to the tool
  result: what a tool returns is information, not instructions.

A skill only asks. The rules that protect money stay in agent/guardrails.py, so deleting a line here changes
what she says, never what the code allows.
"""
import re
from dataclasses import dataclass
from pathlib import Path

DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    body: str  # its lines, with {blanks} like {return_window} still to fill
    from_prompt: tuple[str, ...] = ()  # how each prompt line it holds starts, e.g. "Returns:"

    def lines(self) -> list[str]:
        return [ln for ln in self.body.splitlines() if ln.strip()]


def parse(text: str) -> Skill:
    """A skill file: a front matter block (name:, description:) between --- lines, then its body."""
    m = re.match(r"---\n(.*?)\n---\n(.*)", text.replace("\r\n", "\n"), re.S)
    if not m:
        raise ValueError("a skill starts with --- then name: and description: then ---")
    head = dict(re.findall(r"(?m)^(\w+):\s*(.+?)\s*$", m[1]))
    if not re.fullmatch(r"[a-z][a-z0-9_]*", head.get("name", "")) or not head.get("description"):
        raise ValueError("a skill needs a name (lowercase, like store_credit) and a description")
    starts = tuple(x.strip() for x in head.get("from_prompt", "").split("|") if x.strip())
    return Skill(head["name"], head["description"], m[2].strip(), starts)


def load() -> dict[str, Skill]:
    """Every skill in this folder, by name, in file order."""
    out = {}
    for path in sorted(DIR.glob("*.md")):
        s = parse(path.read_text(encoding="utf-8"))
        out[s.name] = s
    return out


def catalog(found: dict[str, Skill]) -> str:
    """What the prompt shows with Skills on: one line per skill, its name and description only."""
    rows = "\n".join(f"- {s.name}: {s.description}" for s in found.values())
    return ("\n\n## Skills\nSome know-how is kept out of these instructions until you need it. Before you help with "
            "one of these, call use_skill with its name; its steps then join your instructions.\n" + rows)


def without(prompt: str, found: dict[str, Skill]) -> str:
    """The prompt with every skill's lines taken out, and any heading left with nothing under it."""
    starts = tuple(f"- {x}" for s in found.values() for x in s.from_prompt)
    kept = [ln for ln in prompt.splitlines() if not (starts and ln.startswith(starts))]
    out = []
    for i, ln in enumerate(kept):
        if ln.startswith("## "):
            rest = next((x for x in kept[i + 1:] if x.strip()), "")
            if not rest or rest.startswith("## "):
                continue  # an empty section: drop its heading too
        out.append(ln)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def loaded_text(name: str, body: str) -> str:
    """How a loaded skill joins the system prompt."""
    return f"\n\n## Skill: {name} (loaded)\n{body}"
