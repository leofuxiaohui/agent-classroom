"""Model: one function that calls any OpenAI-compatible chat API.

Swap providers by changing .env only (OpenAI, Ollama, OpenRouter, a company
API). Nothing else in the agent knows which model it is talking to.
"""
import time

import httpx
import openai
from openai import OpenAI

from . import hosted
from .config import LLM

_client = None

# A failed call is tried again, twice, after a short wait. A busy API answers 429 ("too many requests") and may
# ask for a minute's wait (retry-after: 60). The OpenAI client's own retries would wait that long, and a customer or
# a student would sit in silence, so we retry here instead and never wait more than MAX_WAIT. If the retries fail
# too, the caller answers with a kind error (see agent/loop.py) rather than keep them waiting.
RETRIES = 2
MAX_WAIT = 5.0  # seconds
RETRYABLE = (openai.RateLimitError, openai.InternalServerError, openai.APIConnectionError)  # incl. timeouts


def client() -> OpenAI:
    global _client
    if _client is None:
        if not (LLM.base_url and LLM.api_key and LLM.model):
            raise RuntimeError("Set LLM_BASE_URL, LLM_API_KEY and LLM_MODEL in .env (see .env.example)")
        http = httpx.Client(verify=LLM.ca_cert) if LLM.ca_cert else None
        _client = OpenAI(base_url=LLM.base_url, api_key=LLM.api_key, http_client=http, timeout=LLM.timeout,
                         max_retries=0)  # chat() does the retries, with a cap on the wait
    return _client


def retry_wait(exc: Exception, attempt: int) -> float:
    """Seconds to wait before trying again: what the server asked for (retry-after), else 0.5 s, 1 s, ...,
    and never more than MAX_WAIT."""
    response = getattr(exc, "response", None)
    try:
        asked = float(response.headers.get("retry-after") or 0) if response is not None else 0.0
    except ValueError:  # retry-after can also be a date; then use the backoff
        asked = 0.0
    return min(asked or 0.5 * 2 ** attempt, MAX_WAIT)


# How to ask a model not to think first. Each provider names the switch differently, and some reject a
# switch they don't know, so a model that isn't listed gets none. Add your model's family here.
NO_THINKING = {
    "claude": {"thinking": {"type": "disabled"}},  # Anthropic
    "gpt-6": {"reasoning_effort": "none"},         # OpenAI
}


# Some models refuse a stop list: gpt-6-luna answers 400, "doesn't support the stopSequences field".
# Then chat() asks again without it and cuts the reply at the first stop word itself, where the API would have
# stopped (the stop word left out). The model still writes, and bills, the whole reply. Models that refused are
# kept here, so the next call skips the refused try.
NO_STOP: set[str] = set()


def refused_stop(exc: Exception) -> bool:
    """True if the API turned the call down because of the stop list."""
    return isinstance(exc, openai.BadRequestError) and "stop" in str(exc).lower()


def cut_at_stop(text: str, stop: list[str]) -> tuple[str, bool]:
    """The text up to the first stop word (not including it), and whether one was found."""
    hits = [i for i in (text.find(s) for s in stop if s) if i >= 0]
    return (text[:min(hits)], True) if hits else (text, False)


def thinking_off(model: str) -> dict:
    """The request fields that ask this model not to think first ({} if we don't know its switch)."""
    name = model.lower().rsplit("/", 1)[-1]  # OpenRouter's "openai/gpt-6-luna" is the gpt-6 family too
    return next((switch for family, switch in NO_THINKING.items() if name.startswith(family)), {})


def chat(messages: list[dict], tools: list[dict] | None = None, model: str = "", max_tokens: int = 800,
         stop: list[str] | None = None, think: bool = True) -> dict:
    """Call the model once. Returns the reply message plus usage and latency for the trace.
    max_tokens caps the reply (it stops mid-sentence, finish_reason "length"); stop ends it at any of those words
    (and if the model refuses stop, this code cuts the reply there instead: see NO_STOP).
    Some models think (hidden) before they write, and that counts toward max_tokens. think=False asks them not to,
    with the switch from NO_THINKING; the lessons and the Help desk draft use it."""
    started = time.perf_counter()
    # No temperature: newer models (e.g. Claude 5.5) only accept the default.
    kwargs = {"model": model or LLM.model, "messages": messages, "max_tokens": max_tokens}
    if tools:
        kwargs["tools"] = tools
    in_code = bool(stop) and kwargs["model"] in NO_STOP  # this model refused stop before: cut the reply here
    if stop and not in_code:
        kwargs["stop"] = stop
    extra = {}
    if LLM.no_cache:  # see LLM_NO_CACHE in .env.example
        extra["cache"] = {"no-cache": True, "no-store": True}
    if not think:
        extra.update(thinking_off(kwargs["model"]))
    if extra:
        kwargs["extra_body"] = extra
    hosted.allow()  # the hosted site: has this visitor, their network or the site spent today's budget? (agent/hosted.py)
    try:
        resp = _create(kwargs)
    except openai.BadRequestError as exc:
        if not (kwargs.pop("stop", None) and refused_stop(exc)):
            raise
        NO_STOP.add(kwargs["model"])
        in_code = True
        resp = _create(kwargs)
    msg = resp.choices[0].message
    usage = resp.usage
    content, finish, hit = msg.content or "", resp.choices[0].finish_reason, False
    if in_code:
        content, hit = cut_at_stop(content, stop)
        finish = "stop" if hit else finish
    tokens_in = getattr(usage, "prompt_tokens", 0) if usage else 0
    tokens_out = getattr(usage, "completion_tokens", 0) if usage else 0
    hosted.spend((tokens_in or 0) + (tokens_out or 0), resp.model, getattr(usage, "cost", None))
    return {
        "model": resp.model,
        "content": content,
        "tool_calls": [
            {"id": tc.id, "name": tc.function.name, "arguments": tc.function.arguments}
            for tc in (msg.tool_calls or [])
        ],
        "finish_reason": finish,
        "stop_in_code": in_code,  # the model refused stop, so this code looked for the stop words instead
        "cut_in_code": hit,       # ...and found one, and cut the reply there
        "thought": getattr(msg, "reasoning_content", None) is not None or bool(getattr(msg, "thinking_blocks", None)),
        "input_tokens": tokens_in,
        "output_tokens": tokens_out,
        # The part of output_tokens the model spent thinking (hidden), when the provider says.
        "thinking_tokens": getattr(getattr(usage, "completion_tokens_details", None), "reasoning_tokens", 0) or 0,
        "latency_ms": round((time.perf_counter() - started) * 1000),
    }


def _create(kwargs: dict):
    """One request, tried again after a short wait if the server was busy or the network failed."""
    for attempt in range(RETRIES + 1):
        try:
            return client().chat.completions.create(**kwargs)
        except RETRYABLE as exc:
            if attempt == RETRIES:
                raise
            time.sleep(retry_wait(exc, attempt))
