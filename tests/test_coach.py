"""Kai, the workshop's coach: the course search, the site map, the prompt and /api/kai, with a fake model. No model calls."""
import base64
import json
import re

import pytest
from fastapi.testclient import TestClient

import server
from server import ROOT
from agent import llm
from workshop import coach


def top(query: str) -> str:
    return coach.search(query)[0]["link"]


def test_search_finds_the_unit_that_teaches_it():
    assert top("what does max_steps do").startswith("/learn/loop")
    assert top("what is a span").startswith("/learn/trace")
    assert top("why cut articles into chunks").startswith("/learn/knowledge")
    assert top("how does BM25 keyword search rank chunks").startswith("/learn/vectors#search")


def test_a_hit_links_to_a_lesson_or_names_its_document():
    hits = coach.search("how do I point the agent at my own business")
    assert hits and all(h["link"] or h["document"] for h in hits)
    assert any(h["document"] == "MAKE_IT_YOURS.md" for h in hits)


def test_every_unit_and_every_lesson_is_in_kais_index():
    # Kai stays in step with the course: the index is built from the unit files themselves (and rebuilt when one
    # changes), so a new unit or lesson is searchable with no list to update.
    from workshop import learn
    urls = {c.url for c in coach._index(coach._version()).chunks}
    for unit, _ in learn.UNITS:
        src = (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8")
        src = src[src.index("\n    steps: ["):src.index("\n    quiz: [")]  # as tests/test_lesson_content.py reads it
        ids = re.findall(r'^\s*\{ id: "(\w+)"', src, re.M)
        assert ids and f"/learn/{unit}" in urls
        assert {f"/learn/{unit}#{i}" for i in ids} <= urls, unit


def test_kais_prompt_names_no_unit_by_hand():
    # The units, their order and their names come from the sidebar (server.NAV) at run time, never from kai.md.
    prompt = (ROOT / "workshop" / "kai.md").read_text(encoding="utf-8")
    assert not re.search(r"\b(Unit|Lesson) \d", prompt)


def test_the_final_check_is_not_searchable():
    # the quick checks are taught; the final check's questions are not in the index
    quiz_q = "A customer says their name in message 1. In message 5, the agent uses it. How?"
    assert all(quiz_q not in h["text"] for h in coach.search(quiz_q, k=8))


def test_the_index_never_holds_secrets_or_runtime_files():
    idx = coach._index(coach._version())
    sources = {c.slug for c in idx.chunks} | {c.url for c in idx.chunks}
    assert not [s for s in sources if s and (s.startswith((".env", "data/", "traces", ".agents")) or "research" in s)]
    assert all(not c.slug.startswith("docs/research") for c in idx.chunks)
    assert not any("LLM_API_KEY=" in c.text for c in idx.chunks)


def test_every_unit_has_its_one_liner_in_the_site_map():
    lines = [l for l in coach.site_map(server.NAV).splitlines() if "/learn/" in l]
    missing = [l for l in lines if l.rstrip().endswith(")")]  # "- Unit 5: Loop (/learn/loop)" with nothing after it
    assert lines and not missing, missing


def test_the_site_map_lists_every_page_in_the_sidebar():
    text = coach.site_map(server.NAV)
    for group, items in server.NAV:
        assert group in text
        for href, name in items:
            assert f"({href})" in text and name in text


def test_the_prompt_has_the_page_and_the_progress():
    progress = {"xp": 40, "level": "2 (Explorer)", "units": {"memory": {"done": False, "ans": {"s:forget": 0}, "checks": 5}}}
    system = coach.system_prompt("/learn/memory", progress, server.NAV)
    assert "Memory (/learn/memory)" in system and "XP 40" in system
    assert coach.lesson_title("memory", "forget") in system  # option 0 is wrong, so Kai knows it was missed
    assert "Kai" in system and "Rosa" not in system


def test_kai_knows_the_lesson_you_are_on():
    """kai.js sends the lesson's hash too (/learn/loop#calls), so "a hint for where I am" is about that lesson."""
    system = coach.system_prompt("/learn/loop#calls", None, server.NAV)
    assert f'lesson "{coach.lesson_title("loop", "calls")}" (/learn/loop#calls)' in system
    assert coach.lesson_title("loop", "calls") and coach.lesson_title("memory", "nope") == ""
    assert "lesson" not in coach.system_prompt("/learn/memory#nope", None, server.NAV).split("this page now:")[1].splitlines()[0]
    kai = (ROOT / "web" / "kai.js").read_text(encoding="utf-8")
    assert "page: here()" in kai and 'location.hash !== "#kai"' in kai
    # The chips start a chat, like Penny's starters: once you've asked anything (a quick check's "Ask Kai for more",
    # say) they go, since they're about the page and not your question. New brings them back.
    assert "busy || asked" in kai and "!said.has(c)" not in kai


def test_every_unit_says_about_how_long_it_takes():
    """The path shows minutes before you open a unit; lesson.js's count takes over once you have."""
    for unit in ("prompt", "memory", "change"):
        assert 10 <= coach.unit_minutes(unit) <= 90, unit


@pytest.fixture
def api(monkeypatch):
    return TestClient(server.app)


def fake_model(monkeypatch, script):
    seen = []
    def chat(messages, tools=None, model="", max_tokens=800, **kw):
        seen.append({"messages": [dict(m) for m in messages], "tools": tools, "model": model, "max_tokens": max_tokens})
        return script(seen)
    monkeypatch.setattr(llm, "chat", chat)
    return seen


def reply(content="", calls=()):
    return {"model": "fake", "content": content, "tool_calls": list(calls), "finish_reason": "stop",
            "input_tokens": 1, "output_tokens": 1, "latency_ms": 0}


def test_kai_searches_the_course_then_answers(api, monkeypatch):
    def script(seen):
        if len(seen) == 1:
            return reply(calls=[{"id": "c1", "name": "search_course", "arguments": json.dumps({"query": "max_steps"})}])
        return reply("It stops the loop. See [the Loop unit](/learn/loop#limit).")
    seen = fake_model(monkeypatch, script)
    r = api.post("/api/kai", json={"messages": [{"role": "user", "content": "What does max_steps do?"}], "page": "/learn/loop", "progress": {}})
    assert r.status_code == 200
    body = r.json()
    assert "Loop unit" in body["reply"] and body["calls"] == 2
    assert any(link.startswith("/learn/loop") for link in body["links"])
    tool_msg = seen[1]["messages"][-1]
    assert tool_msg["role"] == "tool" and "/learn/loop" in tool_msg["content"]
    assert "/learn/loop" in seen[0]["messages"][0]["content"] and seen[0]["tools"]


def test_kai_gives_up_searching_after_a_few_calls(api, monkeypatch):
    seen = fake_model(monkeypatch, lambda s: reply("Here is my answer.") if s[-1]["tools"] is None else
                      reply(calls=[{"id": "c", "name": "search_course", "arguments": '{"query": "loop"}'}]))
    body = api.post("/api/kai", json={"messages": [{"role": "user", "content": "loop?"}]}).json()
    assert body["reply"] == "Here is my answer." and len(seen) == coach.MAX_CALLS


def test_kai_keeps_the_last_twelve_turns_and_uses_its_own_model(api, monkeypatch):
    monkeypatch.setenv("KAI_MODEL", "small-model")
    seen = fake_model(monkeypatch, lambda s: reply("ok"))
    msgs = [{"role": "assistant" if i % 2 else "user", "content": f"m{i}"} for i in range(30)] + [{"role": "user", "content": "last"}]
    api.post("/api/kai", json={"messages": msgs[-31:], "page": "/"})
    sent = seen[0]["messages"]
    assert len(sent) == 1 + coach.KEEP_TURNS and sent[-1]["content"] == "last"
    assert seen[0]["model"] == "small-model" and 0 < seen[0]["max_tokens"] <= 1200


def test_a_picture_goes_to_the_model_as_an_image_part(api, monkeypatch):
    seen = fake_model(monkeypatch, lambda s: reply("I see it."))
    url = "data:image/jpeg;base64," + base64.b64encode(b"x" * 100).decode()
    assert api.post("/api/kai", json={"messages": [{"role": "user", "content": "what is this?"}], "image": url}).status_code == 200
    parts = seen[0]["messages"][-1]["content"]
    assert parts[0] == {"type": "text", "text": "what is this?"} and parts[1]["image_url"]["url"] == url


def test_an_oversized_or_wrong_picture_is_refused(api, monkeypatch):
    seen = fake_model(monkeypatch, lambda s: reply("no"))
    big = "data:image/jpeg;base64," + "A" * (7 * 1024 * 1024)
    r = api.post("/api/kai", json={"messages": [{"role": "user", "content": "hi"}], "image": big})
    assert r.status_code in (400, 413)
    r = api.post("/api/kai", json={"messages": [{"role": "user", "content": "hi"}], "image": "data:text/html;base64,AAAA"})
    assert r.status_code == 400
    assert not seen  # refused before any model call


def test_bad_messages_are_refused_and_no_trace_is_written(api, monkeypatch):
    from agent import trace
    fake_model(monkeypatch, lambda s: reply("ok"))
    lines = lambda: sum(len(p.read_text(encoding="utf-8").splitlines()) for p in trace.TRACE_DIR.glob("*.jsonl"))
    before = lines()
    assert api.post("/api/kai", json={"messages": [{"role": "system", "content": "x"}]}).status_code == 422
    assert api.post("/api/kai", json={"messages": [{"role": "assistant", "content": "x"}]}).status_code == 422
    assert api.post("/api/kai", json={"messages": [{"role": "user", "content": "hi"}]}).status_code == 200
    assert lines() == before


def test_every_workshop_page_has_the_ask_kai_button(api):
    for path in ("/scorecard", "/learn/memory", "/traces", "/crm", "/desk"):
        html = api.get(path).text
        assert 'id="kai-open"' in html and "kai.js" in html and 'id="tour-open"' not in html
        # Kai's page tour (web/tour.js) loads only where the page sets one up: the CRM and the Help desk
        assert ("tour.js" in html) == (path in ("/crm", "/desk"))


def test_the_store_has_a_tour_not_a_second_agent(api):
    # On the store's website Penny is the only agent: Kai gives a tour there, with no chat.
    slug = api.get("/shop").text.split('href="/articles/', 1)[1].split('"', 1)[0]
    for path in ("/shop", f"/articles/{slug}"):
        html = api.get(path).text
        assert 'id="tour-open"' in html and "tour.js" in html
        assert 'id="kai-open"' not in html and "kai.js" not in html
    tour = (ROOT / "web" / "tour.js").read_text(encoding="utf-8")
    assert "/api/" not in tour and "data-ask" in tour  # no model call; a Try it chip opens Penny's chat


def test_penny_and_kai_share_one_voice_file():
    # Penny's mic (web/widget.js) and Kai's (web/kai.js) both use web/speech.js, so neither keeps a copy that can
    # drift: the voice scoring, the listening and the sentence-by-sentence reading live there once.
    web = ROOT / "web"
    shared = (web / "speech.js").read_text(encoding="utf-8")
    assert "function quality(v)" in shared and "SpeechRecognition" in shared and "speechSynthesis" in shared
    for name in ("widget.js", "kai.js", "landing.html"):  # the home page's two chats too (HOME_SOP D10)
        code = (web / name).read_text(encoding="utf-8")
        assert "Speech.listen(" in code and "Speech.say(" in code, name
        for copy in ("SpeechRecognition", "speechSynthesis", "SpeechSynthesisUtterance", "NOVELTY", "getVoices"):
            assert copy not in code, f"{name} has its own {copy}: use web/speech.js"
    assert 'Speech.voice("penny"' in (web / "widget.js").read_text(encoding="utf-8")
    assert 'Speech.voice("kai"' in (web / "kai.js").read_text(encoding="utf-8")


def test_every_page_with_a_mic_loads_the_voice_file_first(api):
    for path in ["/shop", "/agent", "/units", "/"]:
        html = api.get(path).text
        assert "speech.js" in html, path
        for user in ("widget.js", "kai.js"):
            if user in html:
                assert html.index("speech.js") < html.index(user), (path, user)


def test_penny_and_kai_chat_the_same_way():
    # One chat everywhere (2026-12-14): one box with the icons inside, no paperclip for Kai (a screenshot still comes
    # in by paste), and the store's voice loop: the mic is a stop square while the answer is read, then it listens again
    # on its own, and saying nothing ends it. The header says is listening, is thinking…, is speaking.
    kai = (ROOT / "web" / "kai.js").read_text(encoding="utf-8")
    store = (ROOT / "web" / "widget.js").read_text(encoding="utf-8")
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert "kai-attach" not in kai and 'type="file"' not in kai, "no paperclip: the box looks like Penny's"
    assert 'addEventListener("paste"' in kai and "attach(f)" in kai, "a pasted screenshot still goes to Kai"
    assert "early.end(plain, hear) : Speech.say(plain, voice, hear)" in kai, "Kai listens again once he has spoken"
    assert "else setTalking(false);  // you said nothing" in kai and "else setTalking(false);  // you said nothing" in store
    for words in ('"is listening"', '"is thinking…"', '"is speaking"', '"Kai is speaking…"', '"Listening…"'):
        assert words in kai, words
    assert "${bot} is speaking…`" in store and "press the mic to stop" not in store, "short words: the mic is the stop button"
    for js in (kai, store):
        assert "micSpeaks(true)" in js and 'rx="2" fill="currentColor"' in js, "a stop square while the answer is read"
    assert ".kai-btn.speaking { animation: none; }" in css and ".cl-form #cl-mic.speaking { animation: none; }" in css


def test_kai_reads_each_unit_s_pov_on_its_overview():
    # The POV moved from Lesson 1 to the Intro (pov: on the unit); Kai still knows Riley's pan and the Monday inbox.
    src = (ROOT / "web" / "learn" / "plan.html").read_text(encoding="utf-8")
    overview = coach._unit_chunks("plan", "Plan the job", src)[0]
    assert overview.section == "Overview" and "Monday morning" in overview.text and "four steps" in overview.text


def test_kai_reads_a_lesson_link_as_its_words():
    s = 'Guard it (${link(6, "Unit 6, lesson 7", "approve")}), stop at the limit (${link(5, "lesson 3", "limit")}), see ${link(10)}.'
    assert coach._plain(s) == "Guard it (Unit 6, lesson 7), stop at the limit (lesson 3), see Unit 10."


def test_kai_knows_the_home_page():
    # the home page has a live Kai for any question about the course: he's told where he is and what it's for
    line = coach.system_prompt("/", None, server.NAV).split("this page now:")[1].splitlines()[0]
    assert "home page" in line and "path" in line
