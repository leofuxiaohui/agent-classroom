# Penny benchmark, 2026-11-27 23:37

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 20/20 | 2/2 | 2,251 | 100% | 1.2 s | 1.5 s | $0.06 |

Each case × 10. The judge cost $0.0382 on top. 2 conversations hit an API error and a retry (429 retry-after 60). Failures:

