"""Go-live check: the part of GO_LIVE.md a machine can check. No model calls.

    uv run python scripts/go_live.py

It runs the tests, checks your store's files, reads your eval report and the challenges, and looks for
your key in git. Every FAIL blocks a launch. A WARN is a risk you should decide on, on purpose.
When nothing FAILs, do the person checks in GO_LIVE.md: a machine can't do those for you.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent import business  # noqa: E402
from agent.config import LLM, STORE  # noqa: E402

_color = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
LABELS = {"ok": ("  OK  ", "32"), "warn": (" WARN ", "33"), "fail": (" FAIL ", "31")}
counts = {"ok": 0, "warn": 0, "fail": 0}

# The challenges that matter in production, and what goes wrong without each one.
HARDENING = {
    1: "Repeat calls: the same tool call can run twice in a turn, and you pay for both",
    3: "Order numbers: a customer who types \"1004\" or \"#1004\" is told the order doesn't exist",
    5: "Urgent promises: a reply can say \"urgent\" while the ticket isn't flagged, and no eval notices",
    7: "Support hours: a hand-off at 3 a.m. promises a person who isn't there",
    8: "Fallback model: one model outage ends every chat with an apology",
}


def show(status: str, name: str, detail: str = "", fix: str = "") -> None:
    counts[status] += 1
    label, color = LABELS[status]
    label = f"\033[{color};1m{label}\033[0m" if _color else label
    print(f"[{label}] {name}" + (f": {detail}" if detail else ""))
    for line in fix.splitlines():
        print(f"         {line}")


def run(*args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "NO_COLOR": "1"}
    return subprocess.run([sys.executable, *args], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)


def check_tests() -> None:
    r = run("-m", "pytest", "tests", "-q", "-p", "no:cacheprovider")
    summary = (r.stdout.strip().splitlines() or ["no output"])[-1]
    if r.returncode == 0:
        show("ok", "Tests", summary + (" (a skip is a challenge you solved: its answer's patch no longer applies)"
                                       if "skipped" in summary else ""))
    else:
        show("fail", "Tests", summary, fix="Something in the agent's code is broken. See it: uv run pytest -q")


def check_store_files() -> None:
    r = run("scripts/check_store.py")
    fails = [ln.split("] ", 1)[1] for ln in r.stdout.splitlines() if ln.startswith("[ FAIL ]")]
    warns = [ln.split("] ", 1)[1] for ln in r.stdout.splitlines()
             if ln.startswith("[ WARN ]") and "] Final sale" not in ln]  # "Rules in code" below covers it
    if r.returncode != 0 or fails:
        show("fail", "Store files", f"{len(fails)} FAIL in check_store", fix="\n".join(fails[:5]) + "\nSee: uv run python scripts/check_store.py")
    elif warns:
        show("warn", "Store files", f"{len(warns)} WARN in check_store", fix="\n".join(warns[:5]))
    else:
        show("ok", "Store files", "check_store is all OK")


def check_challenges() -> None:
    from workshop import progress, story
    results = progress.challenge_results(use_cache=False)
    done = lambda day: day in results and results[day]["failed"] == 0  # noqa: E731
    if done(4):
        show("ok", "Rules in code", "final sale is enforced by the code (the Final sale challenge)")
    else:
        show("fail", "Rules in code", "the code would start a return for a final-sale item",
             fix="Do the Final sale challenge (Unit 16), or: git apply solutions/day-4-challenge.patch")
    missing = [f"{story.DAYS[d]['challenge_badge']}. {why}\n  answer: git apply solutions/day-{d}-challenge.patch" for d, why in HARDENING.items() if not done(d)]
    if missing:
        show("warn", "Hardening", f"{len(missing)} of {len(HARDENING)} production challenges not done:",
             fix="\n".join(missing) + "\nEach one is a small coding challenge in Units 16 and 17 (WORKSHOP.md). Do it (or ask a developer to),"
                 " apply its answer (the command under it, a few seconds each), or decide you accept the risk.")
    else:
        show("ok", "Hardening", f"all {len(HARDENING)} production challenges done (Days {', '.join(map(str, HARDENING))})")
    if done(8) and not LLM.fallback_model:
        show("warn", "Fallback model", "the code can fall back, but LLM_FALLBACK_MODEL is blank in .env")


def check_evals() -> None:
    from evals import report
    rep = report.report()
    redo = [r for r in rep["rows"] if r.status != "PASS"]
    if not rep["total"]:
        show("fail", "Evals", "no cases", fix="Write some: uv run python scripts/new_case.py --starter")
    elif redo:
        by = {}
        for r in redo:
            by.setdefault(r.status, []).append(r.id)
        show("fail", "Evals", report.score_line(rep),
             fix="\n".join(f"{status}: {', '.join(ids[:6])}{' ...' if len(ids) > 6 else ''}" for status, ids in by.items())
             + "\nDetails and the command to rerun them: uv run python evals/report.py")
    else:
        show("ok", "Evals", report.score_line(rep) + f", about {rep['tokens_per_run']:,} tokens a conversation")
        if not rep["cache_off"]:
            show("warn", "Eval repeats", "some runs had the reply cache on, so a repeat may be a copy",
                 fix="Set LLM_NO_CACHE=1 in .env (if your API caches), then: uv run python evals/run_evals.py --repeat 3")


def check_team_password() -> None:
    """Only for your own store: Copper Pot stays a demo. agent/team.py closes every page but the shop and the chat."""
    if not STORE.name:
        return
    password = os.environ.get("TEAM_PASSWORD", "").strip()
    if not password:
        show("fail", "Team password", "not set, so anyone who finds your site can open the CRM and answer tickets",
             fix="Set TEAM_PASSWORD in .env: four random words (MAKE_IT_YOURS.md, Step 4)")
    elif len(password) < 12:
        show("warn", "Team password", "it's short. Use four random words, 12 letters or more")
    else:
        show("ok", "Team password", "strangers reach only the shop, the help articles and the chat, as a guest")


def check_secrets() -> None:
    tracked = subprocess.run(["git", "ls-files", ".env", "*.env"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if tracked.returncode != 0:
        show("warn", "Secrets", "not a git repo, so I can't check what you'd commit")
        return
    if tracked.stdout.strip():
        show("fail", "Secrets", f"{tracked.stdout.split()[0]} is in git, with your key in it",
             fix="git rm --cached .env, commit, then make a new key (the old one is in your history)")
        return
    key = LLM.api_key
    leaked = []
    if len(key) >= 12:
        grep = subprocess.run(["git", "grep", "-l", "-F", key], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        leaked = grep.stdout.split()
    if leaked:
        show("fail", "Secrets", "your key is in a tracked file: " + ", ".join(leaked[:3]), fix="Remove it, then make a new key.")
    else:
        show("ok", "Secrets", ".env isn't in git, and your key isn't in any tracked file")


def main() -> int:
    name = business.get("name")
    print(f"Go-live check for {name}" + (f" (STORE={STORE.name})" if STORE.name else "") + ". This takes about a minute.\n")
    check_tests()
    check_store_files()
    check_team_password()
    check_challenges()
    check_evals()
    check_secrets()
    print()
    if counts["fail"]:
        print(f"Not ready: {counts['fail']} FAIL. Fix them top to bottom, then run this again.")
        return 1
    print("The machine checks pass" + (f", with {counts['warn']} WARN to decide on" if counts["warn"] else "") + ".")
    print("Now the part only a person can do: the checklist in GO_LIVE.md (Part 2).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
