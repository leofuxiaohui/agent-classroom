# Benchmarks: how we improve Penny and Kai

Notes for whoever maintains this workshop, not for students. Kai doesn't search this folder and the course pages don't link it. Students learn the same method in WORKSHOP.md (Unit 17: From chat to test for evals, Pick a model for picking a model). This folder is where we apply that method to the course's own two agents and keep the results.

[LOG.md](LOG.md) is the record of what we measured, what we changed and what we learned, newest first. Read it before you change a model or a prompt.

## What's here

| File | What it does |
|---|---|
| `benchmarks/penny.py` | Runs Penny's eval cases (the same checks and judge rubrics as `evals/run_evals.py`) on one or more models. Adds billed cost, tokens, cache share and wait per call. |
| `benchmarks/cache_probe.py` | Sends the first call of a Penny turn four times per model, with and without a `cache_control` marker and the API's reply cache, and records what the prompt cache wrote and read. |
| `benchmarks/kai.py` | Asks Kai the questions in `benchmarks/kai_cases.yaml` on one or more models. Each reply gets free code checks, then a blind grade with a coaching score. |
| `benchmarks/kai_cases.yaml` | Kai's test cases: what students really ask the coach, and what a good reply does. |
| `benchmarks/meter.py` | Reads each model call's billed cost (as the API reports it), tokens and time. Both benchmarks use it. |
| `benchmarks/images/` | Screenshots that Kai cases attach. |
| `benchmarks/runs/` | One folder per run: `answers.json` (every reply, check, grade and cost) and `summary.md` (the table). These are committed on purpose, so any number in the log can be traced to its raw answers. |

## The loop

1. **Start from a real failure.** A trace, a student's question, a reply that felt off. Write it down as a case, in `evals/cases.yaml` for Penny or `benchmarks/kai_cases.yaml` for Kai. Grade the behavior ("doesn't take on the task"), not the wording.
2. **Measure before.** Run the benchmark on the current setup with `--repeat 3` and a `--label` such as `before-prompt`. That's your baseline, and it also tells you whether the case really fails.
3. **Change one thing.** A prompt line, a model or a switch. Keep rules general: never paste a case's expected answer into the prompt, or you are teaching to the test.
4. **Measure after,** on the same cases, the same models and the same grader, with a new label.
5. **Log it.** Add a dated entry to LOG.md: what you changed, the before and after tables, what got worse, the decision, and the run folders. Commit the run folders with the change.

Change a model or a prompt only through this loop. CLAUDE.md makes it a rule.

## Commands

Run from the repo root with `LLM_NO_CACHE=1` in `.env` (see below).

```bash
uv run python benchmarks/kai.py --models gpt-6-luna,claude-haiku-5-5 --repeat 3 --label models
uv run python benchmarks/kai.py --tag on-topic --repeat 5 --label off-topic-fix
uv run python benchmarks/penny.py --models gpt-6-luna,claude-haiku-5-5 --repeat 3 --label models
uv run python benchmarks/penny.py --cases evals/catalog_cases.yaml --repeat 3 --label catalog
uv run python benchmarks/penny.py --set guardrails=false --label no-guardrails
uv run python benchmarks/penny.py --tag knowledge --describe "search_help_center=Search articles." --label reworded
```

Both take `--only <case id>` (repeatable), `--tag`, `--repeat`, `--label` and `--workers`. Kai's takes `--grader` and Penny's takes `--judge` (`--judge none` for code checks only) and `--describe TOOL=TEXT`, which sends another description for one tool in that run only, the way a tool server you don't write might word it. `uv run python evals/run_evals.py` is still the everyday check for Penny. Use `benchmarks/penny.py` when you also want cost and speed, or several models side by side.

A full run costs little. Kai's 16 cases × 3 on two models, graded by Opus, is about 100 answers and 100 grades. Most of the bill is the grader.

## Reading the tables

- **Passed**: runs that passed, out of all runs.
- **pass^k (every run)**: cases that passed every time. This is what a student feels. A case at 2/3 fails one student in three.
- **Coach score** (Kai only, 1 to 5): how good a coach the reply is. A reply can pass the rules and still be a 3: right, but long or generic.
- **Median words** (Kai): shorter is better while the score holds. Kai's brief is 2 to 5 sentences.
- **Median wait / Slowest 10%**: Kai's is the whole answer, search included. Penny's is one model call. Students notice the slowest 10% more than the median.
- **$ per 1,000**: billed by the API, so it already counts cached input at the cached price.

Below the table, every failure and every low score comes with the grader's reason. Read them before you trust the numbers. Some will be a wrong test, not a wrong reply.

## Grading, and how not to fool yourself

- **Free checks first.** Kai's links must be real pages or lessons its search returned, and no headings or emoji. Code checks these exactly, and a failed check fails the reply whatever the grader says.
- **Grade with a stronger model than the ones you test,** and never with a model grading itself. The defaults are Opus for Kai and Sonnet for Penny, which is what the WORKSHOP.md numbers used. If you test Sonnet, judge with Opus. Both scripts warn you if the grader is also under test.
- **Give the grader the facts.** A grader without them marks real details as "invented". In our first Kai run it flagged real lesson links, the student's own XP and a real `--workers` flag. `benchmarks/kai.py` passes the grader the site's links, the student's progress and the search results Kai actually saw. It also attaches the same screenshot Kai saw.
- **Blind.** The grader isn't told which model wrote the reply.
- **Three runs at least.** One run is a coin toss. A 1-in-24 difference is noise. Look for a case that moves from 0/3 to 3/3, or a whole tag that moves.
- **Check for side effects.** A rule that fixes one tag can hurt another. Run all the cases after a prompt change, not only the tag you fixed.
- **The cases are a test set you keep looking at.** After a change, also ask a new question by hand, one that isn't in the cases.

## Gotchas we hit

- **The API caches identical requests.** Repeats can come back as copies. Set `LLM_NO_CACHE=1`, which turns off the API's response cache only. The provider's prompt cache keeps working, and that cache is what makes cost per answer so low. With `LLM_NO_CACHE` blank, the prompt cache stops reading: in `benchmarks/cache_probe.py` every call wrote a cache entry and none read one back, on all three models (LOG.md, 2026-12-08). `benchmarks/penny.py` warns you when it's off.
- **Billed cost is the only cost to trust.** Working cost out from tokens times list price ignores cached input, and on Luna that is more than 90% of input. Also, the API sometimes bills an uncached call lower than a cached one. Don't try to explain that; read the header.
- **A stalled call is not a slow model.** `LLM_TIMEOUT` caps one call, and `agent/llm.py` retries twice. On the site it waits 5 s at most before a retry. A benchmark waits as long as the API asks, up to 60 s, so a busy API doesn't turn into failed cases. An answer that took 60 s was the API's rate limit (50 requests a minute per key), not the model. Look at `errors` and `call_seconds` in `answers.json`. Fewer `--workers` means fewer waits.
- **No `temperature`.** The newer models reject it. Reliability comes from tests and code.
- **Kai writes no traces,** so the run folder is the only record of what Kai said.
