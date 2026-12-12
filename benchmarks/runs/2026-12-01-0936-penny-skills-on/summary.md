# Penny benchmark, 2026-12-01 09:36

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 69/69 | 23/23 | 6,377 | 84% | 1.1 s | 1.9 s | $0.16 |

Each case × 3. The judge cost $0.0617 on top. 4 conversations hit an API error and a retry (429 retry-after 60). Failures:

