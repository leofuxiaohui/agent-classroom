"""A tiny help desk: stands in for Chatwoot, Zendesk or Salesforce Service Cloud.

The agent only touches it through tools.create_ticket(). Everything else here is
what the human side needs: an inbox, claim, reply, close, and reopen.

A ticket's status drives who answers the customer:
    open     handed off, waiting for a person. The bot stays quiet; messages queue here.
    claimed  a person owns the chat and replies from /desk.
    closed   back to the bot. A person can reopen it: then it's claimed again.
The pages call these three Waiting, With <name> and Back with Penny.

Stored in data/helpdesk.json (one process, so a lock is enough). The first time that file is missing,
it starts from data/helpdesk.seed.json: two example hand-offs, so a fresh clone's desk isn't empty.
They're marked "example", and the Help desk's steps and the hand-off check skip them.
"""
import json
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import business
from .config import ROOT
from . import hosted  # after ROOT, so the day 7 solution patch still applies
from .config import STORE
from . import alerts

DEFAULT_DIR = STORE.live  # data/, or your store's live/ folder
SEED = ROOT / "data" / "helpdesk.seed.json"  # Copper Pot's, so only for data/: your own store and the tests start from an empty desk
ACTIVE = ("open", "claimed")
_lock = threading.Lock()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _path(data_dir: Path | None) -> Path:
    return (data_dir or hosted.own(DEFAULT_DIR)) / "helpdesk.json"


def _real(data_dir: Path | None) -> bool:
    """The desk a person works, not an eval's, a test's or the Agent page's test bench: only this one sends alerts."""
    return data_dir is None or Path(data_dir).resolve() == DEFAULT_DIR.resolve()


def _load(data_dir: Path | None) -> list[dict]:
    path = _path(data_dir)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    if path.parent not in (SEED.parent, hosted.own(SEED.parent)) or not SEED.exists():  # a visitor's desk starts seeded too
        return []
    rows = seed()
    _save(rows, data_dir)
    return rows


def seed(now: datetime | None = None) -> list[dict]:
    """The example tickets, with their times moved to just before now and the assistant's name filled in."""
    now = now or datetime.now(timezone.utc)
    when = lambda row: (now - timedelta(minutes=row.pop("ago_min"))).isoformat(timespec="seconds")
    name = business.get("assistant_name") or "the assistant"
    rows = json.loads(SEED.read_text(encoding="utf-8"))["tickets"]
    for t in rows:
        t.update(at=when(t), example=True, trace_id="")
        for m in t["messages"]:
            m.update(at=when(m), text=m["text"].replace("{assistant}", name))
    return rows


def _save(rows: list[dict], data_dir: Path | None) -> None:
    path = _path(data_dir)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    tmp.replace(path)  # atomic: a crash mid-write never leaves half a file


def create(conversation_id: str, customer_id: str, summary: str, order_id: str, urgent: bool, trace_id: str,
           transcript: list[dict], data_dir: Path | None = None) -> dict:
    ticket = {
        "id": "T-" + uuid.uuid4().hex[:6].upper(),
        "at": _now(),
        "status": "open",
        "agent": None,
        "conversation_id": conversation_id,
        "customer_id": customer_id,
        "summary": summary,
        "order_id": order_id,
        "urgent": urgent,
        "trace_id": trace_id,
        "transcript": transcript,  # the bot conversation up to the hand-off, so nobody asks twice
        "messages": [],            # after the hand-off: {"from": customer|agent|system, "text", "at"}
    }
    with _lock:
        rows = _load(data_dir)
        rows.append(ticket)
        _save(rows, data_dir)
    if _real(data_dir):
        alerts.ticket(ticket)
    return ticket


def support_is_open(now: datetime | None = None) -> bool:
    """Is a person on the Desk right now? Penny's hand-off note depends on it (tools.handoff_to_human).

    The challenge: read support_hours from business.yaml (timezone, days, open, close) and answer
    for `now` (an aware datetime; None means the current time). Until then it always says yes, so at
    3 a.m. on a Sunday Penny still promises that a specialist will reply here.
    """
    return True


def list_tickets(limit: int = 50, data_dir: Path | None = None) -> list[dict]:
    return _load(data_dir)[::-1][:limit]


def get(ticket_id: str, data_dir: Path | None = None) -> dict | None:
    return next((t for t in _load(data_dir) if t["id"] == ticket_id), None)


def active_for(conversation_id: str, data_dir: Path | None = None) -> dict | None:
    """The open or claimed ticket for a conversation, if a person (or the queue) owns it."""
    return next((t for t in reversed(_load(data_dir))
                 if t["conversation_id"] == conversation_id and t["status"] in ACTIVE), None)


def _update(ticket_id: str, change, data_dir: Path | None) -> dict:
    with _lock:
        rows = _load(data_dir)
        ticket = next((t for t in rows if t["id"] == ticket_id), None)
        if ticket is None:
            raise KeyError(ticket_id)
        change(ticket)
        _save(rows, data_dir)
    return ticket


def add_message(ticket_id: str, sender: str, text: str, data_dir: Path | None = None) -> dict:
    if sender not in ("customer", "agent", "system"):
        raise ValueError(sender)
    def change(t):
        if t["status"] == "closed":
            raise ValueError("ticket is closed")
        t["messages"].append({"from": sender, "text": text, "at": _now()})
    return _update(ticket_id, change, data_dir)


def claim(ticket_id: str, agent: str, data_dir: Path | None = None) -> dict:
    def change(t):
        if t["status"] == "closed":
            raise ValueError("ticket is closed")
        t["status"], t["agent"] = "claimed", agent
        t["messages"].append({"from": "system", "text": f"{agent} joined the chat.", "at": _now()})
    return _update(ticket_id, change, data_dir)


def close(ticket_id: str, back_to: str = "the assistant", data_dir: Path | None = None) -> dict:
    """Hand the chat back. back_to is who answers next (the server passes the assistant's name)."""
    def change(t):
        if t["status"] != "closed":
            t["status"] = "closed"
            t["messages"].append({"from": "system", "text": f"{t['agent'] or 'Support'} handed the chat back to {back_to}.",
                                  "at": _now()})
    return _update(ticket_id, change, data_dir)


def reopen(ticket_id: str, agent: str, data_dir: Path | None = None) -> dict:
    """Take a chat back from the bot: the ticket is claimed again, by agent. Its history stays."""
    with _lock:
        rows = _load(data_dir)
        ticket = next((t for t in rows if t["id"] == ticket_id), None)
        if ticket is None:
            raise KeyError(ticket_id)
        if ticket["status"] != "closed":
            raise ValueError("only a ticket that's back with the assistant can be reopened")
        if any(t["conversation_id"] == ticket["conversation_id"] and t["status"] in ACTIVE for t in rows):
            raise ValueError("this chat has a newer ticket that's still open: use that one")
        ticket["status"], ticket["agent"] = "claimed", agent
        ticket["messages"].append({"from": "system", "text": f"{agent} reopened the chat.", "at": _now()})
        _save(rows, data_dir)
    return ticket


def latest_for(conversation_id: str, data_dir: Path | None = None) -> dict | None:
    """The newest ticket for a conversation, any status (the widget needs the 'closed' message too)."""
    return next((t for t in reversed(_load(data_dir)) if t["conversation_id"] == conversation_id), None)


def escalate(ticket_id: str, data_dir: Path | None = None) -> dict:
    """A safety report arrived while the chat was waiting: move it up the queue."""
    def change(t):
        t["urgent"] = True
        t["messages"].append({"from": "system", "text": "Marked urgent: possible safety issue.", "at": _now()})
    ticket = _update(ticket_id, change, data_dir)
    if _real(data_dir):
        alerts.ticket(ticket)
    return ticket


# ---- store credits: the approval queue ----------------------------------------------------
# A credit isn't a hand-off: the assistant keeps the chat. tools.request_credit records every request here, and
# guardrails.check_credit has already decided its status:
#     approved   on the customer's account (by the code, up to the limit, or by a person)
#     waiting    over the limit: a person on the Help desk approves or declines it
#     declined   a person said no
# Refused requests (over the order's total, a second credit) never get this far. Stored in data/credits.json.

def _credits_path(data_dir: Path | None) -> Path:
    return (data_dir or hosted.own(DEFAULT_DIR)) / "credits.json"


def _load_credits(data_dir: Path | None) -> list[dict]:
    path = _credits_path(data_dir)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def _save_credits(rows: list[dict], data_dir: Path | None) -> None:
    path = _credits_path(data_dir)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    tmp.replace(path)


def add_credit(customer_id: str, order_id: str, amount: float, reason: str, status: str, conversation_id: str = "",
               trace_id: str = "", data_dir: Path | None = None) -> dict:
    if status not in ("approved", "waiting"):
        raise ValueError(status)
    credit = {"id": "CR-" + uuid.uuid4().hex[:6].upper(), "at": _now(), "customer_id": customer_id,
              "order_id": order_id, "amount": round(float(amount), 2), "reason": reason, "status": status,
              "by": "the code" if status == "approved" else None, "decided_at": _now() if status == "approved" else None,
              "conversation_id": conversation_id, "trace_id": trace_id}
    with _lock:
        rows = _load_credits(data_dir)
        rows.append(credit)
        _save_credits(rows, data_dir)
    if status == "waiting" and _real(data_dir):
        alerts.credit(credit)
    return credit


def credits(customer_id: str | None = None, data_dir: Path | None = None) -> list[dict]:
    """Every credit, newest first; only one customer's when customer_id is given."""
    return [c for c in _load_credits(data_dir)[::-1] if customer_id in (None, c["customer_id"])]


def credit_for(order_id: str, data_dir: Path | None = None) -> dict | None:
    """The order's credit that counts (approved or waiting), if any. A declined one doesn't."""
    return next((c for c in credits(data_dir=data_dir) if c["order_id"] == order_id and c["status"] != "declined"), None)


def decide_credit(credit_id: str, approve: bool, by: str, data_dir: Path | None = None) -> dict:
    """A person on the Help desk says yes or no to a waiting credit. Only a waiting one can be decided."""
    with _lock:
        rows = _load_credits(data_dir)
        credit = next((c for c in rows if c["id"] == credit_id), None)
        if credit is None:
            raise KeyError(credit_id)
        if credit["status"] != "waiting":
            raise ValueError(f"this credit is already {credit['status']}")
        credit.update(status="approved" if approve else "declined", by=by, decided_at=_now())
        _save_credits(rows, data_dir)
    return credit
