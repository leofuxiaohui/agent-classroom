"""Team notes and tags on a customer, for the CRM (/crm).

The team writes them; the assistant never reads them. No tool returns them and the prompt doesn't name them, so a note like
"always asks for a discount" can't slip into a reply (tests/test_team_tools.py checks). Stored in notes.json, beside the tickets.
"""
import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import guardrails, hosted
from .config import STORE

DEFAULT_DIR = STORE.live  # data/, or your store's live/ folder
MAX_NOTES, MAX_CHARS = 50, 1000  # on one customer, in one note
MAX_TAGS, TAG_CHARS = 6, 20
_lock = threading.Lock()


def path() -> Path:
    return hosted.own(DEFAULT_DIR) / "notes.json"  # on the hosted site, this visitor's


def _load() -> dict:
    return json.loads(path().read_text(encoding="utf-8")) if path().exists() else {}


def _change(customer_id: str, change) -> dict:
    with _lock:
        rows = _load()
        mine = rows.setdefault(customer_id, {"tags": [], "notes": []})
        change(mine)
        if not mine["tags"] and not mine["notes"]:
            del rows[customer_id]
        tmp = path().with_suffix(".tmp")
        tmp.write_text(json.dumps(rows, indent=1), encoding="utf-8")
        tmp.replace(path())
        return mine


def get(customer_id: str) -> dict:
    """{"tags": [...], "notes": [newest first]}"""
    return _load().get(customer_id) or {"tags": [], "notes": []}


def tags() -> dict[str, list[str]]:
    """Every customer's tags, for the CRM's list."""
    return {cid: row["tags"] for cid, row in _load().items()}


def add(customer_id: str, text: str, by: str = "") -> dict:
    text, _ = guardrails.redact_secrets(text.strip()[:MAX_CHARS])  # a card number doesn't belong in a note either
    if not text:
        raise ValueError("The note is empty.")

    def change(mine):
        if len(mine["notes"]) >= MAX_NOTES:
            raise ValueError(f"That's {MAX_NOTES} notes already. Delete one first.")
        mine["notes"].insert(0, {"id": uuid.uuid4().hex[:8], "text": text, "by": by.strip()[:60],
                                 "at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    return _change(customer_id, change)


def remove(customer_id: str, note_id: str) -> dict:
    return _change(customer_id, lambda mine: mine.update(notes=[n for n in mine["notes"] if n["id"] != note_id]))


def set_tags(customer_id: str, names: list[str]) -> dict:
    """Replace the tags: trimmed, no repeats whatever their capitals, MAX_TAGS at most."""
    kept = {}
    for name in names:
        name = guardrails.redact_secrets(" ".join(name.split())[:TAG_CHARS].strip())[0]
        if name:
            kept.setdefault(name.lower(), name)
    if len(kept) > MAX_TAGS:
        raise ValueError(f"{MAX_TAGS} tags at most.")
    return _change(customer_id, lambda mine: mine.update(tags=list(kept.values())))
