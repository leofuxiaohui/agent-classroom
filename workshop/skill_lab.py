"""Unit 22, Skills: the API its lessons call (/api/learn/skills...). Penny's real skills from agent/skills/.

    GET  /api/learn/skills          the skills, what she reads with Skills off and on, the size of each, and Riley's
                                    recorded chats for Which skill? (no model)
    POST /api/learn/skills/pick     one message to Penny with Skills on: which skill does she load? (one model call; nothing runs)
    POST /api/learn/skills/enforce  the returns skill with lines taken out, beside check_return() on Jordan's skillet,
                                    and Penny's recorded replies with the window line and without it (no model)

pick takes your edits too: a skill you wrote (Write a skill). They live in that one
request only: nothing is written to agent/skills/, and the model's answer is shown, never run.
"""
import inspect
import json
import re
import textwrap
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from agent import business, guardrails, skills, tools
from agent.config import LLM, Switches
from agent.loop import PROMPT_FILE, fill, prompt_values, system_prompt
from workshop.learn import _call, _customer, _toks

router = APIRouter(prefix="/api/learn/skills")
JORDAN, SKILLET = "cust_jordan", "CP-1002"  # delivered 45 days ago, past the 30-day window


def _skills(customer: dict) -> list[dict]:
    values = prompt_values(customer)
    out = []
    for s in skills.load().values():
        body = fill(s.body, values)
        out.append({"name": s.name, "description": s.description, "body": body, "lines": body.splitlines(),
                    "chars": len(body), "tokens": _toks(body), "line_tokens": _toks(f"- {s.name}: {s.description}")})
    return out


@router.get("")
def overview(customer_id: str = "cust_you"):
    """Penny's skills, and what she reads before the first message with Skills off (every line) and on (names only)."""
    c = _customer(customer_id)
    off, on = system_prompt(c, Switches()), system_prompt(c, Switches(skills=True))
    catalog = fill(skills.catalog(skills.load()), prompt_values(c)).strip()
    use = tools.SKILL_TOOLS["use_skill"][1]
    return {"skills": _skills(c), "catalog": catalog, "use_skill": use,
            "off": {"chars": len(off), "tokens": _toks(off)}, "on": {"chars": len(on), "tokens": _toks(on)},
            "folder": "agent/skills/", "chats": _chats()}


class NewSkill(BaseModel):
    name: str = Field(max_length=40)
    description: str = Field(max_length=300)
    body: str = Field(max_length=2000)


class PickIn(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    customer_id: str = "cust_you"
    descriptions: dict[str, str] = Field(default_factory=dict)  # your edits to a skill's description
    names: dict[str, str] = Field(default_factory=dict)  # a skill's name as she reads it, e.g. returns -> notes
    extra: NewSkill | None = None  # a skill you wrote, for this request only


@router.post("/pick")
def pick(body: PickIn):
    """Which skill would Penny load for this message? One call with her prompt as it is with Skills on, the catalog
    holding your edits, and her tools. What she asks for is shown, never run."""
    found = skills.load()
    shown = [body.names.get(n, n) for n in found]
    if set(body.descriptions) - set(found) or set(body.names) - set(found) or len(set(shown)) < len(shown) \
            or not all(re.fullmatch(r"[a-z][a-z0-9_]{0,39}", n) for n in body.names.values()):
        raise HTTPException(400, "Edit only Penny's own skills, each with its own name of lowercase letters, digits and _.")
    if any(not d.strip() or len(d) > 300 for d in body.descriptions.values()):
        raise HTTPException(400, "A description needs a few words, and 300 characters at most.")
    found = {body.names.get(n, n): skills.Skill(body.names.get(n, n), body.descriptions.get(n, s.description).strip(), s.body, s.from_prompt)
             for n, s in found.items()}
    if body.extra:
        x = body.extra
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", x.name) or x.name in found:
            raise HTTPException(400, "Name your skill in lowercase letters, digits and _, and not like one Penny has.")
        if not x.description.strip() or not x.body.strip():
            raise HTTPException(400, "Your skill needs a description and at least one line.")
        found[x.name] = skills.Skill(x.name, x.description.strip(), x.body.strip())
    c = _customer(body.customer_id)
    values = prompt_values(c)
    text = PROMPT_FILE.read_text(encoding="utf-8")
    system = fill(skills.without(text, found) + skills.catalog(found), values)
    schemas = [schema for _, schema in tools.available(Switches(skills=True)).values()]
    sent = [{"role": "system", "content": system}, {"role": "user", "content": body.message}]
    reply = _call(sent, schemas, "")
    asked = []
    for call in reply["tool_calls"]:
        try:
            args = json.loads(call["arguments"] or "{}")
        except ValueError:
            args = {}
        asked.append({"name": call["name"], "arguments": args})
    picked = [a["arguments"].get("name") for a in asked if a["name"] == "use_skill"]
    loaded = {n: fill(found[n].body, values) for n in picked if n in found}
    catalog = fill(skills.catalog(found), values).strip()
    return {**reply, "asked": asked, "picked": picked, "loaded": loaded, "catalog": catalog,
            "model": reply.get("model") or LLM.model, "request": {"model": LLM.model, "messages": sent, "tools": schemas}}


class EnforceIn(BaseModel):
    drop: list[int] = Field(default_factory=list)  # which lines of the returns skill to take out (0-based)


@router.post("/enforce")
def enforce(body: EnforceIn):
    """Take lines out of the returns skill: what she would read, and what check_return() says on Jordan's skillet.
    The code reads the order and business.yaml, never the skill, so its answer can't change."""
    c = _customer(JORDAN)
    lines = fill(skills.load()["returns"].body, prompt_values(c)).splitlines()
    kept = [ln for i, ln in enumerate(lines) if i not in set(body.drop)]
    order = next((o for o in tools._db()["orders"] if o["id"] == SKILLET), None)
    ok, why = guardrails.check_return(order, JORDAN)
    src = inspect.getsource(guardrails.check_return).splitlines()
    rule = [ln for ln in src if "window" in ln]  # where the code reads the window, and refuses past it
    return {"lines": lines, "kept": kept, "order": {"id": SKILLET, "item": order["item"], "delivered_days_ago": order["delivered_days_ago"]},
            "allowed": ok, "reason": why, "rule": textwrap.dedent("\n".join(rule)).splitlines(), "file": "agent/guardrails.py",
            "chats": _recorded()}


RECORDED = Path(__file__).with_name("skills_recorded.json")  # scripts/skill_examples.py writes it
CHATS = Path(__file__).with_name("skills_chats.json")  # scripts/skill_examples.py chats writes it
# Which recorded chat Which skill? shows for each message: one whose turns read in order (on the mugs, the one where
# she asks "add 2 sets?", so Riley's "Yes, 2 sets" answers it). The lesson grades all three for its count.
CHAT_SHOWN = {"Return my pan": 0, "Put 2 mugs in my cart": 1, "Where's my kettle?": 0, "Can I get credit for a late box?": 0, "no_yes": 0}


def _chats() -> dict:
    """Riley's recorded chats with Skills on: each turn's words and every tool Penny called, with its inputs."""
    rec = json.loads(CHATS.read_text(encoding="utf-8"))
    return {"model": rec["model"], "recorded": rec["recorded"], "shown": CHAT_SHOWN, "chats": rec["chats"],
            "credit_limit": business.get("credits")["auto_approve_up_to"]}


SHOW = 2  # which chat of each side the lesson shows: the two read most alike, so the one difference stands out


def _recorded() -> dict:
    """Penny's real first reply to Jordan with the window line and without it, and how often she named the window."""
    rec = json.loads(RECORDED.read_text(encoding="utf-8"))
    def side(chats):
        firsts = [c[0]["penny"] for c in chats]
        return {"said": firsts[SHOW], "named": sum("30-day" in f for f in firsts), "of": len(firsts)}
    return {"with": side(rec["with"]), "without": side(rec["without"]), "asked": rec["with"][SHOW][0]["jordan"],
            "model": rec["model"], "recorded": rec["recorded"]}
