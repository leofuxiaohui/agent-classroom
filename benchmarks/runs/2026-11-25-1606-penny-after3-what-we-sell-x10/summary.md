# Penny benchmark, 2026-11-25 16:06

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 30/30 | 3/3 | 2,074 | 90% | 1.2 s | 1.4 s | $0.06 |

Each case × 10. The judge cost $0.0398 on top. 0 conversations hit an API error and a retry (none). Failures:

