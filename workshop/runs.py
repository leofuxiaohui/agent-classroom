"""The Run buttons and the article editor on the Advanced lesson pages (web/learn/fix.html, prove.html).

The course is hosted and for people who don't code, so the lessons that used to say "run this in the terminal" or
"edit this file" do it on the page instead:

    GET    /api/learn/evals          the runs a lesson can start, how big each is, and the one running now
    POST   /api/learn/evals          start one run: {"preset": "returns", "line": "both"}; one at a time (409 if busy)
    GET    /api/learn/evals/{id}     how far it got, then each case's result
    GET    /api/learn/article/{slug} a help article as you'd edit it: your copy if you saved one, else the shipped one
    POST   /api/learn/article/{slug} save your copy (data/mine/articles/, read in place of the shipped one)
    DELETE /api/learn/article/{slug} put the shipped article back

A run is a preset, never a command: each one is a command from the lesson, run with evals/run_evals.py's own run()
and save(), so its file lands in evals/results/ like a terminal run and the lesson's "Your work" check reads it.
The prompt line in "Does a test cover it?" is a switch (Switches.prompt, the prompt minus that line), not an edit to
agent/prompt.md, so Penny's live prompt never changes and the saved run records which prompt it used. Its one press
runs both sides ("both": the line taken out, then in) and saves a file for each, so the lesson shows them side by side.

On the hosted site (agent/hosted.py) each visitor has a copy of their own: their runs, their articles, their cases.
Each visitor gets one run at a time, and the site MAX_RUNS at once; every model call in a run counts against the
visitor's daily budget (agent/guardrails.py, Budget).

On Vercel (agent/cloud.py) a thread can't outlive its request, and the next request may reach another server copy.
There the POST runs the whole run before it answers, saving how far it got as it goes (the eval_runs table), and the
page names the run itself (`id`) so it can follow it from the first second, whichever copy answers.
"""
import re
import threading
import traceback
import time
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from datetime import datetime, timezone

from agent import cloud, hosted, knowledge
from agent.config import LLM, ROOT, Switches
from workshop import progress

router = APIRouter(prefix="/api/learn")

BOSSES_FILE = ROOT / "evals" / "bosses.yaml"
MAX_MINE = 3         # your own cases run at most this many at a time (the newest), so one press stays under MAX_CHATS
MAX_CHATS = 10       # the most chats one press may run (COURSE_SOP: a press is seconds, not minutes; tests/test_site_runs.py)
BREAK_CASE = "return-asks-before-acting"  # the case the prompt line protects: 0 of 15 with it out, 15 of 15 in (3 saved runs a side)
# Model benchmarking: the 2 cases gpt-6-luna slipped on in the three-model run (benchmarks/runs/2026-12-08-0143-penny-unit17-model-table)
# and one each for grounding, safety, a hand-off and a credit. Luna passed 10 of 12 on them, Haiku 11, Sonnet 12.
MODEL_CASES = ["return-looks-up-my-order", "damaged-in-their-own-words", "unknown-product-no-made-up-price",
               "safety-sparking", "handoff-collects-details-first", "credit-small-goes-through"]
MAX_ARTICLE = 20000  # characters in your copy of an article


def without_line(text: str, start: str = progress.PROMPT_LINE) -> str:
    """The prompt with the line that starts `start` taken out (the "Out" side of the switch)."""
    return "".join(line for line in text.splitlines(keepends=True) if not line.lstrip("- ").startswith(start))


def _mine() -> list[dict]:
    from evals import review, run_evals
    path = hosted.own(Path(review.MY_CASES))  # where Review's "Turn into an eval case" adds them
    return run_evals.load_cases([path])[-MAX_MINE:] if path.exists() and path.read_text(encoding="utf-8").strip() else []


def plan(preset: str, line: str = "in") -> dict:
    """What a preset runs: its cases, switches, repeats and judge. ValueError says why it can't run."""
    from evals import run_evals
    switches, judge = Switches(), True
    if preset == "guardrails":  # Penny's code, Rules in code: --tag guardrail --set guardrails=false --no-judge
        # only the cases a rule in code protects: the rest pass with the guardrails on or off, so they'd cost chats and show nothing.
        # Once each: in 4 saved runs at 2 each, a case's two runs agreed every time but once, so the second run showed nothing new
        cases = [c for c in run_evals.load_cases(run_evals.case_files()) if "guardrail" in c.get("tags", [])]
        repeat, judge = 1, False
        switches.guardrails = False
        label = f"The {len(cases)} cases a rule protects, with the guardrails off, once each, checked by code only"
    elif preset == "mine":  # Tests and CI, Regression test: --only <your case> --repeat 3
        cases, repeat = _mine(), 3
        if not cases:
            raise ValueError("No case of your own yet: step 1 makes one, with Turn into an eval case in Review.")
        label = f"Your own case{'s' if len(cases) > 1 else ''}, 3 times each"
    elif preset == "returns":  # Tests and CI, Does a test cover it?: --only return-asks-before-acting --repeat 3, the line in or out
        if line not in ("in", "out", "both"):
            raise ValueError("line is in, out or both")
        # only the case the line protects: she must wait for a yes before start_return. The other return cases pass either
        # way (the customer says yes, or check_return() says no), and the pan case fails only now and then on the judge,
        # so they'd cost chats and blur the answer. 3 times, not 5: in saved runs it failed 15 of 15 with the line out and passed 15 of 15 in
        cases = [c for c in run_evals.load_cases(run_evals.case_files()) if c["id"] == BREAK_CASE]
        repeat = 3
        out = Switches(prompt=without_line(progress.PROMPT_FILE.read_text(encoding="utf-8")))
        if line == "both":  # the lesson's one press: out first, then in, 3 times a side (6 chats)
            p = {"preset": preset, "line": line, "cases": cases, "switches": switches, "repeat": repeat, "judge": judge,
                 "label": "The return case, 3 times a side", "chats": 2 * len(cases) * repeat}
            p["parts"] = [("out", out), ("in", switches)]
            return p
        if line == "out":
            switches = out
        label = f"The return case where she must wait for a yes, 3 times, with the line {'in' if line == 'in' else 'taken out'}"
    elif preset == "model":  # Tests and CI, Model benchmarking: --only <MODEL_CASES> --set model=<the other one> --repeat 1
        if not LLM.models:
            raise ValueError("This site has only one model set up, so there's nothing to compare it with.")
        # 6 cases, once: the Takeaway's table has every case, twice, on three models, so the press only has to show the
        # bigger model's pass rate, tokens and wait on the cases where the models differed. Every case was 26 chats
        cases, repeat = [c for c in run_evals.load_cases(run_evals.case_files()) if c["id"] in MODEL_CASES], 1
        switches.model = LLM.models[0]
        label = f"{len(cases)} cases on {switches.model}"
    elif preset == "bosses":  # Tests and CI, The three bosses: --cases evals/bosses.yaml --repeat 3
        cases, repeat = run_evals.load_cases([BOSSES_FILE]), 3
        label = "The three hard cases, 3 times each"  # the page says the rest
    else:
        raise ValueError(f"No run called {preset!r}.")
    return {"preset": preset, "line": line, "cases": cases, "switches": switches, "repeat": repeat, "judge": judge,
            "label": label, "chats": len(cases) * repeat}


# ---- one run at a time, in a thread; the page asks how it's going --------------------------------------------

_lock = threading.Lock()
_jobs: dict[str, dict] = {}
_running: list[str] = []  # the ids of the runs going now
MAX_RUNS = 3  # the hosted site: runs going at once across every visitor (each visitor gets one at a time)


def _who() -> str:
    """Whose runs these are: the visitor on the hosted site (agent/hosted.py), "" on a laptop."""
    v = hosted.current()
    return v.id if v else ""


def _summary(results: list[dict]) -> list[dict]:
    by_case: dict[str, list[dict]] = {}
    for r in results:
        by_case.setdefault(r["id"], []).append(r)
    rows = []
    for cid, runs in by_case.items():
        passed = sum(r["passed"] for r in runs)
        why = next((f for r in runs for f in r["failures"]), "")
        rows.append({"id": cid, "passed": passed, "runs": len(runs),
                     "mark": "PASS" if passed == len(runs) else "FLAKY" if passed else "FAIL", "why": why[:300]})
    return rows


# ---- where the runs are kept: this process's memory, or the eval_runs table on Vercel -------------------------
STALE = 120  # seconds: a run whose server copy stopped saving it is over (it timed out or crashed)


def _save(job: dict) -> None:
    if cloud.on():
        cloud.upsert("eval_runs", {"id": job["id"], "owner": job["owner"], "state": job["state"], "data": job,
                                   "updated_at": datetime.now(timezone.utc).isoformat()}, on_conflict="id")


def _saved_runs(owner: str) -> list[dict]:
    """This visitor's runs from the table, oldest first; a "running" one nobody saved for STALE seconds is failed."""
    rows = cloud.select("eval_runs", owner=f"eq.{owner}", select="data,updated_at", order="updated_at.asc")
    now = time.time()
    out = []
    for r in rows:
        job = r["data"]
        if job["state"] == "running" and now - datetime.fromisoformat(r["updated_at"]).timestamp() > STALE:
            job.update(state="failed", error="The run stopped before it finished. Press Run again.")
        out.append(job)
    return out


def _running_anywhere() -> int:
    since = datetime.fromtimestamp(time.time() - STALE, timezone.utc).isoformat()
    return len(cloud.select("eval_runs", state="eq.running", updated_at=f"gte.{since}", select="id"))


def _work(job: dict, p: dict) -> None:
    from evals import run_evals
    last_save = [0.0]
    try:
        mine = sorted(q.stem for q in hosted.own(Path(knowledge.MINE_DIR)).glob("*.md")) if hosted.own(Path(knowledge.MINE_DIR)).exists() else []
        sides, every = {}, []
        for line, switches in p.get("parts") or [(p["line"], p["switches"])]:  # "both" runs a part a side, one file each
            def tick(done: int, total: int, before: int = len(every)) -> None:
                job["done"] = before + done
                if time.time() - last_save[0] > 2:  # on Vercel the page reads it from the table
                    last_save[0] = time.time()
                    job["seconds"] = round(time.time() - job["started"])
                    _save(job)
            results = run_evals.run(p["cases"], switches, p["repeat"], p["judge"], on_progress=tick)
            path = run_evals.save(p["cases"], switches, p["repeat"], p["judge"], results,
                                  source="site", preset=p["preset"], line=line, articles_edited=mine)
            sides[line] = {"cases": _summary(results), "passed": sum(r["passed"] for r in results), "total": len(results)}
            every += results
        passed = sum(r["passed"] for r in every)
        job.update(state="done", cases=_summary(every), passed=passed, total=len(every),
                   tokens=sum(r["tokens"] for r in every), file=path.name, when=progress.run_name(path.name, time=True))
        if p.get("parts"):
            job["sides"] = sides
    except Exception as exc:  # the page shows it; the next run can start
        traceback.print_exc()  # and the server's log keeps where it broke
        job.update(state="failed", error=f"The run stopped: {type(exc).__name__}: {exc}"[:400])
    finally:
        job["seconds"] = round(time.time() - job["started"])
        with _lock:
            if job["id"] in _running:
                _running.remove(job["id"])
        try:
            _save(job)
        except cloud.CloudError as exc:
            print(f"run {job['id']}: {exc}")


def _public(job: dict) -> dict:
    out = {k: v for k, v in job.items() if k not in ("started", "owner")}
    out["seconds"] = job.get("seconds", round(time.time() - job["started"]))
    return out


def presets() -> dict:
    out = {}
    for name in ("guardrails", "mine", "returns", "model", "bosses"):
        try:
            p = plan(name, "both" if name == "returns" else "in")  # Break it runs both sides from one press
            out[name] = {"ok": True, "label": p["label"], "cases": len(p["cases"]), "repeat": p["repeat"], "chats": p["chats"],
                         "judge": p["judge"], "model": p["switches"].model or LLM.model}
        except ValueError as exc:
            out[name] = {"ok": False, "why": str(exc)}
    return out


@router.get("/evals")
def evals_status():
    if cloud.on():
        mine = _saved_runs(_who())
        now = next((j for j in reversed(mine) if j["state"] == "running"), None)
        last = {j["preset"] + ("" if j["preset"] != "returns" else "-" + j["line"]): _public(j) for j in mine}
        return {"model_set": bool(LLM.model and LLM.base_url), "presets": presets(), "running": _public(now) if now else None, "last": last}
    with _lock:
        mine = [j for j in _jobs.values() if j["owner"] == _who()]
        now = next((_jobs[i] for i in _running if _jobs[i]["owner"] == _who()), None)
    last = {}
    for job in mine:  # oldest first, so each preset ends on its newest run
        last[job["preset"] + ("" if job["preset"] != "returns" else "-" + job["line"])] = _public(job)
    return {"model_set": bool(LLM.model and LLM.base_url), "presets": presets(), "running": _public(now) if now else None, "last": last}


class RunIn(BaseModel):
    preset: str = Field(max_length=20)
    line: str = Field(default="in", max_length=4)
    id: str = Field(default="", pattern=r"^([0-9a-f]{10})?$")  # the page's own name for the run, so it can follow it at once


@router.post("/evals", status_code=202)
def evals_start(body: RunIn):
    if not (LLM.model and LLM.base_url):
        raise HTTPException(400, "No model is set up on this site, so nothing can run.")
    try:
        p = plan(body.preset, body.line)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    hosted.allow()  # the hosted site: a spent budget says so now (a 429), not one failed chat at a time
    if cloud.on():
        return _run_here(p, body.id)
    with _lock:
        busy = next((_jobs[i] for i in _running if _jobs[i]["owner"] == _who()), None)
        if busy:
            raise HTTPException(409, f"Another run is going ({busy['label'].lower()}). Try again when it's done.")
        if _running and (not hosted.HOSTED or len(_running) >= MAX_RUNS):
            raise HTTPException(409, "Other students' runs are going right now. Try again in a minute or two.")
        job = {"id": uuid.uuid4().hex[:10], "owner": _who(), "preset": p["preset"], "line": p["line"], "label": p["label"], "state": "running",
               "done": 0, "chats": p["chats"], "model": p["switches"].model or LLM.model, "started": time.time()}
        _jobs[job["id"]] = job
        _running.append(job["id"])
        while len(_jobs) > 200:  # keep the last few for the page; the files in evals/results/ keep the rest
            _jobs.pop(next(i for i in _jobs if i not in _running))
    threading.Thread(target=hosted.carry(_work), args=(job, p), daemon=True).start()  # carry: the run writes to your copy
    return _public(job)


def _run_here(p: dict, job_id: str) -> dict:
    """Vercel: check no other run is going, then do the whole run in this request and answer with how it ended."""
    mine = _saved_runs(_who())
    busy = next((j for j in mine if j["state"] == "running"), None)
    if busy:
        raise HTTPException(409, f"Another run is going ({busy['label'].lower()}). Try again when it's done.")
    if _running_anywhere() >= MAX_RUNS:
        raise HTTPException(409, "Other students' runs are going right now. Try again in a minute or two.")
    job = {"id": job_id or uuid.uuid4().hex[:10], "owner": _who(), "preset": p["preset"], "line": p["line"], "label": p["label"],
           "state": "running", "done": 0, "chats": p["chats"], "model": p["switches"].model or LLM.model, "started": time.time()}
    if any(j["id"] == job["id"] for j in mine):
        raise HTTPException(409, "That run has started already.")
    _save(job)
    _work(job, p)
    return _public(job)


@router.get("/evals/{job_id}")
def evals_job(job_id: str):
    if cloud.on():
        if not re.fullmatch(r"[0-9a-f]{10}", job_id):
            raise HTTPException(404, "No such run.")
        job = next((j for j in _saved_runs(_who()) if j["id"] == job_id), None)
        if not job:
            raise HTTPException(404, "No such run yet.")
        return _public(job)
    job = _jobs.get(job_id)
    if not job or job["owner"] != _who():  # someone else's run, on the hosted site
        raise HTTPException(404, "No such run. The site may have restarted: press Run again.")
    return _public(job)


# ---- your copy of a help article ------------------------------------------------------------------------------

def _shipped(slug: str) -> Path:
    path = Path(knowledge.ARTICLES_DIR) / f"{slug}.md"
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,80}", slug) or not path.is_file():
        raise HTTPException(404, "No help article by that name.")
    return path


def _article(slug: str) -> dict:
    shipped, mine = _shipped(slug), hosted.own(Path(knowledge.MINE_DIR)) / f"{slug}.md"
    text = (mine if mine.is_file() else shipped).read_text(encoding="utf-8")
    meta, _ = knowledge._front_matter(text)
    return {"slug": slug, "title": meta.get("title", slug), "text": text, "mine": mine.is_file(),
            "shipped": shipped.read_text(encoding="utf-8")}


@router.get("/article/{slug}")
def article(slug: str):
    return _article(slug)


class ArticleIn(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_ARTICLE)


@router.post("/article/{slug}")
def save_article(slug: str, body: ArticleIn):
    _shipped(slug)
    text = body.text.replace("\r\n", "\n").strip() + "\n"
    if not knowledge._front_matter(text)[0].get("title"):
        raise HTTPException(400, "Keep the lines at the top, between the two --- lines: they give the article its title.")
    mine = hosted.own(Path(knowledge.MINE_DIR))
    mine.mkdir(parents=True, exist_ok=True)
    (mine / f"{slug}.md").write_text(text, encoding="utf-8")
    return _article(slug)


@router.delete("/article/{slug}")
def reset_article(slug: str):
    _shipped(slug)
    (hosted.own(Path(knowledge.MINE_DIR)) / f"{slug}.md").unlink(missing_ok=True)
    return _article(slug)
