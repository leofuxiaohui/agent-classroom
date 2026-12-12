# Penny benchmark, 2026-11-24 14:10

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 75/75 | 25/25 | 3,791 | 93% | 5.5 s | 10.7 s | $0.09 |

Each case × 3. The judge cost $0.1239 on top. 0 conversations hit an API error and a retry (none). Failures:

