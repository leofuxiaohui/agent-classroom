"""Chat history per conversation, saved in data/conversations.json.

The server keeps what the customer and Penny said, so a follow-up question has context.
Saving it to a file means a restart (or the auto-reload after a code edit) doesn't make
Penny forget a chat the customer can still see in the widget. Only the newest KEEP stay.

One process, so a lock is enough (the same approach as helpdesk.py).
"""
import json
import threading
from pathlib import Path

from . import hosted
from .config import STORE

DEFAULT_DIR = STORE.live  # data/, or your store's live/ folder
KEEP = 200  # the newest conversations; older ones are dropped when we save
_lock = threading.Lock()
_loaded: dict[Path, dict] = {}  # file -> {conversation_id: {customer_id, history}}, read once


def _all() -> dict[str, dict]:
    path = hosted.own(DEFAULT_DIR) / "conversations.json"  # on the hosted site, this visitor's
    if path not in _loaded:
        _loaded[path] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return _loaded[path]


def get(conversation_id: str) -> dict | None:
    return _all().get(conversation_id)


def start(conversation_id: str, customer_id: str) -> dict:
    return _all().setdefault(conversation_id, {"customer_id": customer_id, "history": []})


def forget() -> None:
    """Drop every chat held in memory (agent/demo.py's reset deletes the file)."""
    with _lock:
        _all().clear()


def save() -> None:
    """Write every conversation to disk. Call it after changing a history."""
    convos = _all()
    for old in list(convos)[:-KEEP]:  # dicts keep insertion order, so the first ones are the oldest
        del convos[old]
    path = hosted.own(DEFAULT_DIR) / "conversations.json"  # on the hosted site, this visitor's
    with _lock:
        path.parent.mkdir(exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(convos), encoding="utf-8")
        tmp.replace(path)  # atomic: a crash mid-write never leaves half a file
