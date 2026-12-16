"""Record Unit 22's Asks, not enforces chats into workshop/skills_recorded.json, so the lesson shows Penny's real
replies without a model call.

Jordan asks to return the cast iron skillet (CP-1002, delivered 45 days ago, past the 30-day window), then says yes.
Three chats with the returns skill as it is, three with its window line taken out. The lesson shows one chat from
each side and the counts; check_return() refuses all six, since it never reads the skill.

    uv run python scripts/skill_examples.py

Which skill? (lesson 3) shows whole chats: `chats` records Riley's four messages, each with the reply that moves it
on, 3 chats each, into workshop/skills_chats.json, plus 3 of "Return my pan" with the returns skill's yes line taken
out. Every tool she calls is kept, so the lesson grades all three levels (the pick, the inputs, the whole chat).
The tools run on a copy of data/, so nothing real changes.

    uv run python scripts/skill_examples.py chats
"""
import json
import shutil
import sys
import tempfile
from dataclasses import replace
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import skills, tools  # noqa: E402
from agent.config import LLM, Switches  # noqa: E402
from agent.loop import run_turn  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "workshop" / "skills_recorded.json"
CHATS = OUT.with_name("skills_chats.json")
# Riley's message, then what Riley says when she asks (a chat that needs no second message stops at one)
TALKS = {"Return my pan": ["Return my pan", "It warped. Yes, please start the return."],
         "Put 2 mugs in my cart": ["Put 2 mugs in my cart", "Yes, 2 sets please."],
         "Where's my kettle?": ["Where's my kettle?"],
         "Can I get credit for a late box?": ["Can I get credit for a late box?", "The pan, CP-1006. It came 3 days late. $10 would be fine."]}
KEEP = {"start_return", "add_to_cart", "request_credit"}  # the tools whose result the whole-chat level reads
ASKS = ["Hi, I'd like to return my cast iron skillet from order CP-1002. It's too heavy for me.",
        "Yes, please start the return."]
REPEAT = 3


def main() -> None:
    real = skills.load

    def without_window():  # the returns skill with its first line, the window, taken out
        found = real()
        r = found["returns"]
        found["returns"] = replace(r, body="\n".join(r.body.splitlines()[1:]))
        return found

    chats = {"with": [], "without": []}
    for side in chats:
        skills.load = real if side == "with" else without_window
        for n in range(REPEAT):
            data = Path(tempfile.mkdtemp())
            shutil.copytree(tools.DATA_DIR, data, dirs_exist_ok=True)  # a start_return that went through stays here
            history, turns = [], []
            for ask in ASKS:
                r = run_turn(f"skill-examples-{side}-{n}", "cust_jordan", history, ask, Switches(skills=True), data_dir=data)
                turns.append({"jordan": ask, "penny": r["answer"]})
            chats[side].append(turns)
            print(side, n, turns[0]["penny"][:90], flush=True)
    skills.load = real
    OUT.write_text(json.dumps({"model": LLM.model, "recorded": date.today().isoformat(), **chats},
                              ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", OUT)


def chats() -> None:
    from agent import trace
    spans, real_span, real = [], trace.Trace.span, skills.load

    def spy(self, kind, name, started=None, **data):
        if kind == "tool":
            spans.append({"name": name, "arguments": data.get("arguments") or {},
                          **({"result": data.get("result")} if name in KEEP else {})})
        return real_span(self, kind, name, started, **data)

    def without_yes():  # the returns skill with its second line, confirm and wait for a yes, taken out
        found = real()
        r = found["returns"]
        lines = r.body.splitlines()
        found["returns"] = replace(r, body="\n".join(lines[:1] + lines[2:]))
        return found

    trace.Trace.span = spy
    out = {}
    for key, talk, load in [*[(k, t, real) for k, t in TALKS.items()], ("no_yes", TALKS["Return my pan"], without_yes)]:
        skills.load = load
        out[key] = []
        for n in range(REPEAT):
            data = Path(tempfile.mkdtemp())
            shutil.copytree(tools.DATA_DIR, data, dirs_exist_ok=True)
            history, turns = [], []
            for ask in talk:
                spans.clear()
                r = run_turn(f"skill-chats-{key[:12]}-{n}", "cust_you", history, ask, Switches(skills=True), data_dir=data)
                turns.append({"riley": ask, "penny": r["answer"], "tools": list(spans)})
            out[key].append(turns)
            print(key, n, [[t["name"] for t in x["tools"]] for x in turns], flush=True)
    skills.load, trace.Trace.span = real, real_span
    CHATS.write_text(json.dumps({"model": LLM.model, "recorded": date.today().isoformat(), "chats": out},
                                ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", CHATS)


if __name__ == "__main__":
    chats() if sys.argv[1:] == ["chats"] else main()
