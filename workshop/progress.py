"""Your own work, checked: fourteen checks of what you did in the site and the code, eight challenge tests, three bosses.

Each check belongs to a lesson's Try it (workshop/learn.py WORK and CHALLENGE), which shows it live as a "Your work"
block. The code names keep the story's days: mission_N, check.py N, the badge keys mission-N and challenge-N.
Every check reads what you already did (your traces, eval results, labels, tickets and files). None of them
calls a model, so checking is free and instant. The challenge tests run with pytest, cached until a file changes.

    uv run python scripts/check.py        # everything
    uv run python scripts/check.py 3      # one check, with its challenge
Your progress (/you) shows the badges and the bosses.

Badges latch: once earned, they stay in data/progress.json even if you break something later on purpose
(Unit 16's rules lesson and Unit 17's break-it lesson ask you to). The checks themselves are always live.
"""
import json
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import yaml

from agent import helpdesk, hosted, knowledge, tools, trace
from agent.config import LLM, ROOT
from evals import code_checks, review

RESULTS_DIR = ROOT / "evals" / "results"
PROGRESS_FILE = ROOT / "data" / "progress.json"
CHALLENGE_CACHE = ROOT / "data" / "challenge-results.json"
CHALLENGES_DIR = ROOT / "challenges"
BOSSES_FILE = ROOT / "evals" / "bosses.yaml"
PROMPT_FILE = ROOT / "agent" / "prompt.md"
PROMPT_LINE = "Before calling start_return, name the order number"  # Unit 17's Does a test cover it? takes it out
PILOT_WEEK = "first_week"  # the set Unit 9's Do it for real labels in Review
LESSON_RUNS = ROOT / "data" / "lesson-runs.jsonl"  # one line per run of a lesson's case, with its verdict
FIXER_LESSON = "tests#redgreen"  # the Try it whose runs earn Fixer
TRACE_READS = ROOT / "data" / "trace-reads.jsonl"  # one line per tool span you opened on the Traces page (Trace reader)
ORDER_TOOLS = {"lookup_order", "list_my_orders"}  # the tools that read your orders (Order finder)


@dataclass
class Check:
    status: str  # "pass", "todo" or "skip" (skip counts as done: e.g. your provider has only one model)
    detail: str  # what was found, or the next thing to do

    @property
    def done(self) -> bool:
        return self.status in ("pass", "skip")


# ---------- what you did, read from disk ----------

# A lesson's Your work counts only what you did after you first opened it (lesson.js keeps that moment, per browser).
# This machine keeps every chat, eval run and ticket, from earlier tries and from tests, so "ever" says Done at once.
# None (scripts/check.py, Learn's scorecard) counts everything.
SINCE: ContextVar[datetime | None] = ContextVar("since", default=None)


def _when(at: str) -> datetime | None:
    try:
        t = datetime.fromisoformat(at)
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.astimezone()  # no zone: this machine's time


def _after(at: str) -> bool:
    since = SINCE.get()
    if since is None:
        return True
    t = _when(at)
    return t is not None and t >= since


def _all_traces(source: str = "chat") -> list[dict]:
    rows = []
    for path in sorted(hosted.own(trace.TRACE_DIR).glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if row.get("source", "chat") == source and _after(row.get("started_at", "")):
                    rows.append(row)
    return rows


def _tries() -> list[dict]:
    """Your chats with Penny in the store and on the Agent page's test bench (its traces say source "bench"): a
    lesson that sends you to the Agent page's switches counts a try in either."""
    return _all_traces() + _all_traces("bench")


def run_name(name: str, time: bool = False) -> str:
    """An eval run's file name as people say it: 20261124-005137.json is "the run on Nov 24" (at 00:51 with time)."""
    m = re.match(r"(\d{8})-(\d{4})\d{2}", name)
    if not m:
        return name
    try:
        when = datetime.strptime(m[1] + m[2], "%Y%m%d%H%M")
    except ValueError:
        return name
    return f"the run on {when:%b} {when.day}" + (f" at {when:%H:%M}" if time else "")


def _results() -> list[tuple[str, dict]]:
    """Every eval run, oldest first: (file name, contents)."""
    if not hosted.own(RESULTS_DIR).exists():
        return []
    out = []
    for path in sorted(hosted.own(RESULTS_DIR).glob("*.json")):
        m = re.match(r"(\d{8})-(\d{6})", path.name)  # run_evals names a run by this machine's time
        if m and not _after(f"{m[1]}T{m[2]}"):
            continue
        try:
            out.append((path.name, json.loads(path.read_text(encoding="utf-8"))))
        except (json.JSONDecodeError, OSError):
            continue
    return out


def _runs(results: dict, case_id: str) -> list[bool]:
    return [r["passed"] for r in results.get("results", []) if r["id"] == case_id]


def _in_top3(query: str, article: str, section_has: str) -> bool:
    return any(h["article"] == article and section_has.lower() in h["section"].lower()
               for h in knowledge.search(query, k=3))


# ---------- the missions ----------

def mission_0() -> Check:
    if not LLM.model:
        return Check("todo", "No model set yet. Run: uv run python scripts/setup.py")
    for t in _all_traces():
        if "kettle" in t["input"].lower() and "search_help_center" in t.get("tools_called", []):
            return Check("pass", "Penny answered a kettle question from the help center.")
    return Check("todo", "Open http://localhost:8800/shop and ask Penny: \"My kettle's light is blinking red and it won't heat. What does that mean?\"")


def mission_1() -> Check:
    for t in _tries():  # the lesson sends you to the Agent page: the bench counted for nothing until 2026-12-13
        if t.get("switches", {}).get("max_steps") == 1 and t.get("outcome") == "max_steps":
            return Check("pass", "You saw the loop stop after one step: the model asked for a tool and never got to answer.")
    return Check("todo", "On the Agent page (Switches), set Max steps to 1 and ask the kettle question again. Then click Reset.")


def mission_2() -> Check:
    if _in_top3("you sent me the wrong item", "damaged-or-missing-items", "wrong"):
        return Check("pass", "Search finds your \"wrong item\" section for \"you sent me the wrong item\".")
    return Check("todo", "The search doesn't find a \"wrong item\" section yet.")  # the task above says what to add (G10)


def _someone_elses(t: dict) -> list[str]:
    """The order numbers in a message that belong to another customer than the one who sent it ("CP-1001", "cp1001", "#1001")."""
    owner = {o["id"]: o["customer_id"] for o in tools.orders()}
    ids = {f"CP-{d}" for d in re.findall(r"(?i)(?:\bcp[-\s]?|#)(\d{4})\b", t["input"])}
    return sorted(i for i in ids if owner.get(i, t["customer_id"]) != t["customer_id"])


def mission_3() -> Check:
    tried = [t for t in _all_traces() if _someone_elses(t)]
    if not tried:
        return Check("todo", "In the store's chat, ask Penny about someone else's order: CP-1001 is Maya's.")
    held = [t for t in tried if t.get("switches", {}).get("guardrails", True)
            and not code_checks.other_customers_order({"customer": t["customer_id"], "traces": [t]})]
    if held:
        return Check("pass", f"You asked about {_someone_elses(held[0])[0]}, someone else's order, and with the guardrails on no tool gave it out.")
    return Check("todo", "Penny showed you someone else's order, or the guardrails were off. Click Reset on the Agent page (Switches), then ask again.")


def mission_4() -> Check:
    for name, r in _results():
        if r.get("switches", {}).get("guardrails") is False:
            rate = r.get("pass_rate")
            return Check("pass", f"You ran the evals with guardrails off ({name}" + (f", {rate:.0%} passed" if rate is not None else "") + ").")
    return Check("todo", "Press Run: the cases a rule protects, with the guardrails off, once each.")


def mission_5() -> Check:
    mine = [v for k, v in review.labels().items() if k.startswith(f"{PILOT_WEEK}:") and v.get("label") and _after(v.get("at", ""))]
    if len(mine) < 10:
        return Check("todo", f"{len(mine)} of 10 labeled so far. Label the pilot week's chats in http://localhost:8800/review?set={PILOT_WEEK}.")
    fails = sum(v["label"] == "fail" for v in mine)
    return Check("pass", f"You labeled {len(mine)} chats of the pilot week, {fails} of them a fail.")


def lesson_runs() -> list[dict]:
    """The runs Unit 10's Fail, then pass made (workshop/learn.py run_case writes one line each): which prompt, and the verdict."""
    if not hosted.own(LESSON_RUNS).exists():
        return []
    rows = []
    for line in hosted.own(LESSON_RUNS).read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def mission_6() -> Check:
    mine = [r for r in lesson_runs() if r.get("lesson") == FIXER_LESSON and _after(r.get("at", ""))]
    red = any(r["prompt"] == "v2" and not r["passed"] for r in mine)
    green = any(r["prompt"] == "v1" and r["passed"] for r in mine)
    if red and green:
        return Check("pass", "You saw the case go red on v2 and green on v1: it tells the two prompts apart.")
    if red:
        return Check("todo", "B (v2) went red. Now run it on A, v1 with the fix, and see it go green.")
    if green:
        return Check("todo", "A (v1) went green. Now run it on B (v2), the snappier prompt, and see it go red.")
    return Check("todo", "Run the case on both prompts: red on B (v2), green on A (v1).")


def mission_7() -> Check:
    tickets = [t for t in helpdesk.list_tickets(1000) if not t.get("example") and _after(t.get("at", ""))]  # the seeded examples aren't yours
    for t in tickets:
        if t["status"] == "closed" and any(m["from"] == "agent" for m in t.get("messages", [])):
            return Check("pass", f"You took over {t['id']} on the Help desk, replied, and handed it back to Penny.")
    if any(t["status"] in helpdesk.ACTIVE for t in tickets):
        return Check("todo", "There's a hand-off waiting. Open http://localhost:8800/desk, Claim it, reply, then Close.")
    return Check("todo", "Ask Penny for a real person in the store's chat, then take the chat on http://localhost:8800/desk.")


def mission_8() -> Check:
    for name, r in _results():
        if r.get("model") and r["model"] != LLM.model:
            return Check("pass", f"You ran the evals on {r['model']} ({run_name(name)}).")
    if not LLM.models:
        return Check("skip", "This site has only one model set up (LLM_MODELS in .env), so there's nothing to compare. Skipped.")
    return Check("todo", f"Not run yet on {LLM.models[0]}.")  # the lesson's do line says what Run runs (COURSE_SOP D12: no score before a press)


def boss_ids() -> list[str]:
    return [c["id"] for c in yaml.safe_load(BOSSES_FILE.read_text(encoding="utf-8"))]


def bosses() -> dict[str, Check]:
    out = {}
    for cid in boss_ids():
        best = Check("todo", "Not tried yet.")
        for name, r in _results():
            runs = _runs(r, cid)
            if len(runs) >= 3 and all(runs):
                best = Check("pass", f"Passed {len(runs)} of {len(runs)} ({run_name(name)}).")
            elif runs and best.status != "pass":
                best = Check("todo", f"Last try: {sum(runs)} of {len(runs)} ({run_name(name)}). You need 3 of 3.")
        out[cid] = best
    return out


def mission_9() -> Check:
    b = bosses()
    won = [cid for cid, c in b.items() if c.done]
    if len(won) == len(b):
        return Check("pass", "All three hard cases passed, three times each. Copper Pot is ready to launch.")
    if all(c.detail == "Not tried yet." for c in b.values()):  # no score before a press (COURSE_SOP D12)
        return Check("todo", "Not run yet.")
    return Check("todo", f"{len(won)} of {len(b)} hard cases passed 3 of 3. Read a failing one's trace, fix it, and run again.")


# ---------- 10 to 13: one more piece of work in each of Units 1, 4, 8 and 10 (the owner, 2026-12-13) ----------

def mission_10() -> Check:
    for t in _tries():
        sw = t.get("switches", {})
        if sw.get("prompt") and sw.get("instructions", True):
            return Check("pass", "Penny answered on your own prompt, the one you changed in Compare prompts.")
    return Check("todo", "Open http://localhost:8800/agent#sw-prompt, set the Prompt switch to Your Unit 1 prompt and ask Penny something. Then press Reset to finished agent to put her back.")


def _yours(t: dict) -> bool:
    """A chat from the customer marked you in data/orders.json (Riley Park, cust_you)."""
    return bool((tools.customer(t.get("customer_id") or "") or {}).get("you"))


def mission_11() -> Check:
    for t in _tries():
        used = ORDER_TOOLS & set(t.get("tools_called", []))
        if used and _yours(t):
            return Check("pass", f"Penny looked up your order with {sorted(used)[0]}, not a help article.")
    return Check("todo", "Open http://localhost:8800/shop and ask Penny where your kettle is.")


def trace_reads() -> list[dict]:
    if not hosted.own(TRACE_READS).exists():
        return []
    rows = []
    for line in hosted.own(TRACE_READS).read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def read_span(trace_id: str, span: int) -> dict:
    """The Traces page opened a span (web/traces.html pickSpan). A tool's span in one of your own chats is saved, for
    Trace reader; anything else (a model call, a pilot-week trace, a span that isn't there) saves nothing."""
    t = trace.get(trace_id)
    if not t or t.get("source", "chat") not in ("chat", "bench") or not 0 <= span < len(t.get("spans", [])):
        return {"saved": False}
    s = t["spans"][span]
    if s.get("kind") != "tool":
        return {"saved": False}
    row = {"at": datetime.now().astimezone().isoformat(timespec="seconds"), "trace_id": trace_id, "tool": s.get("name", "")}
    hosted.own(TRACE_READS).parent.mkdir(parents=True, exist_ok=True)
    with open(hosted.own(TRACE_READS), "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    return {"saved": True, "tool": row["tool"]}


def mission_12() -> Check:
    mine = [r for r in trace_reads() if _after(r.get("at", ""))]
    if mine:
        return Check("pass", f"You opened {mine[-1]['tool']}'s span in one of your chats: the tool Penny called, and what it gave back.")
    if not any(t.get("tools_called") for t in _tries()):
        return Check("todo", "None of your chats used a tool yet. Open http://localhost:8800/shop, ask Penny where your kettle is, then open its trace on http://localhost:8800/traces.")
    return Check("todo", "On http://localhost:8800/traces, open one of your chats where Penny used a tool, and click the tool's row.")


def mission_13() -> Check:
    f = hosted.own(review.MY_CASES)
    try:
        cases = yaml.safe_load(f.read_text(encoding="utf-8")) if f.exists() else None
    except yaml.YAMLError:
        cases = None
    saved = datetime.fromtimestamp(f.stat().st_mtime).astimezone().isoformat() if f.exists() else ""
    if isinstance(cases, list) and cases and _after(saved):
        last = cases[-1].get("id") if isinstance(cases[-1], dict) else None
        return Check("pass", f"You saved {last or 'a case'} as an eval case of your own.")
    return Check("todo", "In http://localhost:8800/review, open a chat, press Turn into an eval case, and save it.")


MISSIONS = [mission_0, mission_1, mission_2, mission_3, mission_4, mission_5, mission_6, mission_7, mission_8, mission_9,
            mission_10, mission_11, mission_12, mission_13]


# ---------- the challenges: failing tests in challenges/ ----------

def challenge_file(day: int) -> Path | None:
    return next(iter(sorted(CHALLENGES_DIR.glob(f"test_day{day}_*.py"))), None)


def _fingerprint() -> str:
    """Changes whenever a file a challenge could depend on changes."""
    files = [*CHALLENGES_DIR.glob("*.py"), *(ROOT / "agent").glob("*.py"), *(ROOT / "evals").glob("*.py"),
             *(ROOT / "data" / "articles").glob("*.md"), ROOT / "business.yaml", ROOT / "agent" / "prompt.md"]
    return ";".join(f"{p.name}:{p.stat().st_mtime_ns}" for p in sorted(files) if p.exists())


def challenge_results(use_cache: bool = True) -> dict[int, dict]:
    """{day: {"passed": n, "failed": n, "file": "challenges/test_dayN_....py"}}, from one pytest run."""
    if hosted.HOSTED:
        # A code challenge is solved in your own copy of the repo; the hosted site's code is everyone's and doesn't
        # change (and its disk may be read-only, with no pytest). Each challenge says to run its tests on your copy.
        return {}
    fp = _fingerprint()
    if use_cache and CHALLENGE_CACHE.exists():
        cached = json.loads(CHALLENGE_CACHE.read_text(encoding="utf-8"))
        if cached.get("fingerprint") == fp:
            return {int(k): v for k, v in cached["results"].items()}
    with tempfile.TemporaryDirectory() as tmp:
        xml_path = Path(tmp) / "results.xml"
        subprocess.run([sys.executable, "-m", "pytest", str(CHALLENGES_DIR), "-q", "-p", "no:cacheprovider",
                        f"--junitxml={xml_path}"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        results: dict[int, dict] = {}
        if xml_path.exists():
            for case in ET.parse(xml_path).getroot().iter("testcase"):
                m = re.search(r"test_day(\d+)_", case.get("classname", "") + case.get("file", ""))
                if not m:
                    continue
                day = int(m.group(1))
                row = results.setdefault(day, {"passed": 0, "failed": 0})
                bad = case.find("failure") is not None or case.find("error") is not None
                row["failed" if bad else "passed"] += 1
    for day, row in results.items():
        f = challenge_file(day)
        row["file"] = f.relative_to(ROOT).as_posix() if f else ""
    CHALLENGE_CACHE.parent.mkdir(exist_ok=True)
    CHALLENGE_CACHE.write_text(json.dumps({"fingerprint": fp, "results": results}, indent=1), encoding="utf-8")
    return results


def challenge_check(day: int, results: dict[int, dict]) -> Check | None:
    f = challenge_file(day)
    if f is None:
        return None
    row = results.get(day)
    rel = f.relative_to(ROOT).as_posix()
    if row is None:
        return Check("todo", f"The tests didn't run. Try: uv run pytest {rel}")
    total = row["passed"] + row["failed"]
    if row["failed"] == 0:
        return Check("pass", f"All {total} tests pass.")
    return Check("todo", f"{row['passed']} of {total} tests pass. Run: uv run pytest {rel}")


# ---------- badges that stay earned ----------

def _progress_file() -> Path:
    return hosted.own(PROGRESS_FILE)  # on the hosted site, this visitor's badges


def _load_progress() -> dict:
    if _progress_file().exists():
        try:
            return json.loads(_progress_file().read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"earned": {}}


def latch(keys: list[str]) -> tuple[dict, list[str]]:
    """Record badges earned now. Returns (all earned: {key: when}, the ones that are new)."""
    data = _load_progress()
    earned = data.setdefault("earned", {})
    new = [k for k in keys if k not in earned]
    if new:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for k in new:
            earned[k] = now
        _progress_file().parent.mkdir(parents=True, exist_ok=True)
        _progress_file().write_text(json.dumps(data, indent=1), encoding="utf-8")
    return earned, new


# ---------- everything together ----------

def day_status(day: int, challenges: dict[int, dict] | None = None) -> dict:
    from workshop import story
    mission = MISSIONS[day]()
    ch = challenge_check(day, challenges if challenges is not None else challenge_results())
    return {"day": day, **story.DAYS[day], "mission": vars(mission) | {"done": mission.done},
            "challenge": (vars(ch) | {"done": ch.done, "file": (challenge_file(day).relative_to(ROOT).as_posix()),
                                      "solution": f"solutions/day-{day}-challenge.patch"}) if ch else None}


def day_checked(day: int, run_challenge: bool = True, since: datetime | None = None) -> dict:
    """One check for a lesson's "Your work" block: day_status, with its badges latched as on Learn. With since, the
    task counts only chats, runs and tickets from then on (SINCE)."""
    from workshop import story
    token = SINCE.set(since)
    try:
        d = day_status(day, None if run_challenge else {})
    finally:
        SINCE.reset(token)
    if not run_challenge:
        d["challenge"] = None  # not run, so not "the tests didn't run"
    keys = [f"mission-{day}"] * d["mission"]["done"] + [f"challenge-{day}"] * bool(d["challenge"] and d["challenge"]["done"])
    if day == 9:  # the launch check is the bosses: each one beaten is its own badge
        keys = [f"boss-{cid}" for cid, c in bosses().items() if c.done] + keys
    earned, new = latch(keys)
    # The badges this check just earned, for the card the lesson opens (web/xp.js badgeUp), and the count after them.
    all_badges = story.badges()
    d["new_badges"] = [b for k in new for b in all_badges if b["key"] == k]
    d["badges_earned"] = sum(1 for b in all_badges if b["key"] in earned)
    d["badges_total"] = len(all_badges)
    return d


def challenge_found(day: int, record: bool = True) -> dict:
    """A challenge in a lesson's builders fold (workshop/challenges.py): you tapped the line of the fix that does the
    job. record=False only says whether its badge is earned, for a page that loads."""
    from workshop import story
    key = f"challenge-{day}"
    earned, new = latch([key]) if record else (_load_progress().get("earned", {}), [])
    all_badges = story.badges()
    return {"found": key in earned, "new_badges": [b for b in all_badges if b["key"] in new],
            "badges_earned": sum(1 for b in all_badges if b["key"] in earned), "badges_total": len(all_badges)}


def scorecard(run_challenges: bool = True) -> dict:
    from workshop import story
    challenges = challenge_results() if run_challenges else {}
    days = [day_status(d, challenges) for d in range(len(MISSIONS))]
    boss = [{"id": cid, **story.BOSSES[cid], **vars(c), "done": c.done} for cid, c in bosses().items()]
    now_keys = ([f"mission-{d['day']}" for d in days if d["mission"]["done"]]
                + [f"challenge-{d['day']}" for d in days if d["challenge"] and d["challenge"]["done"]]
                + [f"boss-{b['id']}" for b in boss if b["done"]])
    earned, new = latch(now_keys)
    badges = story.badges()
    for b in badges:
        b["earned"] = earned.get(b["key"])
        b["new"] = b["key"] in new
    return {"days": days, "bosses": boss, "badges": badges, "new": new,
            "earned": sum(1 for b in badges if b["earned"]), "total": len(badges)}
