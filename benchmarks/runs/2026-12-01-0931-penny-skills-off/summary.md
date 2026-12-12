# Penny benchmark, 2026-12-01 09:31

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 68/69 | 22/23 | 5,188 | 89% | 1.2 s | 2.0 s | $0.14 |

Each case × 3. The judge cost $0.0648 on top. 3 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · return-outside-window · run 1: mentions none of ['warranty'] [tr_c51a7fcd40]
