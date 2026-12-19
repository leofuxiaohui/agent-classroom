"""AGENTS.md and the coach skill: what a student's coding agent (Claude Code, Codex) reads in this repo.

The public copy has AGENTS.md at the top and the skill in .claude/skills/ and .agents/skills/ (scripts/publish.py
places it there); here it lives in workshop/agent_skills/. Doc lint checks their paths, links and commands.
"""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
AGENTS = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
SKILL_DIR = ROOT / "workshop" / "agent_skills" / "coach"


def frontmatter(text: str) -> dict:
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert m, "a skill starts with YAML frontmatter"
    return yaml.safe_load(m.group(1))


def test_the_skill_is_named_for_its_folder_and_says_when_to_use_it():
    meta = frontmatter((SKILL_DIR / "SKILL.md").read_text(encoding="utf-8"))
    assert meta["name"] == SKILL_DIR.name
    assert 40 < len(meta["description"]) <= 1024 and "Use when" in meta["description"]


def test_agents_md_names_the_skill_and_keeps_the_student_in_charge():
    assert "`coach` skill" in AGENTS
    for rule in ("solutions/", ".env", "evals/run_evals.py", "quick check"):
        assert rule in AGENTS, rule


def test_agents_md_stays_short():
    """An agent reads it at the start of every session, and pays for each word again on every call."""
    assert len(AGENTS.split()) < 700


def test_every_check_number_and_challenge_the_skill_names_exists():
    skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    for rel in re.findall(r"`((?:challenges|solutions)/[\w./-]+)`", skill + AGENTS):
        assert (ROOT / rel).exists(), rel
