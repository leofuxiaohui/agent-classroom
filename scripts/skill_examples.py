"""Record Unit 22's Asks, not enforces chats into workshop/skills_recorded.json, so the lesson shows Penny's real
replies without a model call.

Jordan asks to return the cast iron skillet (CP-1002, delivered 45 days ago, past the 30-day window), then says yes.
Three chats with the returns skill as it is, three with its window line taken out. The lesson shows one chat from
each side and the counts; check_return() refuses all six, since it never reads the skill.

    uv run python scripts/skill_examples.py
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


if __name__ == "__main__":
    main()
