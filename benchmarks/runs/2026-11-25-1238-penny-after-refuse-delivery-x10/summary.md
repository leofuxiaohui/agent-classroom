# Penny benchmark, 2026-11-25 12:38

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 10/10 | 1/1 | 4,524 | 96% | 1.2 s | 1.5 s | $0.11 |

Each case × 10. The judge cost $0.0131 on top. 0 conversations hit an API error and a retry (none). Failures:

