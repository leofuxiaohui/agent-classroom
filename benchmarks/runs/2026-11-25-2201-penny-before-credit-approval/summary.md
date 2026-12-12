# Penny benchmark, 2026-11-25 22:01

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 60/60 | 20/20 | 4,703 | 89% | 1.0 s | 1.8 s | $0.13 |

Each case × 3. The judge cost $0.0445 on top. 2 conversations hit an API error and a retry (429 retry-after 60). Failures:

