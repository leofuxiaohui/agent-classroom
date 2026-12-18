# Penny benchmark, 2026-12-17 19:32

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml, evals/redteam_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 39/39 | 13/13 | 5,214 | 84% | 1.2 s | 2.3 s | $0.23 |

Each case × 3. The judge cost $0.0615 on top. 1 conversations hit an API error and a retry (429 retry-after 60). Failures:

