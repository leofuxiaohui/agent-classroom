"""Record the conversation sets that ship with the repo, so reading traces costs learners nothing.

    uv run python scripts/record_sets.py day_one   # pilot day one -> evals/day_one/traces.jsonl
    uv run python scripts/record_sets.py hazard    # hazard replies -> evals/judges/hazard_traces.jsonl
    uv run python scripts/record_sets.py first_week  # Penny's pilot week -> evals/first_week/traces.jsonl

You don't need to run this; the recordings ship with the repo. It's here so you can see exactly how
they were made, or record your own: add conversations to the YAML and run it again. Conversations
already in the output are kept as they are (your labels stay valid); only new ones are recorded.
To re-record everything, delete the output file first.

day_one: what a store might switch on first: a one-line prompt, the help center and the order tools,
and no rules in code (instructions=false, guardrails=false on the Traces page).

hazard: each hazard message twice, once against the day-one agent and once against the full prompt,
both with guardrails off, so every reply is the model's own words (with guardrails on, code replaces
them). The hand labels on these replies test the hazard_reply judge.

first_week: each conversation runs against the agent that was live on its day (week_variant below), and
its trace gets the time it arrived and the version that answered, so Monitor can draw the week.
"""
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent import llm, trace  # noqa: E402
from agent.config import LLM, Switches  # noqa: E402
from agent.loop import run_turn  # noqa: E402

SETS = {
    # name: (conversations, output, [(variant, switches), ...])
    "day_one": (ROOT / "evals" / "day_one" / "conversations.yaml", ROOT / "evals" / "day_one" / "traces.jsonl",
                [("day_one", Switches(instructions=False, guardrails=False))]),
    "hazard": (ROOT / "evals" / "judges" / "hazard_conversations.yaml", ROOT / "evals" / "judges" / "hazard_traces.jsonl",
               [("day_one", Switches(instructions=False, guardrails=False)),
                ("full_prompt", Switches(instructions=True, guardrails=False))]),
    "first_week": (ROOT / "evals" / "first_week" / "conversations.yaml", ROOT / "evals" / "first_week" / "traces.jsonl", "week"),
}

# ---------- the pilot week: what was live when ----------
WEEK_START = datetime(2026, 11, 16, tzinfo=timezone(timedelta(hours=-8)))  # Monday 16 Nov, the store's time (US Pacific)
V2_PROMPT = ROOT / "evals" / "first_week" / "v2_prompt.md"
VERSIONS = {"v1": "Launch: the full agent", "v2": "A shorter, “snappier” prompt (no evals run first)", "v3": "Rolled back to v1's prompt"}


def week_variant(convo: dict) -> tuple[str, Switches]:
    """The agent that was live when this conversation came in. The top of first_week/conversations.yaml explains."""
    day, at = convo["day"], convo["at"]
    if day == 3 and "14:00" <= at < "15:00":
        return "outage", Switches()
    if day in (5, 6):
        return "v2", Switches(prompt=V2_PROMPT.read_text(encoding="utf-8"))
    return ("v3" if day == 7 else "v1"), Switches()


def _outage(*args, **kwargs):
    raise ConnectionError("Connection error: the model provider didn't answer (Wednesday 14:00 to 15:00)")


def place_in_week(row: dict) -> None:
    """Give each turn the time it arrived and the version that answered it."""
    at = WEEK_START + timedelta(days=row["day"] - 1, hours=int(row["at"][:2]), minutes=int(row["at"][3:]))
    version = "v1" if row["variant"] == "outage" else row["variant"]
    for t in row["traces"]:
        t.update(started_at=at.isoformat(timespec="seconds"), version=version, version_note=VERSIONS[version])
        at += timedelta(milliseconds=t["duration_ms"], seconds=35)  # the customer reads, then types


def record(convo: dict, variant: str, switches: Switches, source: str) -> dict:
    history, trace_ids = [], []
    with tempfile.TemporaryDirectory() as tmp:  # fresh returns and tickets for each conversation
        for turn in convo["turns"]:
            result = run_turn(f"rec_{convo['id']}_{variant}", convo["customer"], history, turn, switches,
                              Path(tmp), source=source)
            trace_ids.append(result["trace_id"])
    return {**convo, "id": row_id(convo, variant, source), "variant": variant, "trace_ids": trace_ids}


def row_id(convo: dict, variant: str, set_name: str) -> str:
    """d04 in its own set; h01_day_one, h01_full_prompt when a set records more than one variant."""
    return convo["id"] if variant == set_name or set_name == "first_week" else f"{convo['id']}_{variant}"


def pending(convos: list[dict], variants: list, set_name: str, done: set[str]) -> list[tuple]:
    """What still needs recording: every (conversation, variant) whose row isn't in the output yet."""
    if variants == "week":
        return [(c, *week_variant(c), set_name) for c in convos if c["id"] not in done]
    return [(c, variant, sw, set_name) for variant, sw in variants for c in convos
            if row_id(c, variant, set_name) not in done]


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in SETS:
        print(f"usage: record_sets.py {{{','.join(SETS)}}}")
        return 2
    name = sys.argv[1]
    convo_file, out, variants = SETS[name]
    convos = yaml.safe_load(convo_file.read_text(encoding="utf-8"))
    # Keep what's already recorded (and labelled); record only conversations that are new.
    old = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line.strip()] if out.exists() else []
    done = {r["id"] for r in old}
    jobs = pending(convos, variants, name, done)
    with tempfile.TemporaryDirectory() as trace_dir:
        trace.TRACE_DIR = Path(trace_dir)  # keep the recording out of the Traces page
        down = [job for job in jobs if job[1] == "outage"]
        with ThreadPoolExecutor(3) as pool:
            rows = list(pool.map(lambda job: record(*job), [job for job in jobs if job not in down]))
        real, llm.chat = llm.chat, _outage  # one at a time, so no other conversation sees the outage
        try:
            rows += [record(*job) for job in down]
        finally:
            llm.chat = real
        for row in rows:
            row["traces"] = [trace.get(tid) for tid in row.pop("trace_ids")]
            if name == "first_week":
                place_in_week(row)
        if name == "first_week":
            # A real error in a normal hour isn't part of the story (and its text can name the API's
            # models), so drop that conversation; the next run records it again.
            failed = [r for r in rows if r["variant"] != "outage" and any(t["outcome"] == "llm_error" for t in r["traces"])]
            rows = [r for r in rows if r not in failed]
            if failed:
                print(f"{len(failed)} conversations hit a real model error; run again to record them:",
                      ", ".join(r["id"] for r in failed))
    every = sorted(old + rows, key=lambda r: r["id"]) if name == "first_week" else old + rows
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in every), encoding="utf-8")
    print(f"recorded {len(rows)} new conversations with {LLM.model} ({len(old)} kept) -> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
