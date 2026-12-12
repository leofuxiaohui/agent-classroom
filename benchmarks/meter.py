"""What each model call really cost and how long it took, read off the API's own response.

    meter.install()               # route the agent's model client through the meter
    with meter.tag("luna|case-1"):  # every call made in this thread from now on is filed under that key
        ...
    meter.calls("luna|case-1")    # [{"status", "model", "seconds", "cost", "tokens_in", "cached", "tokens_out", "reasoning", "wait"}]

cost is the billed cost sent in an x-litellm-response-cost header, as LiteLLM-style proxies do (0 if none is
sent). Tokens come from the response's usage. A response that isn't a 200 (an API error the client then retries) is recorded too, with the
server's retry-after, so a slow answer can be told apart from a slow model. Nothing here changes the request, so a
benchmark measures the agent exactly as it runs.
"""
import json
import threading
import time
from contextlib import contextmanager

import httpx
from openai import OpenAI

from agent import llm
from agent.config import LLM

_local = threading.local()
_lock = threading.Lock()
_calls: dict[str, list[dict]] = {}


@contextmanager
def tag(key: str):
    """File every model call made in this thread under key (one benchmark answer), for as long as the block runs."""
    old = getattr(_local, "key", None)
    _local.key = key
    try:
        yield
    finally:
        _local.key = old


def calls(key: str) -> list[dict]:
    with _lock:
        return list(_calls.get(key, []))


def _on_request(request: httpx.Request):
    request.extensions["started"] = time.perf_counter()


def _on_response(response: httpx.Response):
    if not response.request.url.path.endswith("/chat/completions"):
        return
    response.read()
    seconds = time.perf_counter() - response.request.extensions.get("started", time.perf_counter())
    try:
        body = json.loads(response.content)
    except ValueError:
        body = {}
    usage = body.get("usage") or {}
    row = {"status": response.status_code, "wait": response.headers.get("retry-after") or "",
           "model": str(body.get("model") or ""), "seconds": round(seconds, 2),
           "cost": float(response.headers.get("x-litellm-response-cost") or 0),
           "tokens_in": usage.get("prompt_tokens") or 0,
           "cached": (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0,
           "tokens_out": usage.get("completion_tokens") or 0,
           "reasoning": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0}
    with _lock:
        _calls.setdefault(getattr(_local, "key", None) or "", []).append(row)


BATCH_WAIT = 60.0  # a benchmark can wait out a busy API's retry-after; a person on the site gets agent/llm.py's short cap


def install():
    """Swap the agent's model client for one with the meter's hooks. Same URL, key, timeout and retries as agent/llm.py
    (the client retries nothing; llm.chat does, with a capped wait), so each try is metered as its own response."""
    hooks = {"request": [_on_request], "response": [_on_response]}
    http = httpx.Client(verify=LLM.ca_cert or True, event_hooks=hooks, timeout=LLM.timeout)
    llm._client = OpenAI(base_url=LLM.base_url, api_key=LLM.api_key, http_client=http, timeout=LLM.timeout, max_retries=0)
    llm.MAX_WAIT = BATCH_WAIT


def totals(rows: list[dict]) -> dict:
    """One answer's calls added up."""
    return {"calls": len(rows), "cost": sum(r["cost"] for r in rows), "tokens_in": sum(r["tokens_in"] for r in rows),
            "cached": sum(r["cached"] for r in rows), "tokens_out": sum(r["tokens_out"] for r in rows),
            "model_seconds": round(sum(r["seconds"] for r in rows), 2), "call_seconds": [r["seconds"] for r in rows if r.get("status", 200) < 400],  # answered calls only
            "served_by": sorted({r["model"] for r in rows if r["model"]}),
            "errors": [f"{r.get('status')} retry-after {r.get('wait') or '-'}" for r in rows if r.get("status", 200) >= 400]}
