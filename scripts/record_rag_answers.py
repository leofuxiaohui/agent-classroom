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


def states() -> list[tuple[int, str, str, int, bool]]:
    """(question, cut, search, top-k, rule): every k on the heading cut, the rule off at k 3, each other cut at k 3, and
    no search at all. The page's presets and its first screen all land on one of these."""
    d = rag_sim.data()
    qs, cuts = range(len(d["questions"])), [c["id"] for c in d["cuts"]]
    out = [(q, "heading", m, k, True) for q in qs for m in METHODS for k in range(1, rag_sim.MAX_K + 1)]
    out += [(q, "heading", m, 3, False) for q in qs for m in METHODS]
    out += [(q, c, m, 3, True) for q in qs for c in cuts if c != "heading" for m in METHODS]
    return out + [(q, "heading", "keyword", 0, True) for q in qs]


def sig_and_prompt(st) -> tuple[str, tuple[str, str]]:
    qi, cut_id, method, k, rule = st
    cut = rag_sim.cut_of(cut_id)
    ids = rag_sim.ranked(qi, cut_id, method)[:k] if k else []
    parts = [(rag_sim.chunk_label(cut_id, cut["chunks"][i]), rag_sim.chunk_text(cut_id, cut["chunks"][i])) for i in ids]
    return rag_sim.signature(qi, cut_id, ids, rule, k), rag_sim.prompt(rag_sim.data()["questions"][qi], parts, k, rule)


def ask(system: str, user: str) -> tuple[str, int]:
    for wait in (0, 5, 20, 60):
        time.sleep(wait)
        try:
            r = llm.chat([{"role": "system", "content": system}, {"role": "user", "content": user}],
                         max_tokens=400, think=False)
            return r["content"].strip(), r["latency_ms"]
        except Exception as e:  # a 429 or a timeout: wait and try again
            print("retry:", e, file=sys.stderr)
    raise SystemExit("The model didn't answer; nothing was written.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="record every setting again, not only the new ones")
    args = ap.parse_args()
    old = {} if args.all or not rag_sim.ANSWERS_FILE.exists() else rag_sim.answers()["answers"]
    todo = {}
    for st in states():
        sig, pr = sig_and_prompt(st)
        if sig not in old:
            todo.setdefault(sig, pr)
    print(f"{len(states())} settings, {len(todo)} to record", file=sys.stderr)
    with ThreadPoolExecutor(4) as ex:
        got = dict(zip(todo, ex.map(lambda pr: ask(*pr), todo.values())))
    keep = {sig_and_prompt(st)[0] for st in states()}
    answers = {s: v for s, v in {**old, **{s: list(v) for s, v in got.items()}}.items() if s in keep}
    out = {"model": llm.LLM.model, "recorded": date.today().isoformat(), "answers": dict(sorted(answers.items()))}
    rag_sim.ANSWERS_FILE.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {len(answers)} answers to {rag_sim.ANSWERS_FILE.relative_to(rag_sim.ROOT)}", file=sys.stderr)


if __name__ == "__main__":
    main()
