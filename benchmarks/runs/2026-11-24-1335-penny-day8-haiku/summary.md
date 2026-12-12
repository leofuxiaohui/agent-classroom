# Penny benchmark, 2026-11-24 13:35

Models claude-haiku-5-5 · judge gpt-6-luna · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 32/32 | 16/16 | 7,276 | 0% | 1.5 s | 2.1 s | $0.88 |

Each case × 2. The judge cost $0.0008 on top. 2 conversations hit an API error and a retry (429 retry-after 60). Failures:

