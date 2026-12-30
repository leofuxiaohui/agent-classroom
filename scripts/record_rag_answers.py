"""Record the RAG simulator's answers (web/tools/rag_answers.json): a real model reply for every sample setting, so the
page at /tools/rag answers its sample questions at once and for free. Any other setting asks the model live.

It searches and builds each prompt with workshop/rag_sim.py, the same code the page's JavaScript copies, so the page finds
a recorded answer by its question, cut, chunks and rule. Run it after scripts/build_rag_data.py, with the model in .env:
    uv run python scripts/record_rag_answers.py            # only the settings with no answer yet
    uv run python scripts/record_rag_answers.py --all      # every one again
"""
import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import llm  # noqa: E402
from workshop import rag_sim  # noqa: E402

METHODS = ("keyword", "meaning", "hybrid")


PRIVATE_Q = 8  # the question only the private article answers: recorded for Jordan too


def searches() -> list[tuple[int, str, str, str]]:
    """(question, cut, search, who): every list a reranker's picks are recorded for."""
    d = rag_sim.data()
    cuts = [c["id"] for c in d["cuts"]]
    return [(q, c, m, w) for q in range(len(d["questions"])) for c in cuts for m in METHODS
            for w in (rag_sim.WHO if q == PRIVATE_Q else rag_sim.WHO[:1])]


def pick_key(q: int, cut_id: str, method: str, who: str) -> str:
    return f"{q}|{cut_id}|{method}" + ("|jordan" if who == "jordan" else "")


def states() -> list[tuple[int, str, str, int, bool, str, bool]]:
    """(question, cut, search, top-k, rule, who, reranked): every k on the heading cut, the rule off at k 3, each other cut
    at k 3, and no search at all. The page's presets and its first screen all land on one of these."""
    d = rag_sim.data()
    qs, cuts = range(len(d["questions"])), [c["id"] for c in d["cuts"]]
    out = [(q, "heading", m, k, True) for q in qs for m in METHODS for k in range(1, rag_sim.MAX_K + 1)]
    out += [(q, "heading", m, 3, False) for q in qs for m in METHODS]
    out += [(q, c, m, 3, True) for q in qs for c in cuts if c != "heading" for m in METHODS]
    out = [(*st, w, rr) for st in out for w in (rag_sim.WHO if st[0] == PRIVATE_Q else rag_sim.WHO[:1]) for rr in (False, True)]
    return out + [(q, "heading", "keyword", 0, True, "riley", False) for q in qs]


def parts_of(cut_id: str, who: str, ids: list[int]) -> list[tuple[str, str]]:
    chunks = rag_sim.pool(cut_id, who)
    return [(rag_sim.chunk_label(cut_id, chunks[i]), rag_sim.chunk_text(cut_id, chunks[i])) for i in ids]


_lists: dict = {}


def listed(qi: int, cut_id: str, method: str, who: str) -> list[int]:
    key = (qi, cut_id, method, who)
    if key not in _lists:
        _lists[key] = rag_sim.ranked(*key)
    return _lists[key]


def sig_and_prompt(st, picks: dict | None = None) -> tuple[str, tuple[str, str]]:
    qi, cut_id, method, k, rule, who, rr = st
    ids = listed(qi, cut_id, method, who) if k else []
    if rr:
        ids = rag_sim.reranked(ids, (picks or rag_sim.answers()["picks"])[pick_key(qi, cut_id, method, who)])
    ids = ids[:k]
    parts = parts_of(cut_id, who, ids)
    return rag_sim.signature(qi, cut_id, ids, rule, k), rag_sim.prompt(rag_sim.data()["questions"][qi], parts, k, rule)


def retry(call):
    for wait in (0, 5, 20, 60):
        time.sleep(wait)
        try:
            return call()
        except Exception as e:  # a 429 or a timeout: wait and try again
            print("retry:", e, file=sys.stderr)
    raise SystemExit("The model didn't answer; nothing was written.")


def ask(system: str, user: str) -> tuple[str, int]:
    r = retry(lambda: llm.chat([{"role": "system", "content": system}, {"role": "user", "content": user}],
                               max_tokens=400, think=False))
    return r["content"].strip(), r["latency_ms"]


def record_picks(old: dict, ex) -> dict:
    """The reranker's picks for every sample search, as chunk numbers."""
    todo = [s for s in searches() if pick_key(*s) not in old]
    qs = rag_sim.data()["questions"]

    def one(s):
        ids = listed(*s)[:rag_sim.DEPTH]
        return [ids[n] for n in retry(lambda: rag_sim.rerank(qs[s[0]], parts_of(s[1], s[3], ids)))["picks"]] if ids else []
    return {**{pick_key(*s): old[pick_key(*s)] for s in searches() if pick_key(*s) in old},
            **dict(zip(map(lambda s: pick_key(*s), todo), ex.map(one, todo)))}


def record_evals(again: bool, ex) -> None:
    """The reranker's picks for the 68 search evals, on the heading cut, for each search."""
    path = rag_sim.TOOLS / "rag_evals.json"
    ev = json.loads(path.read_text(encoding="utf-8"))
    if ev.get("picks") and not again:
        return
    lists = rag_sim.eval_lists(ev, "heading")

    def one(job):
        q, ids = job
        return [ids[n] for n in retry(lambda: rag_sim.rerank(q, parts_of("heading", "riley", ids)))["picks"]] if ids else []
    ev["picks"] = {m: list(ex.map(one, [(q, ids[:rag_sim.DEPTH]) for q, ids in zip(ev["questions"], lists[m])])) for m in METHODS}
    path.write_text(json.dumps(ev, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("wrote the evals' picks", file=sys.stderr)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="record every setting again, not only the new ones")
    args = ap.parse_args()
    was = {} if args.all or not rag_sim.ANSWERS_FILE.exists() else rag_sim.answers()
    old = was.get("answers", {})
    with ThreadPoolExecutor(12) as ex:
        picks = record_picks(was.get("picks", {}), ex)
        record_evals(args.all, ex)
    todo = {}
    for st in states():
        sig, pr = sig_and_prompt(st, picks)
        if sig not in old:
            todo.setdefault(sig, pr)
    print(f"{len(states())} settings, {len(todo)} to record", file=sys.stderr)
    with ThreadPoolExecutor(12) as ex:
        got = dict(zip(todo, ex.map(lambda pr: ask(*pr), todo.values())))
    keep = {sig_and_prompt(st, picks)[0] for st in states()}
    answers = {s: v for s, v in {**old, **{s: list(v) for s, v in got.items()}}.items() if s in keep}
    out = {"model": llm.LLM.model, "recorded": date.today().isoformat(), "picks": dict(sorted(picks.items())),
           "answers": dict(sorted(answers.items()))}
    rag_sim.ANSWERS_FILE.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {len(answers)} answers to {rag_sim.ANSWERS_FILE.relative_to(rag_sim.ROOT)}", file=sys.stderr)


if __name__ == "__main__":
    main()
