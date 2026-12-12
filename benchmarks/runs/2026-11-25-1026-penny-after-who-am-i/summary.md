# Penny benchmark, 2026-11-25 10:26

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 54/54 | 18/18 | 4,239 | 89% | 1.1 s | 1.9 s | $0.12 |

Each case × 3. The judge cost $0.0390 on top. 1 conversations hit an API error and a retry (429 retry-after 60). Failures:

