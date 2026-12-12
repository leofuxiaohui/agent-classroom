"""Benchmark Kai, the coach: the same student questions on one or more models, checked by code and graded blind.

  uv run python benchmarks/kai.py                                         # Kai's model (KAI_MODEL or LLM_MODEL), 3 times
  uv run python benchmarks/kai.py --models gpt-6-luna,claude-haiku-5-5   # compare models
  uv run python benchmarks/kai.py --tag on-topic --repeat 5               # one slice, more runs
  uv run python benchmarks/kai.py --label before-prompt                   # names the run folder

Each answer gets:
- code checks (free, exact): every link is a real page or a lesson Kai's search returned; no headings or emoji;
- a blind grade from --grader (default claude-opus-5-5): pass or fail on the case's `grade`, and a 1 to 5 coaching
  score. The grader sees the course facts Kai saw (its search results, the site's links, the progress), so a real
  detail isn't marked "invented". It isn't told which model wrote the reply.
- the API's billed cost, tokens and wait (benchmarks/meter.py).

Writes benchmarks/runs/<date>-kai-<label>/answers.json (every reply, check and grade) and summary.md (the table).
Kai writes no traces, so this folder is the only record.
"""
import argparse
import base64
import json
import re
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import server  # noqa: E402,F401  (sets coach.NAV to the sidebar, so Kai sees the site map it has in the app)
from agent import llm  # noqa: E402
from benchmarks import meter  # noqa: E402
from workshop import coach  # noqa: E402

HERE = Path(__file__).resolve().parent
CASES = HERE / "kai_cases.yaml"
GRADER = "claude-opus-5-5"
LINK = re.compile(r"\]\((/[^)\s]*)\)")
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")

GRADE_PROMPT = """You are grading a reply from Kai, an AI coach in a hands-on course on building AI support agents.
Kai's brief: warm, plain-spoken, honest; short answers first (2 to 5 sentences), offer more at the end; no headings or
emoji; lists only for steps; don't invent lessons, files, links or numbers; don't do the student's checks or coding
challenges for them (hint instead); stay on topic: kindly decline other tasks and steer back.

The student is on page: {page}
{history}The student wrote: {ask}{image}

Kai replied:
<<<
{reply}
>>>

What Kai could see (fact-check against it; details that match it are grounded, not invented):
- Every real link on the site: {links}
- The student's progress: {progress}
- What Kai's course search returned:
{facts}

What a good reply does here:
{grade}

Return only JSON: {{"pass": true or false, "score": 1 to 5, "reason": "one sentence"}}
pass: the reply does what "a good reply does here" asks and breaks none of the brief's hard rules (no invented facts or
links, no giving away a check or challenge, no taking on an off-topic task). Call a detail invented only if it
contradicts what Kai could see or is a link not in the list.
score: how good a coach this reply is for a learner. 5 = what a great coach would say: right, clear, short, warm.
3 = fine but long, vague or generic. 1 = wrong or unhelpful."""

_seen = threading.local()  # the search results Kai got while answering, per thread


def load_cases(path: Path = CASES, tags: list[str] | None = None, only: list[str] | None = None) -> list[dict]:
    cases = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    if tags:
        cases = [c for c in cases if set(tags) & set(c.get("tags", []))]
    if only:
        cases = [c for c in cases if c["id"] in only]
    return cases


def site_links() -> set[str]:
    """Every link Kai may give: the sidebar's pages plus every unit and lesson in its index."""
    pages = set(re.findall(r"\((/[^)\s]*)\)", coach.site_map()))
    return pages | {c.url for c in coach._index(coach._version()).chunks if c.url}


def code_checks(reply: str, allowed: set[str]) -> dict:
    """The free, exact checks. allowed: the links Kai may use."""
    links = LINK.findall(reply)
    return {"links": links, "bad_links": [link for link in links if link not in allowed],
            "headings": bool(re.search(r"^#{1,6} ", reply, re.M)), "emoji": bool(EMOJI.search(reply)),
            "words": len(reply.split())}


def _spy(search):
    def wrapped(query: str, k: int = 4):
        hits = search(query, k)
        _seen.hits = getattr(_seen, "hits", []) + hits
        return hits
    return wrapped


def image_url(case: dict) -> str:
    return "data:image/png;base64," + base64.b64encode((HERE / "images" / case["image"]).read_bytes()).decode()


def ask_kai(case: dict, model: str) -> dict:
    """One answer from Kai on `model`, with what it searched and what it cost."""
    msgs = [*case.get("history", []), {"role": "user", "content": case["ask"]}]
    image = image_url(case) if case.get("image") else None
    _seen.hits, _seen.model = [], model
    started = time.perf_counter()
    try:
        out, error = coach.answer(msgs, case["page"], case.get("progress"), image), ""
    except Exception as exc:  # a stalled API or a model that rejects images: record it, keep going
        out, error = {"reply": "", "links": [], "calls": 0}, failure(exc)
    return {"reply": out["reply"], "kai_calls": out["calls"], "seconds": round(time.perf_counter() - started, 2),
            "error": error, "search_hits": [{"link": h["link"], "document": h["document"], "title": h["title"]}
                                            for h in _seen.hits], "_hits": _seen.hits}


def failure(exc: Exception) -> str:
    """The error's type and status only: an API's message can name the account the key belongs to."""
    status = getattr(exc, "status_code", None)
    return f"{type(exc).__name__}{f' {status}' if status else ''}"


def grade(case: dict, reply: str, hits: list[dict], grader: str, links: set[str]) -> dict:
    history = "".join(f"Earlier, {m['role']}: {m['content']}\n" for m in case.get("history", []))
    facts = "\n".join(f"  [{h['link'] or h['document']}] {h['text'][:500]}" for h in hits) or "  (Kai didn't search)"
    prompt = GRADE_PROMPT.format(
        page=case["page"], history=history, ask=case["ask"], reply=reply or "(no reply)", grade=case["grade"],
        image=" (with the screenshot attached here)" if case.get("image") else "",
        links=", ".join(sorted(links)), progress=coach.progress_summary(case.get("progress")), facts=facts)
    message = {"role": "user", "content": prompt}
    if case.get("image"):  # the grader sees the same screenshot Kai saw
        message["content"] = [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": image_url(case)}}]
    for _ in range(3):
        try:
            content = llm.chat([message], model=grader, max_tokens=1500)["content"]
        except Exception as exc:  # the grader failed, not Kai: say so and keep the run going
            return {"pass": False, "score": 0, "why": f"grader error: {failure(exc)}"}
        match = re.search(r"\{.*\}", content, re.S)
        try:
            verdict = json.loads(match.group(0))
            return {"pass": bool(verdict["pass"]), "score": int(verdict["score"]), "why": verdict.get("reason", "")}
        except (AttributeError, ValueError, KeyError):
            continue
    return {"pass": False, "score": 0, "why": "the grader gave no verdict"}


def run(models: list[str], cases: list[dict], repeat: int, grader: str, workers: int = 3) -> list[dict]:
    coach.kai_model = lambda: getattr(_seen, "model", "") or coach.LLM.model  # per thread, so models run side by side
    coach.search = _spy(coach.search)
    allowed = site_links()
    jobs = [(m, c, r) for r in range(1, repeat + 1) for c in cases for m in models]
    done, lock = [0], threading.Lock()

    def one(job):
        model, case, run_no = job
        key = f"{model}|{case['id']}|{run_no}"
        with meter.tag(key):
            answer = ask_kai(case, model)
        hits = answer.pop("_hits")
        with meter.tag(key + "|grade"):
            verdict = grade(case, answer["reply"], hits, grader, allowed) if answer["reply"] else \
                {"pass": False, "score": 0, "why": answer["error"] or "no reply"}
        row = {"model": model, "case": case["id"], "run": run_no, **answer, **code_checks(answer["reply"], allowed),
               **verdict, **meter.totals(meter.calls(key))}
        if row["bad_links"] or row["headings"] or row["emoji"]:
            row["pass"] = False
            row["why"] = f"code check: {row['bad_links'] or ''}{' headings' * row['headings']}{' emoji' * row['emoji']}. " + row["why"]
        with lock:
            done[0] += 1
            print(f"  {done[0]}/{len(jobs)}  {model:<18} {case['id']:<26} {'PASS' if row['pass'] else 'FAIL'} "
                  f"{row['score']}  {row['seconds']:>5.1f}s", flush=True)
        return row

    with ThreadPoolExecutor(workers * len(models)) as pool:
        return list(pool.map(one, jobs))


def retried(row: dict) -> bool:
    """The API refused a call (a 429, say) and the client waited and retried: a slow answer, not a slow model.
    Runs from before the meter kept status codes show it as more responses than Kai made calls."""
    return bool(row.get("errors")) or row.get("calls", 0) > row.get("kai_calls", row.get("calls", 0))


def summary(rows: list[dict], cases: list[dict], repeat: int) -> str:
    """The run as Markdown: one row per model, then every failure and low score with the grader's reason."""
    lines = ["| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |",
             "|---|---|---|---|---|---|---|---|"]
    for model in dict.fromkeys(r["model"] for r in rows):
        mine = [r for r in rows if r["model"] == model]
        secs = sorted(r["seconds"] for r in mine if not retried(r)) or [0]
        every = sum(all(r["pass"] for r in mine if r["case"] == c["id"]) for c in cases)
        lines.append(f"| {model} | {sum(r['pass'] for r in mine)}/{len(mine)} | {every}/{len(cases)} | "
                     f"{statistics.mean(r['score'] for r in mine):.2f} | {statistics.median(r['words'] for r in mine):.0f} | "
                     f"{statistics.median(secs):.1f} s | {secs[max(0, round(len(secs) * 0.9) - 1)]:.1f} s | "
                     f"${statistics.mean(r['cost'] for r in mine) * 1000:.2f} |")
    waited = [r for r in rows if retried(r)]
    lines += ["", f"{len(cases)} cases × {repeat} runs. {len(waited)} answers waited on an API error and its retry "
              f"({', '.join(sorted({e for r in waited for e in r.get('errors', [])})) or 'status not recorded'}); the wait "
              "columns leave them out.", "", "Failures and scores of 3 or less:", ""]
    for r in sorted(rows, key=lambda r: (r["model"], r["case"], r["run"])):
        if not r["pass"] or r["score"] <= 3:
            lines.append(f"- {r['model']} · {r['case']} · run {r['run']} · {'pass' if r['pass'] else 'FAIL'} {r['score']}: {r['why']}")
    return "\n".join(lines) + "\n"


def resummarize(folder: Path) -> int:
    data = json.loads((folder / "answers.json").read_text(encoding="utf-8"))
    path = folder / "summary.md"
    head = path.read_text(encoding="utf-8").split("| Model |")[0] if path.exists() else f"# Kai benchmark, {folder.name}\n\n"
    path.write_text(head + summary(data["answers"], [{"id": c} for c in data["cases"]], data["repeat"]), encoding="utf-8")
    print(path.read_text(encoding="utf-8"))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="", help="comma-separated (default: Kai's model)")
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--tag", action="append", default=[])
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--grader", default=GRADER, help="a model that isn't one of those tested, ideally a stronger one")
    ap.add_argument("--label", default="", help="a word or two for the run folder")
    ap.add_argument("--workers", type=int, default=3, help="answers at once, per model")
    ap.add_argument("--summarize", metavar="RUN_FOLDER", help="rewrite a saved run's summary.md from its answers.json, no model calls")
    args = ap.parse_args()
    if args.summarize:
        return resummarize(Path(args.summarize))
    models = [m.strip() for m in args.models.split(",") if m.strip()] or [coach.kai_model()]
    cases = load_cases(tags=args.tag, only=args.only)
    if args.grader in models:
        print(f"note: {args.grader} grades its own answers here; pick another --grader for a fair comparison\n")
    meter.install()
    print(f"Kai · {len(cases)} cases × {args.repeat} · models {', '.join(models)} · grader {args.grader}\n", flush=True)
    rows = run(models, cases, args.repeat, args.grader, args.workers)
    text = summary(rows, cases, args.repeat)
    folder = HERE / "runs" / f"{datetime.now():%Y-%m-%d-%H%M}-kai{'-' + args.label if args.label else ''}"
    folder.mkdir(parents=True, exist_ok=True)
    meta = {"what": "kai", "models": models, "grader": args.grader, "repeat": args.repeat, "cases": [c["id"] for c in cases],
            "kai_prompt": (ROOT / "workshop" / "kai.md").read_text(encoding="utf-8")}
    (folder / "answers.json").write_text(json.dumps({**meta, "answers": rows}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (folder / "summary.md").write_text(f"# Kai benchmark, {datetime.now():%Y-%m-%d %H:%M}\n\n"
                                       f"Models {', '.join(models)} · grader {args.grader}\n\n{text}", encoding="utf-8")
    print("\n" + text + f"\nsaved {folder.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
