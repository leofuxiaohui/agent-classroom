"""Voice: the same Penny, heard instead of read.

A voice agent is three steps around the agent you already have:

    speech → text        the browser (web) or Twilio (phone) turns the caller's words into text
    text → Penny         run_turn, unchanged: the same prompt, tools, guardrails and traces
    text → speech        the browser or Twilio reads the answer aloud

Two things change on a voice turn, and both live here:
- VOICE_NOTE is added to the prompt, so answers are short and have nothing to look at (no lists or links).
- speakable() cleans the answer in code before it is read aloud, in case the model formats it anyway.
"""
import re

CHANNELS = ("text", "voice", "phone")  # text = typed in the chat; voice = the mic in the chat; phone = a call

VOICE_NOTE = """

## This is a voice conversation
- The customer is talking to you {how} and hears your answer read aloud. Use one to three short sentences.
- Nothing they can look at: no lists, bold, links or headings. If there are steps, give the first one and ask if they want the next.
- Speech recognition can mishear. If an order number or a name doesn't match anything, read back what you heard and ask them to confirm."""

HOW = {"voice": "out loud in the chat on the website", "phone": "on the phone"}


def prompt_note(channel: str) -> str:
    """What to add to the system prompt for this channel. Typed chat adds nothing."""
    return VOICE_NOTE.format(how=HOW[channel]) if channel in HOW else ""


# An id like CP-1001 or T-4F2A9C is read one character at a time ("C P 1 0 0 1"), never as
# "one thousand and one", so the caller can check it against their email.
_ID = re.compile(r"\b([A-Z]{1,3})-([A-Z0-9]{3,})\b")


def _spell(m: re.Match) -> str:
    return " ".join(m[1] + m[2])


def speakable(text: str) -> str:
    """Turn a chat answer into words to read aloud: no markdown, no URLs, ids spelled out."""
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)            # [Returns](/help/returns) → Returns
    s = re.sub(r"https?://\S+", "the help center", s)              # a URL is useless when you hear it
    s = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: m[1] or m[2], s)  # **bold** → bold
    s = re.sub(r"(?m)^\s*#+\s*", "", s)                            # headings
    s = re.sub(r"(?m)^\s*[-*•]\s+", "", s)                         # bullets
    s = re.sub(r"(?m)^\s*(\d+)\.\s+", r"Step \1: ", s)              # 1. Do this → Step 1: Do this
    s = re.sub(r"\s*(→|->)\s*", ", then ", s)                      # Account → Orders → ... reads as a path
    s = _ID.sub(_spell, s)
    s = re.sub(r"[\U0001F000-\U0001FAFF☀-➿]", "", s)     # emoji
    s = re.sub(r"(?<![.!?:])\n+", ". ", s)                         # a line break is a pause
    return re.sub(r"\s+", " ", s).strip()
