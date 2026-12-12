"""agent/llm.py retries a failed call itself, and never waits long. No model calls: the client is faked."""
from types import SimpleNamespace

import httpx
import openai
import pytest

from agent import llm


def rate_limited(retry_after: str = "60") -> openai.RateLimitError:
    response = httpx.Response(429, headers={"retry-after": retry_after}, request=httpx.Request("POST", "http://llm.test/v1"))
    return openai.RateLimitError("Too many requests", response=response, body=None)


def ok_reply():
    msg = SimpleNamespace(content="Hi!", tool_calls=None)
    return SimpleNamespace(model="m", choices=[SimpleNamespace(message=msg, finish_reason="stop")], usage=None)


@pytest.fixture
def fake(monkeypatch):
    """A client whose answers come from a list: an exception is raised, anything else returned. Sleeps are recorded."""
    state = {"answers": [], "tries": 0, "slept": []}

    def create(**kwargs):
        state["tries"] += 1
        answer = state["answers"].pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setattr(llm, "client", lambda: client)
    monkeypatch.setattr(llm.time, "sleep", state["slept"].append)
    return state


def test_a_rate_limit_asking_for_a_minute_waits_only_a_few_seconds(fake):
    fake["answers"] = [rate_limited("60"), ok_reply()]
    assert llm.chat([{"role": "user", "content": "hi"}])["content"] == "Hi!"
    assert fake["tries"] == 2 and fake["slept"] == [llm.MAX_WAIT] and llm.MAX_WAIT <= 5


def test_without_a_retry_after_it_backs_off_briefly(fake):
    fake["answers"] = [openai.APIConnectionError(request=httpx.Request("POST", "http://llm.test/v1")),
                       rate_limited("not-a-number"), ok_reply()]
    llm.chat([{"role": "user", "content": "hi"}])
    assert fake["slept"] == [0.5, 1.0]


def test_it_gives_up_after_two_retries_so_the_caller_can_answer_kindly(fake):
    fake["answers"] = [rate_limited(), rate_limited(), rate_limited(), ok_reply()]
    with pytest.raises(openai.RateLimitError):
        llm.chat([{"role": "user", "content": "hi"}])
    assert fake["tries"] == 1 + llm.RETRIES == 3 and sum(fake["slept"]) <= 2 * llm.MAX_WAIT


def test_a_bad_request_is_not_retried(fake):
    bad = openai.BadRequestError("bad", response=httpx.Response(400, request=httpx.Request("POST", "http://llm.test/v1")), body=None)
    fake["answers"] = [bad, ok_reply()]
    with pytest.raises(openai.BadRequestError):
        llm.chat([{"role": "user", "content": "hi"}])
    assert fake["tries"] == 1 and fake["slept"] == []


def test_the_client_itself_retries_nothing(monkeypatch):
    """Its own retries would wait as long as the server asks (up to a minute), so llm.chat does them instead."""
    monkeypatch.setattr(llm, "_client", None)
    monkeypatch.setattr(llm.LLM, "base_url", "http://llm.test/v1")
    monkeypatch.setattr(llm.LLM, "api_key", "test")
    monkeypatch.setattr(llm.LLM, "model", "m")
    assert llm.client().max_retries == 0
    monkeypatch.setattr(llm, "_client", None)


def bad_request(message: str) -> openai.BadRequestError:
    return openai.BadRequestError(message, response=httpx.Response(400, request=httpx.Request("POST", "http://llm.test/v1")), body=None)


def reply_of(text: str, finish: str = "stop"):
    msg = SimpleNamespace(content=text, tool_calls=None)
    return SimpleNamespace(model="m", choices=[SimpleNamespace(message=msg, finish_reason=finish)], usage=None)


@pytest.fixture
def sent(fake, monkeypatch):
    """The kwargs of every request, and a fresh list of models that refused stop."""
    monkeypatch.setattr(llm, "NO_STOP", set())
    calls, create = [], llm.client().chat.completions.create
    def record(**kwargs):
        calls.append(dict(kwargs))
        return create(**kwargs)
    llm.client().chat.completions.create = record
    return calls


def test_a_model_that_refuses_stop_gets_its_reply_cut_in_code(fake, sent):
    """gpt-6-luna: 400, "doesn't support the stopSequences field". Ask again without it, cut here."""
    fake["answers"] = [bad_request("This model doesn't support the stopSequences field. Remove stopSequences and try again."),
                       reply_of("A cast iron skillet is heavy. It holds heat.", "length")]
    r = llm.chat([{"role": "user", "content": "hi"}], model="gpt-6-luna", stop=["."])
    assert r["content"] == "A cast iron skillet is heavy" and r["finish_reason"] == "stop" and r["stop_in_code"] and r["cut_in_code"]
    assert sent[0]["stop"] == ["."] and "stop" not in sent[1] and fake["slept"] == []
    # The next call skips the refused try: one request, no stop in it.
    fake["answers"] = [reply_of("No full stop here")]
    r = llm.chat([{"role": "user", "content": "hi"}], model="gpt-6-luna", stop=["."])
    assert len(sent) == 3 and "stop" not in sent[2]
    assert r["content"] == "No full stop here" and r["finish_reason"] == "stop" and r["stop_in_code"] and not r["cut_in_code"]


def test_the_reply_ends_at_the_first_of_several_stop_words():
    assert llm.cut_at_stop("Yes! Sure. Done", [".", "!"]) == ("Yes", True)
    assert llm.cut_at_stop("Nothing to cut", ["."]) == ("Nothing to cut", False)


def test_a_model_that_takes_stop_is_sent_it_and_other_bad_requests_still_fail(fake, sent):
    fake["answers"] = [reply_of("Fine")]
    r = llm.chat([{"role": "user", "content": "hi"}], model="claude-haiku-5-5", stop=["."])
    assert sent[0]["stop"] == ["."] and not r["stop_in_code"]
    fake["answers"] = [bad_request("max_tokens is too large")]
    with pytest.raises(openai.BadRequestError):
        llm.chat([{"role": "user", "content": "hi"}], model="claude-haiku-5-5", stop=["."])
    assert llm.NO_STOP == set()
    fake["answers"] = [bad_request("This model doesn't support the stopSequences field.")]
    with pytest.raises(openai.BadRequestError):  # no stop was sent, so a mention of it is not a refusal of ours
        llm.chat([{"role": "user", "content": "hi"}], model="claude-haiku-5-5")
