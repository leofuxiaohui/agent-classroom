# Penny benchmark, 2026-11-27 23:33

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 20/20 | 2/2 | 2,245 | 100% | 1.1 s | 1.4 s | $0.06 |

Each case × 10. The judge cost $0.0413 on top. 1 conversations hit an API error and a retry (429 retry-after 60). Failures:

