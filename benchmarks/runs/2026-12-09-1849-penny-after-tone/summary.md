# Penny benchmark, 2026-12-09 18:49

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 78/78 | 26/26 | 5,435 | 95% | 1.1 s | 2.2 s | $0.18 |

Each case × 3. The judge cost $0.0819 on top. 6 conversations hit an API error and a retry (429 retry-after 60). Failures:

