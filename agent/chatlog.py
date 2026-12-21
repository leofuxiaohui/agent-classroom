"""Each message to Penny or Kai and the reply, saved on the live site for the owner to read and improve the course
(the privacy page says so): scripts/chat_report.py reads them. Never shown to a student or another visitor, and never
saved on a laptop.

Saved only for a visit telemetry counts (agent/telemetry.py: not the owner's browser, a crawler or a test browser),
under the hashed visitor id as in events, in the chats table (agent/hosted.sql), kept 30 days. A card number or password
typed into a chat is masked first (guardrails.redact_secrets). Never raises: a lost database must not break a chat.
"""
from . import cloud, guardrails, hosted, telemetry

BOTS = {"penny", "kai", "lesson"}
SAID, REPLY = 2000, 4000  # characters kept of a message and of a reply


def _masked(text, most: int) -> str:
    text, _ = guardrails.redact_secrets(str(text or ""))
    return text[:most]


def save(bot: str, said: str, reply: str, *, place: str = "", convo: str = "") -> bool:
    """Keep one exchange, if this request is counted. True if saved."""
    v = hosted.current()
    if bot not in BOTS or not telemetry.on() or not telemetry.COUNTED.get() or not v or not str(said or "").strip():
        return False
    row = {"who": hosted.hashed(v.id), "bot": bot, "place": telemetry._clean(place, 160), "convo": telemetry._clean(convo, 40),
           "said": _masked(said, SAID), "reply": _masked(reply, REPLY)}
    try:
        cloud.upsert("chats", row)
        return True
    except Exception:
        return False
