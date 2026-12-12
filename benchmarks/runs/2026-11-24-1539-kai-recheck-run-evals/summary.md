# Kai benchmark, 2026-11-24 15:39

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 4/5 | 0/1 | 3.60 | 52 | 15.7 s | 22.0 s | $0.62 |

1 cases × 5 runs. 0 answers waited on an API error and its retry (status not recorded); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · howto-run-evals · run 2 · FAIL 3: The reply is short, grounded and correctly linked (the Run button, cost shown before running, Run 3 times and the /learn/tests#run link all match what Kai could see), but it never gives the actual command `uv run python evals/run_evals.py` (or mentions --repeat 3) that the good reply calls for, and it doesn't offer more at the end.
- gpt-6-luna · howto-run-evals · run 3 · pass 3: The reply gives the real `uv run python evals/run_evals.py --repeat 3` command and the grounded PASS/FLAKY/FAIL detail, but the `--only CASE_ID` flag appears nowhere in what Kai could see (unsupported, though not contradicted), the opening line is vague, and it ends without offering more.
