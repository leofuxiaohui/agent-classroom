"""Tell the team when a chat is waiting for them: one short message to a webhook (Slack, Discord, or your own).

Off until ALERT_WEBHOOK is set in .env. The address is a secret: anyone who has it can post to your channel, so it's never
logged. The message says which ticket, how urgent and which order, with a link. Never the customer's name or words: those
stay on the Help desk. A webhook that's slow or down never holds up the customer's reply.
"""
import json
import os
import re
import threading
import urllib.request
from urllib.parse import urlsplit

from . import hosted

TIMEOUT = 5  # seconds


def webhook() -> str:
    """Where to post, or "" for no alerts. Https only, or this machine for a test. Never on the hosted site."""
    url = os.environ.get("ALERT_WEBHOOK", "").strip()
    part = urlsplit(url)
    ok = part.scheme == "https" or (part.scheme == "http" and part.hostname in ("localhost", "127.0.0.1"))
    return url if ok and not hosted.HOSTED else ""


def _post(url: str, text: str) -> None:
    host = urlsplit(url).hostname or ""
    key = "content" if host == "discord.com" or host.endswith(".discord.com") else "text"  # Slack and most others read "text"
    req = urllib.request.Request(url, json.dumps({key: text}).encode(), {"Content-Type": "application/json", "User-Agent": "store-help-desk"})
    try:
        urllib.request.urlopen(req, timeout=TIMEOUT).close()
    except (OSError, ValueError) as exc:
        print(f"alert not sent: {type(exc).__name__} {getattr(exc, 'code', '')}".rstrip())  # not the address


def _send(text: str) -> None:
    if url := webhook():
        threading.Thread(target=_post, args=(url, text), daemon=True).start()


def _order(order_id: str) -> str:
    """The model wrote the order number, so only one that looks like one goes out (no <!channel>, no link)."""
    return f" about order {order_id}" if re.fullmatch(r"[\w#-]{1,30}", order_id or "") else ""


def _desk(ticket_id: str = "") -> str:
    base = (os.environ.get("SITE_URL") or "http://localhost:8800").rstrip("/")
    return f"{base}/desk" + (f"#{ticket_id}" if ticket_id else "")


def ticket(t: dict) -> None:
    lead = "URGENT: a customer needs a person now" if t["urgent"] else "A customer is waiting for a person"
    _send(f"{lead}{_order(t['order_id'])} ({t['id']}). {_desk(t['id'])}")


def credit(c: dict) -> None:
    _send(f"A ${c['amount']:.2f} store credit is waiting for a yes or no{_order(c['order_id'])}. {_desk()}")
