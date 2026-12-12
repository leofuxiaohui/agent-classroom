# Penny benchmark, 2026-11-24 13:10

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 16/16 | 16/16 | 3,911 | 96% | 0.9 s | 1.4 s | $0.13 |

Each case × 1. The judge cost $0.0095 on top. 4 conversations hit an API error and a retry (429 retry-after 60). Failures:

