# Penny benchmark, 2026-11-30 21:33

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 69/69 | 23/23 | 5,311 | 89% | 1.1 s | 1.9 s | $0.14 |

Each case × 3. The judge cost $0.0566 on top. 2 conversations hit an API error and a retry (429 retry-after 60). Failures:

