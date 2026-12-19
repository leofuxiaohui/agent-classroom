"""Natural voice (agent/natural_voice.py): ElevenLabs reads Kai's and Penny's spoken answers where the server has a
key, for every spoken answer (no switch). Off without one; each clip is short, counted a day on the hosted site, and anything that fails is a 503 the
page answers with the browser's voice (web/speech.js). ElevenLabs is a fake here: no credits are spent."""
import json
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

import server
from agent import guardrails, hosted, natural_voice

ROOT = Path(__file__).resolve().parent.parent
MP3 = b"ID3\x04fake-mp3-bytes"


@pytest.fixture
def eleven(monkeypatch):
    """A key, and a fake ElevenLabs that records each request and answers with status (200: a clip)."""
    monkeypatch.setenv("ELEVENLABS_API_KEY", "sk_test")
    seen = {"requests": [], "status": 200}

    def answer(request: httpx.Request) -> httpx.Response:
        seen["requests"].append(request)
        if seen["status"] != 200:
            return httpx.Response(seen["status"], json={"detail": {"status": "quota_exceeded"}})
        return httpx.Response(200, content=MP3, headers={"content-type": "audio/mpeg"})
    monkeypatch.setattr(natural_voice, "_client", lambda: httpx.Client(transport=httpx.MockTransport(answer)))
    return seen


@pytest.fixture
def site(tmp_path, monkeypatch):
    """The hosted site on one server (no Supabase), with small counts so the limits are quick to reach."""
    monkeypatch.setattr(hosted, "HOSTED", True)
    monkeypatch.setattr(hosted, "ROOT", tmp_path)
    monkeypatch.setattr(hosted, "VISITORS", tmp_path / "visitors")
    monkeypatch.setattr(hosted, "USAGE", tmp_path / "usage.json")
    monkeypatch.setattr(hosted, "_switches", {})
    monkeypatch.setattr(hosted, "_last_sweep", [time.time()])
    monkeypatch.setattr(hosted, "_voice", {"day": "", "visitor": {}, "ip": {}, "site": 0})
    monkeypatch.setattr(guardrails, "VOICE_CLIPS_DAY", 3)
    monkeypatch.setattr(guardrails, "VOICE_CLIPS_IP_DAY", 5)
    monkeypatch.setattr(guardrails, "VOICE_CLIPS_SITE_DAY", 7)
    monkeypatch.delenv("TRUST_PROXY", raising=False)
    return tmp_path


def say(client: TestClient, who: str = "kai", text: str = "Nice work."):
    return client.get(f"/api/voice/{who}", params={"text": text})


# ---- off without a key ------------------------------------------------------------------------------------------

def test_without_a_key_natural_voice_is_off_and_no_clip_is_made(monkeypatch):
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    c = TestClient(server.app)
    assert c.get("/api/voice").json()["natural"] is False
    assert say(c).status_code == 404


def test_the_page_learns_the_names_and_the_longest_clip(eleven):
    d = TestClient(server.app).get("/api/voice").json()
    assert d == {"natural": True, "names": {"kai": "Mark", "penny": "Elise"}, "max_chars": natural_voice.MAX_CHARS}


# ---- a clip -------------------------------------------------------------------------------------------------------

def test_kai_speaks_as_mark_a_little_faster_and_penny_as_elise_on_flash(eleven):
    c = TestClient(server.app)
    for who in ("kai", "penny"):
        r = say(c, who, "  Hi   Riley!\n")
        assert r.status_code == 200 and r.content == MP3
        assert r.headers["content-type"] == "audio/mpeg"
        assert r.headers["cache-control"] == "private, max-age=86400"  # the same words replay from the browser's cache
    kai, penny = eleven["requests"]
    assert kai.url.path == f"/v1/text-to-speech/{natural_voice.VOICES['kai']}/stream"
    assert penny.url.path == f"/v1/text-to-speech/{natural_voice.VOICES['penny']}/stream"
    assert natural_voice.VOICES["kai"] != natural_voice.VOICES["penny"]  # you tell the coach from the agent by ear
    assert json.loads(kai.content) == {"text": "Hi Riley!", "model_id": "eleven_flash_v2_5",  # one clean line, the fastest model
                                       "voice_settings": {"speed": 1.1}}  # Mark at 1.0 was slow for a coach
    assert json.loads(penny.content)["voice_settings"] == {"speed": 1.0}
    assert all(0.7 <= v <= 1.2 for v in natural_voice.SPEED.values())  # ElevenLabs' range
    assert kai.headers["xi-api-key"] == "sk_test"


def test_a_clip_is_short_and_only_kai_or_penny_speak(eleven):
    c = TestClient(server.app)
    assert say(c, "kai", "x" * (natural_voice.MAX_CHARS + 1)).status_code == 400
    assert say(c, "kai", "   ").status_code == 400
    assert say(c, "kai", "x" * 5000).status_code == 422
    assert say(c, "leo").status_code == 422
    assert say(c, "kai", "x" * natural_voice.MAX_CHARS).status_code == 200
    assert len(eleven["requests"]) == 1  # nothing else reached ElevenLabs


def test_when_elevenlabs_says_no_the_page_gets_a_503(eleven):
    eleven["status"] = 401  # out of credits, or the key's cap
    r = say(TestClient(server.app))
    assert r.status_code == 503
    assert "sk_test" not in r.text


# ---- the hosted site's counts (agent/guardrails.py) --------------------------------------------------------------

def test_a_visitor_gets_todays_clips_then_a_429(site, eleven):
    c = TestClient(server.app)
    assert [say(c).status_code for _ in range(3)] == [200, 200, 200]
    r = say(c)
    assert r.status_code == 429 and r.json()["detail"] == guardrails.LIMIT_WORDS["voice"]
    assert len(eleven["requests"]) == 3


def test_a_clip_elevenlabs_didnt_give_doesnt_count(site, eleven):
    c = TestClient(server.app)
    eleven["status"] = 503
    assert [say(c).status_code for _ in range(4)] == [503] * 4
    eleven["status"] = 200
    assert [say(c).status_code for _ in range(3)] == [200, 200, 200]


def test_a_new_cookie_doesnt_start_a_new_count_for_the_address(site, eleven):
    a, b, d = TestClient(server.app), TestClient(server.app), TestClient(server.app)  # one address, three cookies
    assert [say(a).status_code for _ in range(3)] == [200] * 3
    assert [say(b).status_code for _ in range(2)] == [200] * 2
    r = say(d)
    assert r.status_code == 429 and r.json()["detail"] == guardrails.LIMIT_WORDS["voice_ip"]


def test_the_site_has_a_count_for_everyone(site, eleven, monkeypatch):
    monkeypatch.setattr(guardrails, "VOICE_CLIPS_IP_DAY", 100)
    clients = [TestClient(server.app) for _ in range(3)]
    codes = [say(c).status_code for c in clients for _ in range(3)]
    assert codes.count(200) == 7 and codes[-1] == 429
    assert say(clients[0]).json()["detail"] in (guardrails.LIMIT_WORDS["voice"], guardrails.LIMIT_WORDS["voice_site"])


def test_the_limits_are_set_and_an_address_gets_more_than_a_visitor():
    assert 0 < guardrails.VOICE_CLIPS_DAY < guardrails.VOICE_CLIPS_IP_DAY < guardrails.VOICE_CLIPS_SITE_DAY
    for kind in ("voice", "voice_ip", "voice_site"):
        assert "browser's voice" in guardrails.LIMIT_WORDS[kind]


# ---- the page side lives in one file ----------------------------------------------------------------------------

def test_only_speech_js_asks_for_clips_and_the_voice_ids_live_in_one_place():
    web = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "web").glob("*.js")}
    assert [n for n, t in web.items() if "/api/voice" in t] == ["speech.js"]
    for vid in natural_voice.VOICES.values():
        hits = [p for p in ROOT.rglob("*.py") if ".venv" not in p.parts and vid in p.read_text(encoding="utf-8", errors="ignore")]
        assert hits == [ROOT / "agent" / "natural_voice.py"]
    speech = web["speech.js"]
    assert "browserSay" in speech and "localStorage" not in speech  # no switch: on wherever the server has a key
    pages = "".join(web.values()) + (ROOT / "web" / "landing.html").read_text(encoding="utf-8")
    assert "kai-natural" not in pages and "cl-natural" not in pages
