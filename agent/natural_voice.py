"""Natural voice: ElevenLabs reads Kai's and Penny's spoken answers, in place of the browser's own voice.

Off unless ELEVENLABS_API_KEY is in the environment. It is on agentclassroom.dev, where every spoken answer uses it
(no switch: the browser's voice is only the backup); a laptop without the key keeps the browser's free voice
(web/speech.js), and nothing changes.

A clip is one request to ElevenLabs' Flash model, the fastest (about half a second for a sentence). What protects
the credits:
- a clip is at most MAX_CHARS characters: web/speech.js splits a long answer at its sentences;
- on the hosted site, a count of clips a day per visitor, per address and for the whole site
  (guardrails.VOICE_CLIPS_DAY and the two after it, counted by agent/hosted.py);
- the key has a monthly credit cap of its own, set when it was made, which ElevenLabs enforces whatever this code does.
When anything goes wrong the route answers 503, and the page reads the rest with the browser's voice.
"""
import os

import httpx

# Kai and Penny never share a voice, so you can tell the coach from the agent by ear (as in web/speech.js).
# The owner picked both by ear from samples (2026-12-18).
VOICES = {
    "kai": "UgBBYS2sOqTuMpoF3BR0",    # Mark: calm and conversational, Leo's voice in Saylia
    "penny": "EST9Ui6982FZPSi7gCHi",  # Elise: warm, natural and engaging, from the Voice Library
}
NAMES = {"kai": "Mark", "penny": "Elise"}
# ElevenLabs' speed, 0.7 to 1.2. Mark at 1.0 read as a calm podcast host, slow for a coach in a chat.
SPEED = {"kai": 1.1, "penny": 1.0}
MODEL = "eleven_flash_v2_5"
FORMAT = "mp3_44100_64"  # speech, not music: half the bytes of 128 kbps, and it sounds the same through a laptop
MAX_CHARS = 500
API = "https://api.elevenlabs.io"
TIMEOUT = httpx.Timeout(20.0, connect=5.0)


class VoiceError(Exception):
    """ElevenLabs didn't give a clip: no key, out of credits, too many at once, or the network."""


def key() -> str:
    return os.environ.get("ELEVENLABS_API_KEY", "").strip()


def on() -> bool:
    return bool(key())


def clean(text: str) -> str:
    """The words to read: one line, trimmed. Empty or longer than MAX_CHARS is the caller's mistake."""
    return " ".join(str(text).split())


def _client() -> httpx.Client:  # one per clip: it closes when the clip has streamed (the tests swap in a fake)
    return httpx.Client(timeout=TIMEOUT)


def clip(who: str, text: str):
    """Ask for the clip and check ElevenLabs said yes; return an iterator of its MP3 bytes, streamed as they come.

    Raises VoiceError before any byte is sent, so the route can still answer 503."""
    if not on():
        raise VoiceError("no ELEVENLABS_API_KEY")
    client = _client()
    try:
        request = client.build_request(
            "POST", f"{API}/v1/text-to-speech/{VOICES[who]}/stream", params={"output_format": FORMAT},
            headers={"xi-api-key": key()}, json={"text": text, "model_id": MODEL, "voice_settings": {"speed": SPEED[who]}})
        response = client.send(request, stream=True)
    except httpx.HTTPError as exc:
        client.close()
        raise VoiceError(f"ElevenLabs: {type(exc).__name__}") from exc
    if response.status_code != 200:
        said = response.read()[:200].decode(errors="replace")
        response.close(), client.close()
        raise VoiceError(f"ElevenLabs {response.status_code}: {said}")

    def chunks():
        try:
            yield from response.iter_bytes()
        finally:
            response.close(), client.close()
    return chunks()
