# Penny benchmark, 2026-12-17 18:14

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 27/27 | 9/9 | 5,004 | 82% | 1.2 s | 3.1 s | $0.25 |

Each case × 3. The judge cost $0.0509 on top. 0 conversations hit an API error and a retry (none). Failures:

