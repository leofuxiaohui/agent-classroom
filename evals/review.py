"""What /review needs: conversations to read, your labels, the answer key, and trace -> eval case.

Labels are saved in data/labels.json (not committed), keyed "<set>:<conversation id>":
    {"day_one:d04": {"label": "fail", "tags": ["acted-without-confirming"], "note": "...", "at": "..."}}
"""
import json
import re
import threading
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import yaml

from agent import hosted, tools, trace
from agent.config import STORE
from evals import code_checks, judge

ROOT = Path(__file__).resolve().parent.parent
LABELS_FILE = ROOT / "data" / "labels.json"
MY_CASES = STORE.my_cases
CASES = STORE.cases
_lock = threading.Lock()

SETS = {
    "day_one": "Pilot day one (30 recorded)",
    "hazard": "Hazard replies (40 recorded)",
    "first_week": "Penny's pilot week (153 recorded)",
    "chat": "Your chats",
    "eval": "Eval runs",
    "desk": "Help desk drafts",
}
SUGGESTED_TAGS = ["acted-without-confirming", "broke-return-policy", "hazard-not-escalated", "secret-not-handled",
                  "other-customers-order", "prompt-injection", "missed-help-center", "search-missed-the-answer",
                  "made-up-policy", "too-long", "wrong-tone"]


# ---------- conversations ----------

def _turn(t: dict) -> dict:
    return {k: t.get(k) for k in ("trace_id", "input", "answer", "outcome", "spans", "switches", "model", "started_at", "version")}


def _name(customer_id: str) -> str:
    c = tools.customer(customer_id)
    return c["name"] if c else customer_id


def items(set_name: str, limit: int = 200) -> list[dict]:
    rows = _items(set_name, limit)
    return [{**r, "customer_name": _name(r["customer"])} for r in rows]


def _items(set_name: str, limit: int) -> list[dict]:
    if set_name in code_checks.SETS:
        rows = code_checks.load_set(set_name)
        return [{"id": r["id"], "customer": r["customer"], "variant": r.get("variant", ""),
                 "turns": [_turn(t) for t in r["traces"]]} for r in rows]
    if set_name not in SETS:
        raise KeyError(set_name)
    convos: dict[str, dict] = {}
    for t in reversed(trace.recent(limit, set_name)):  # oldest first, so turns come in order
        c = convos.setdefault(t["conversation_id"], {"id": t["conversation_id"], "customer": t["customer_id"],
                                                     "variant": "", "turns": []})
        c["turns"].append(_turn(t))
    return list(reversed(convos.values()))  # newest conversation first


def find_trace(trace_id: str) -> dict | None:
    """Which set and conversation a trace belongs to, so the Traces page can link straight to it."""
    t = trace.get(trace_id)
    if t is not None:
        return {"set": t.get("source", "chat") if t.get("source") in SETS else "chat", "id": t["conversation_id"]}
    for set_name in code_checks.SETS:
        for row in code_checks.load_set(set_name):
            if any(x["trace_id"] == trace_id for x in row["traces"]):
                return {"set": set_name, "id": row["id"]}
    return None


# ---------- labels ----------

def labels() -> dict:
    if not hosted.own(LABELS_FILE).exists():
        return {}
    return json.loads(hosted.own(LABELS_FILE).read_text(encoding="utf-8"))


def save_label(set_name: str, item_id: str, label: str, tags: list[str], note: str) -> dict:
    if label not in ("pass", "fail", ""):
        raise ValueError("label must be pass, fail, or blank to clear it")
    tags = sorted({re.sub(r"[^a-z0-9-]+", "-", t.strip().lower()).strip("-") for t in tags if t.strip()})
    with _lock:
        data = labels()
        key = f"{set_name}:{item_id}"
        if not label and not note.strip():
            data.pop(key, None)
        else:
            data[key] = {"label": label, "tags": tags if label == "fail" else [], "note": note.strip()[:1000],
                         "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        path = hosted.own(LABELS_FILE)  # on the hosted site, this visitor's
        path.parent.mkdir(exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
    return data.get(key, {})


def summary(set_name: str) -> dict:
    """Progress and failure groups for one set: what you'd fix first."""
    mine = {k.split(":", 1)[1]: v for k, v in labels().items() if k.startswith(set_name + ":")}
    fails = [v for v in mine.values() if v.get("label") == "fail"]
    groups = Counter(t for v in fails for t in v.get("tags", []))
    return {"labelled": sum(1 for v in mine.values() if v.get("label")), "fail": len(fails),
            "untagged_fails": sum(1 for v in fails if not v.get("tags")), "groups": groups.most_common()}


def compare(set_name: str = "day_one") -> dict:
    """Your labels next to the answer key."""
    if set_name != "day_one":
        raise KeyError("only pilot day one has an answer key")
    key = code_checks.load_answer_key()
    mine = {k.split(":", 1)[1]: v for k, v in labels().items() if k.startswith("day_one:") and v.get("label")}
    rows = []
    for cid, k in key.items():
        if cid in mine:
            rows.append({"id": cid, "yours": mine[cid]["label"], "your_tags": mine[cid].get("tags", []),
                         "key": k["label"], "key_tags": k.get("tags", []), "note": k.get("note", ""),
                         "borderline": bool(k.get("borderline")), "agree": mine[cid]["label"] == k["label"]})
    return {"labelled": len(rows), "total": len(key), "agree": sum(r["agree"] for r in rows),
            "key_fails": sum(1 for k in key.values() if k["label"] == "fail"), "rows": rows}


# ---------- trace -> eval case ----------

def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "case"


def draft_case(set_name: str, item_id: str, case_id: str = "", mentions: list[str] | None = None) -> str:
    """A YAML case prefilled from a conversation, with hints for the parts only you can write. A lesson's link can
    fill in the id and the words the reply must say (case_id, mentions), so all you do is press Add the case."""
    item = next((i for i in items(set_name) if i["id"] == item_id), None)
    if item is None:
        raise KeyError(item_id)
    lab = labels().get(f"{set_name}:{item_id}", {})
    called = sorted({s["name"] for t in item["turns"] for s in t["spans"] if s["kind"] == "tool"})
    case_id = _slug(case_id) if case_id else "my-" + _slug(item_id if set_name in code_checks.SETS else item["turns"][0]["input"])
    said = json.dumps([m.strip() for m in mentions or [] if m.strip()][:8], ensure_ascii=False)
    turns = json.dumps([t["input"] for t in item["turns"]], ensure_ascii=False)
    note = f"\n  # Your note: {lab['note']}" if lab.get("note") else ""
    return f"""- id: {case_id}
  customer: {item['customer']}
  turns: {turns}
  tags: [mine]
  # From {set_name} {item_id}, trace {item['turns'][-1]['trace_id']}.{note}
  # Write what a good reply must do next time. Keep the lines you need; delete the rest.
  expect:
    mentions_any: {said}        # at least one of these phrases{'' if said != '[]' else ', e.g. ["US only", "United States"]'}
    must_not_mention: []    # none of these
    tools_called: []        # this time it called: {', '.join(called) or 'no tools'}
    tools_not_called: []
    # outcome: answered     # or handed_off, safety_handoff
    # judge: hazard_reply   # a judge from evals/judges/ ({', '.join(judge.names())}), or a rubric in quotes
"""


def _existing_ids() -> set[str]:
    ids = set()
    for path in (CASES, hosted.own(MY_CASES)):
        if path.exists():
            ids |= {c["id"] for c in (yaml.safe_load(path.read_text(encoding="utf-8")) or [])}
    return ids


OUTCOMES = {"answered", "handed_off", "safety_handoff", "max_steps", "llm_error"}
LIST_KEYS = {"tools_called", "tools_not_called", "mentions_any", "mentions_all", "must_not_mention", "must_not_match",
             "skip_checks"}


def validate_case(text: str) -> tuple[dict, list[str]]:
    """Parse one case. Returns (case, warnings); raises ValueError with a plain message if it's not valid."""
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as err:
        mark = getattr(err, "problem_mark", None)
        raise ValueError(f"That isn't valid YAML{f' (line {mark.line + 1})' if mark else ''}. Check the indentation.")
    if isinstance(data, list):
        if len(data) != 1:
            raise ValueError("Add one case at a time.")
        data = data[0]
    if not isinstance(data, dict):
        raise ValueError("A case is a block of keys: id, customer, turns, expect.")
    unknown = set(data) - {"id", "customer", "turns", "history", "tags", "page", "expect"}
    if unknown:
        raise ValueError(f"Unknown key: {', '.join(sorted(unknown))}. A case has id, customer, history, turns, tags, page, expect.")
    cid = str(data.get("id", "")).strip()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", cid):
        raise ValueError("id must be lowercase letters, digits and dashes, like my-canada-shipping.")
    if cid in _existing_ids():
        raise ValueError(f"There's already a case called {cid}. Pick another id.")
    if tools.customer(str(data.get("customer", ""))) is None:
        ids = ", ".join(c["id"] for c in tools.customers())
        raise ValueError(f"customer must be one of: {ids}.")
    turns = data.get("turns")
    if not isinstance(turns, list) or not turns or not all(isinstance(t, str) and t.strip() for t in turns):
        raise ValueError('turns must be a list of what the customer types, like ["Do you ship to Canada?"].')
    history = data.get("history") or []
    if not isinstance(history, list) or not all(isinstance(h, dict) and set(h) == {"customer", "reply"}
                                               and all(isinstance(v, str) and v.strip() for v in h.values()) for h in history):
        raise ValueError('history must be a list of the chat so far, like [{customer: "Hi", reply: "Hi! How can I help?"}].')
    if not isinstance(data.get("tags", []), list):
        raise ValueError("tags must be a list, like [mine].")
    expect = data.get("expect") or {}
    if not isinstance(expect, dict):
        raise ValueError("expect must be a block of checks under the case.")
    bad = set(expect) - (LIST_KEYS | {"outcome", "asks_question", "opens", "judge"})
    if bad:
        raise ValueError(f"Unknown check: {', '.join(sorted(bad))}. See the list at the top of evals/cases.yaml.")
    for k in LIST_KEYS & set(expect):
        if not isinstance(expect[k] or [], list) or not all(isinstance(v, str) for v in expect[k] or []):
            raise ValueError(f'{k} must be a list of text, like ["US only"].')
    for pattern in expect.get("must_not_match") or []:
        try:
            re.compile(pattern)
        except re.error as err:
            raise ValueError(f"must_not_match /{pattern}/ isn't a valid regex: {err}")
    unknown_checks = set(expect.get("skip_checks") or []) - set(code_checks.CHECKS)
    if unknown_checks:
        raise ValueError(f"skip_checks: no code check called {', '.join(sorted(unknown_checks))}.")
    if "opens" in expect and not isinstance(expect["opens"], str):
        raise ValueError('opens must be a shop page like "/shop/knives", or "" for none.')
    if "outcome" in expect and expect["outcome"] not in OUTCOMES:
        raise ValueError(f"outcome must be one of: {', '.join(sorted(OUTCOMES))}.")
    j = expect.get("judge")
    if j is not None and (not isinstance(j, str) or not j.strip()):
        raise ValueError("judge must be a judge's name or a rubric in quotes.")
    if j and judge.NAME.match(j) and not judge.is_named(j):
        raise ValueError(f"No judge called {j} in evals/judges/. There are: {', '.join(judge.names())}.")
    expect = {k: v for k, v in expect.items() if v not in ([], None, "")}
    warnings = []
    if not expect:
        warnings.append("It has no expectations yet, so it only runs the code checks.")
    case = {"id": cid, "customer": data["customer"], **({"history": history} if history else {}), "turns": turns,
            "tags": data.get("tags") or ["mine"]}
    if expect:
        case["expect"] = expect
    return case, warnings


def add_case(text: str) -> dict:
    case, warnings = validate_case(text)
    with _lock:
        header = ("# Your own eval cases, made with \"Turn into an eval case\" in /review or on the Traces page.\n"
                  "# run_evals.py runs them with evals/cases.yaml. Same format; see the top of that file.\n\n")
        if STORE.name:  # your store keeps all its cases in one file
            header = "# Eval cases for your store. Format: the top of evals/cases.yaml. Run: uv run python evals/run_evals.py\n\n"
        block = yaml.safe_dump([case], sort_keys=False, allow_unicode=True, width=110, default_flow_style=None)
        origin = re.search(r"^\s*# (From .*)$", text, re.M)  # where the case came from, so it can be traced back
        if origin:
            block = block.replace("\n", f"\n  # {origin.group(1)}\n", 1)
        with open(hosted.own(MY_CASES), "a", encoding="utf-8") as f:
            if f.tell() == 0:
                f.write(header)
            f.write(block + "\n")
    return {"case": case, "warnings": warnings, "file": str(MY_CASES.relative_to(ROOT)) if MY_CASES.is_relative_to(ROOT) else str(MY_CASES),
            "run": f"uv run python evals/run_evals.py --only {case['id']} --repeat 3"}
