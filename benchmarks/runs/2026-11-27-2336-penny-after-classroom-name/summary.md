# Penny benchmark, 2026-11-27 23:36

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 66/66 | 22/22 | 5,050 | 88% | 1.0 s | 1.9 s | $0.13 |

Each case × 3. The judge cost $0.0540 on top. 3 conversations hit an API error and a retry (429 retry-after 60). Failures:

