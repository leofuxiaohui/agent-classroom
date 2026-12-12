# Penny benchmark, 2026-11-24 12:38

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 81/81 | 27/27 | 3,869 | 91% | 0.6 s | 1.2 s | $0.09 |

Each case × 3. The judge cost $0.1096 on top. 9 conversations hit an API error and a retry (429 retry-after 60). Failures:

