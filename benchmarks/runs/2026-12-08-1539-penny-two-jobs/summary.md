# Penny benchmark, 2026-12-08 15:39

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/two_job_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 3/3 | 1/1 | 7,009 | 47% | 2.3 s | 3.0 s | $0.67 |

Each case × 3. The judge cost $0.0054 on top. 0 conversations hit an API error and a retry (none). Failures:

