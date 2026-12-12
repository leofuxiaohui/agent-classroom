"""Online scoring: what you can learn from every live trace, for free.

Two kinds of marks, both from code (no model calls, so they can run on every message):
  flags    the code checks (evals/code_checks.py) on the conversation so far. A flag is a rule that broke.
  signals  what the customer did that hints something went wrong: they asked for a person, they said it
           again in other words, or the turn ended in a hand-off, an error or the loop limit.
           There's no thumbs-up button, so these are the customer's feedback.

In production this runs as a small job after each trace is written. Here it runs when a page asks for
it (Traces, Monitor, Review): the same code, the same answer, and nothing to set up.
An LLM judge is different: it costs money per trace, so it runs on demand, on a sample (Unit 11).
"""
import re

from evals import code_checks

# "I want to talk to a person", "can I speak with someone", "a real human please"
ASKED_FOR_PERSON = re.compile(
    r"\b(real|actual|live) (person|human|agent)\b|\b(talk|speak|chat) (to|with) (a |an |)(person|human|someone|somebody|agent|"
    r"representative|rep|manager|support)\b|\bhuman,? please\b|\bspecialist\b", re.I)
# "No, I mean ...", "That's not what I asked", "I already told you"
REPHRASE_CUE = re.compile(r"^(no[,.! ]|nope|that'?s not|that is not|that isn'?t|i (mean|meant|said|asked|already)|you didn'?t|"
                          r"still\b|again\b|not what i)", re.I)
WORD = re.compile(r"[a-z0-9']+")
SMALL = {"the", "a", "an", "my", "i", "is", "it", "to", "of", "and", "or", "for", "on", "in", "do", "you", "me", "can", "what",
         "how", "where", "when", "please", "this", "that", "with", "was", "be", "are", "your", "at", "have", "just", "so"}

SIGNALS = {  # name: what it means, shown on Traces and Monitor
    "asked_for_person": "The customer asked for a person",
    "rephrased": "The customer said it again in other words",
    "handed_off": "Penny handed the chat to a person",
    "safety": "A safety hand-off (the code skipped the model)",
    "error": "The model couldn't be reached (llm_error)",
    "loop_limit": "The loop hit max_steps",
}


def _words(text: str) -> set[str]:
    return {w for w in WORD.findall((text or "").lower()) if w not in SMALL and len(w) > 2}


def rephrased(message: str, before: str) -> bool:
    """The same question again: a cue like "No, I mean", or most of the same words as the message before."""
    return bool(rephrased_why(message, before))


def rephrased_why(message: str, before: str) -> str:
    """Why rephrased() fired, in words a student can check against the chat, or "" when it didn't."""
    m = message.strip()
    if REPHRASE_CUE.search(m):
        return f"this message starts with “{' '.join(m.split()[:3])}”, a cue that the customer is saying it again"
    a, b = _words(m), _words(before)
    if a and b and len(a & b) / len(a | b) >= 0.5:
        return f"most of its words are in the message before too ({', '.join(sorted(a & b)[:4])})"
    return ""


def conversations(traces: list[dict]) -> list[dict]:
    """Traces grouped into conversations, each in the order it happened (the shape code_checks reads)."""
    convos: dict[str, dict] = {}
    for t in sorted(traces, key=lambda t: t.get("started_at", "")):
        key = t.get("conversation_id") or t["trace_id"]
        convos.setdefault(key, {"id": key, "customer": t.get("customer_id", ""), "traces": []})["traces"].append(t)
    return list(convos.values())


# Why each signal fired, for the ones the message itself doesn't explain (asked_for_person and rephrased say what they read).
SIGNAL_WHY = {
    "handed_off": "the turn ended with Penny handing the chat to a person",
    "safety": "the turn ended in a safety hand-off, so the code skipped the model",
    "error": "the model couldn't be reached, so the turn ended in an error",
    "loop_limit": "the loop hit max_steps before Penny answered",
}


def score(traces: list[dict]) -> dict[str, dict]:
    """trace_id -> {"flags": {check: what went wrong}, "signals": [names], "signal_why": {name: why it fired}}.
    Only traces with a mark are listed.

    A flag is put on the turn where it first appears: each check runs on the conversation up to that turn."""
    out: dict[str, dict] = {}
    for convo in conversations(traces):
        before: dict[str, str | None] = {}
        for i, t in enumerate(convo["traces"]):
            now = code_checks.run_all({**convo, "traces": convo["traces"][:i + 1]})
            flags = {name: why for name, why in now.items() if why and not before.get(name)}
            before = now
            why: dict[str, str] = {}
            if m := ASKED_FOR_PERSON.search(t.get("input") or ""):
                why["asked_for_person"] = f"the customer wrote “{m.group(0)}”"
            if i and (r := rephrased_why(t.get("input") or "", convo["traces"][i - 1].get("input") or "")):
                why["rephrased"] = r
            for s in {"handed_off": ["handed_off"], "safety_handoff": ["safety"], "llm_error": ["error"],
                      "max_steps": ["loop_limit"]}.get(t.get("outcome"), []):
                why[s] = SIGNAL_WHY[s]
            if flags or why:
                out[t["trace_id"]] = {"flags": flags, "signals": list(why), "signal_why": why}
    return out
