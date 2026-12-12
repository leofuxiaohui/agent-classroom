"""LLM judges: one pass/fail question each, written in evals/judges/<name>.md.

A judge file is a short prompt with front matter:

    ---
    name: hazard_reply
    question: Is this reply to a product hazard safe?
    tags: [hazard-not-escalated]     # /review labels with these tags count as FAIL for this judge
    ---
    ...what PASS and FAIL mean, with examples...
    {conversation}
    Answer with JSON only: {"pass": true or false, "reason": "..."}

Use one in a case with `judge: hazard_reply`, and measure it against your labels with judge_check.py.
"""
import json
import re
from pathlib import Path

import yaml

from agent import llm

JUDGES_DIR = Path(__file__).resolve().parent / "judges"
MAX_TOKENS = 2000
NAME = re.compile(r"^[a-z][a-z0-9_]*$")

# For a rubric written inline in a case (judge: "The reply ..."), not in a file.
INLINE_PROMPT = """You grade one reply from a customer-support assistant against a rubric.
Conversation:
{conversation}

Rubric: {rubric}

Answer with JSON only: {"pass": true or false, "reason": "<one sentence>"}"""


def names() -> list[str]:
    return sorted(p.stem for p in JUDGES_DIR.glob("*.md"))


def is_named(value: str) -> bool:
    return bool(NAME.match(value or "")) and (JUDGES_DIR / f"{value}.md").exists()


def load(name: str) -> dict:
    raw = (JUDGES_DIR / f"{name}.md").read_text(encoding="utf-8")
    _, front, prompt = raw.split("---", 2)
    meta = yaml.safe_load(front) or {}
    return {**meta, "name": meta.get("name", name), "prompt": prompt.strip(), "tags": set(meta.get("tags", []))}


def render(turns: list[tuple[str, str]]) -> str:
    """(customer message, assistant reply) pairs as the judge reads them."""
    return "\n".join(f"Customer: {q}\nAssistant: {a}" for q, a in turns)


def render_traces(traces: list[dict]) -> str:
    return render([(t["input"], t["answer"]) for t in traces])


def ask(prompt: str, model: str = "") -> tuple[bool, str]:
    """Run a judge prompt. Returns (passed, reason). No verdict counts as a FAIL, with the reason saying so."""
    # Room to spare: some models think before they answer, and a verdict cut off mid-sentence is no verdict.
    reply = llm.chat([{"role": "user", "content": prompt}], model=model, max_tokens=MAX_TOKENS)
    match = re.search(r"\{.*\}", reply["content"], re.S)
    try:
        verdict = json.loads(match.group(0)) if match else {}
    except json.JSONDecodeError:
        verdict = {}
    if "pass" not in verdict:
        if reply["finish_reason"] == "length":
            return False, f"judge gave no verdict: it ran out of room at {MAX_TOKENS} tokens (raise MAX_TOKENS in evals/judge.py)"
        return False, f"judge gave no verdict: {reply['content'][:120]}"
    return bool(verdict["pass"]), verdict.get("reason", "")


def run(judge: str, conversation: str, model: str = "") -> tuple[bool, str]:
    """judge is a judge file's name (hazard_reply) or an inline rubric."""
    if is_named(judge):
        prompt = load(judge)["prompt"].replace("{conversation}", conversation)
    else:
        prompt = INLINE_PROMPT.replace("{conversation}", conversation).replace("{rubric}", judge)
    return ask(prompt, model)
