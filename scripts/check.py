"""Check your work: every piece a lesson asks you to do, and its optional challenge.

    uv run python scripts/check.py        # every check, plus the bosses
    uv run python scripts/check.py 3      # just check 3 (the number a lesson's "Your work" box shows)

It reads what you already did (traces, eval results, labels, tickets, files) and runs the challenge tests.
It never calls a model, so it's free. Your badges are on Your progress too: http://localhost:8800/you
Exit code: 0 if everything you asked about is done, 1 if not.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to a code page without "·" or "→"

from workshop import learn, progress, story  # noqa: E402

_color = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
LABELS = {"pass": ("  PASS  ", "32"), "todo": ("  TODO  ", "33"), "skip": ("  SKIP  ", "36")}


def label(status: str) -> str:
    text, color = LABELS[status]
    return f"\033[{color};1m{text}\033[0m" if _color else text


def bold(text: str) -> str:
    return f"\033[1m{text}\033[0m" if _color else text


UNIT_NO = {k: i for i, k in enumerate(["plan", *[k for k, _ in learn.LESSONS], "agent",
                                        *[k for k, _ in learn.AFTER_LAUNCH + learn.LAUNCH + learn.GROW]])}
NAMES = dict(learn.UNITS)


def where(unit_lesson: tuple[str, str]) -> str:
    """The lesson that asks for a piece of work: "Unit 16 · Fix it in code, /learn/fix#page"."""
    unit, lesson = unit_lesson
    return f"Unit {UNIT_NO[unit]} · {NAMES[unit]}, /learn/{unit}#{lesson}"


def show_day(d: dict) -> bool:
    print(bold(f"{d['day']} · {d['title']}") + f"  ({where(learn.WORK[d['day']])})")
    m = d["mission"]
    print(f"  [{label(m['status'])}] Your work: {m['detail']}")
    done = m["done"]
    ch = d["challenge"]
    if ch:
        print(f"  [{label(ch['status'])}] Challenge, optional: {d['challenge_text']} {ch['detail']}")
        if learn.CHALLENGE.get(d["day"], learn.WORK[d["day"]]) != learn.WORK[d["day"]]:
            print(f"             It's in {where(learn.CHALLENGE[d['day']])}")
        if not ch["done"]:
            print(f"             Stuck? git apply {ch['solution']}")
    print()
    return done


def show_bosses(card: dict) -> bool:
    print(bold(f"Hard cases ({where(learn.WORK[9])})"))
    for b in card["bosses"]:
        print(f"  [{label(b['status'])}] {b['name']}: {b['pitch']}")
        if not b["done"]:
            print(f"             {b['detail']} What it needs: {b['needs']}.")
    print()
    return all(b["done"] for b in card["bosses"])


def show_new(card: dict, keys: set[str] | None = None) -> None:
    new = [b for b in card["badges"] if b["new"] and (keys is None or b["key"] in keys)]
    for b in new:
        print(f"  ★ New badge: {b['name']}")
    if new:
        print()


def main(argv: list[str]) -> int:
    if argv and (argv[0] in ("-h", "--help") or not argv[0].isdigit() or int(argv[0]) not in story.DAYS):
        print(__doc__.strip())
        return 0 if argv[0] in ("-h", "--help") else 2
    from agent.config import STORE
    if STORE.name:
        print(f"Note: STORE={STORE.name} in .env. These checks are about Copper Pot. For your store, run:\n"
              "  uv run python scripts/check_store.py\n")
    print("Checking (the challenge tests take a few seconds the first time)...\n")
    card = progress.scorecard()
    if argv:
        day = int(argv[0])
        d = card["days"][day]
        ok = show_day(d)
        if day == 9:
            show_bosses(card)
        show_new(card, {f"mission-{day}", f"challenge-{day}"} | ({f"boss-{b['id']}" for b in card["bosses"]} if day == 9 else set()))
        ch = d["challenge"]
        if not ok:
            print("Not yet. Do the TODO above, then run this again.")
        elif ch and not ch["done"]:
            print("Done! The challenge is optional: do it now, or come back to it.")
        else:
            print("Done!")
        return 0 if ok else 1
    missions = [show_day(d) for d in card["days"]]
    show_bosses(card)
    show_new(card)
    days_done = sum(missions)
    print(bold(f"{days_done} of {len(missions)} checks done · {card['earned']} of {card['total']} badges"))
    from evals import report
    print(f"Eval score: {report.score_line()} (details: uv run python evals/report.py)")
    nxt = next((d for d, ok in zip(card["days"], missions) if not ok), None)
    if nxt:
        print(f"Next: {nxt['title']}, in {where(learn.WORK[nxt['day']])}. Run: uv run python scripts/check.py {nxt['day']}")
    else:
        print("Every check done. Copper Pot is ready to launch!")
    return 0 if nxt is None else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
