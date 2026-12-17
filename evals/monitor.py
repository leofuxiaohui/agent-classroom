"""Monitor: how the agent is doing, from its traces alone (Unit 12).

Every number here comes from fields each trace already has (outcome, duration_ms, tokens, spans) plus the
free online marks (evals/online.py). Nothing calls the model. Three kinds of number:

  health   is it up and quick?        error rate, loop-limit rate, p50 and p95 time per turn
  cost     what does it spend?        tokens per turn, and dollars if you set LLM_PRICE_IN / LLM_PRICE_OUT
  quality  is it doing the job?       code-check flags, hand-offs, customers asking for a person or repeating

An alert is a line you draw before anything goes wrong ("more than 2% errors in a day"). When a day crosses
it, Monitor says so. The lines below are a starting point: move them once you know what normal looks like.
"""
import os
from collections import Counter

from agent import trace
from evals import code_checks, online

# name: (what it means, how to read it from a day's numbers, the line)
ALERTS = {
    "errors": ("The model couldn't be reached", lambda s: s["rates"]["llm_error"], 0.02),
    "loop_limit": ("Turns stopped at max_steps", lambda s: s["rates"]["max_steps"], 0.02),
    "hand_offs": ("Turns handed to a person (including safety)", lambda s: s["rates"]["handed_off"] + s["rates"]["safety_handoff"], 0.25),
    "flags": ("A code check failed (a rule broke)", lambda s: s["flags_total"], 0),
    "repeats": ("Customers said it again in other words", lambda s: s["signal_rates"].get("rephrased", 0), 0.10),
    "slow": ("p95 time for one turn, in seconds", lambda s: s["p95_ms"] / 1000, 10),
}
OUTCOMES = ("answered", "handed_off", "safety_handoff", "max_steps", "llm_error")


def traces_for(set_name: str, limit: int = 2000) -> list[dict]:
    """Every turn in a set: a recorded one (first_week, day_one, hazard) or live ones from traces/ (chat, eval, desk, all)."""
    if set_name in code_checks.SETS:
        return [{**t, "variant": r.get("variant", "")} for r in code_checks.load_set(set_name) for t in r["traces"]]
    return trace.recent(limit, "" if set_name == "all" else set_name)


def price() -> tuple[float, float] | None:
    """Dollars per million input and output tokens, from .env. None if not set: then Monitor shows tokens only."""
    try:
        return float(os.environ["LLM_PRICE_IN"]), float(os.environ["LLM_PRICE_OUT"])
    except (KeyError, ValueError):
        return None


def percentile(values: list[int], p: float) -> int:
    """The value p of the way up the sorted list: p50 is the median, p95 the slow end."""
    if not values:
        return 0
    values = sorted(values)
    return values[min(len(values) - 1, round(p * (len(values) - 1)))]


def summarize(traces: list[dict], marks: dict[str, dict]) -> dict:
    """The numbers for one group of traces (a day, a version, or all of them)."""
    n = len(traces) or 1
    outcomes = Counter(t.get("outcome", "") for t in traces)
    tokens_in = sum(t.get("input_tokens", 0) for t in traces)
    tokens_out = sum(t.get("output_tokens", 0) for t in traces)
    flags, signals = Counter(), Counter()
    for t in traces:
        m = marks.get(t["trace_id"], {})
        flags.update(m.get("flags", {}).keys())
        signals.update(m.get("signals", []))
    rate = price()
    ms = [t.get("duration_ms", 0) for t in traces]
    mean = sum(ms) / n
    return {
        "turns": len(traces),
        "conversations": len({t.get("conversation_id") or t["trace_id"] for t in traces}),
        "outcomes": {o: outcomes.get(o, 0) for o in OUTCOMES},
        "rates": {o: outcomes.get(o, 0) / n for o in OUTCOMES},
        "p50_ms": percentile([t.get("duration_ms", 0) for t in traces], 0.5),
        "p95_ms": percentile([t.get("duration_ms", 0) for t in traces], 0.95),
        # the average, how many turns were quicker than it, and the two slowest: a few slow turns pull it up
        "mean_ms": round(mean),
        "under_mean": sum(1 for x in ms if x < mean),
        "slowest_ms": sorted(ms, reverse=True)[:2],
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "tokens_per_turn": round((tokens_in + tokens_out) / n),
        "cost": round((tokens_in * rate[0] + tokens_out * rate[1]) / 1e6, 4) if rate else None,
        "tools": dict(Counter(name for t in traces for name in t.get("tools_called", [])).most_common()),
        "guardrails": dict(Counter(s["name"] for t in traces for s in t.get("spans", []) if s["kind"] == "guardrail").most_common()),
        "flags": dict(flags.most_common()),
        "flags_total": sum(flags.values()),
        "signals": dict(signals.most_common()),
        "signal_rates": {k: v / n for k, v in signals.items()},
    }


def alerts(stats: dict) -> list[dict]:
    """The lines this group crossed."""
    out = []
    for name, (what, read, line) in ALERTS.items():
        value = read(stats)
        if value > line:
            out.append({"alert": name, "what": what, "value": value, "line": line})
    return out


def report(traces: list[dict]) -> dict:
    """All of it at once, by day and by version, with alerts per day. What /api/monitor returns."""
    marks = online.score(traces)
    days: dict[str, list] = {}
    versions: dict[str, list] = {}
    for t in sorted(traces, key=lambda t: t.get("started_at", "")):
        days.setdefault(t.get("started_at", "")[:10], []).append(t)
        versions.setdefault(t.get("version") or "unlabelled", []).append(t)
    by_day = [{"day": d, "versions": sorted({t.get("version") or "unlabelled" for t in ts}), **summarize(ts, marks)}
              for d, ts in days.items()]
    for d in by_day:
        d["alerts"] = alerts(d)
    return {
        "total": summarize(traces, marks),
        "by_day": by_day,
        "by_version": [{"version": v, "note": ts[0].get("version_note", ""), **summarize(ts, marks)} for v, ts in versions.items()],
        "alert_lines": {name: {"what": what, "line": line} for name, (what, _, line) in ALERTS.items()},
        # every turn on its own, small: Monitor draws one dot each (when, how long, how it ended)
        "each": [{"id": t["trace_id"], "at": t.get("started_at", ""), "ms": t.get("duration_ms", 0), "outcome": t.get("outcome", ""),
                  "says": (t.get("input") or "")[:80]} for t in sorted(traces, key=lambda t: t.get("started_at", ""))],
        "signals": online.SIGNALS,
        "priced": price() is not None,
    }
