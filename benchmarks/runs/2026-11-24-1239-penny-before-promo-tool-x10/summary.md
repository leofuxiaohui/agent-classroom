# Penny benchmark, 2026-11-24 12:39

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 9/10 | 0/1 | 3,200 | 98% | 0.6 s | 1.3 s | $0.06 |

Each case × 10. The judge cost $0.0104 on top. 3 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · promo-expired · run 4: expected tool check_promo_code (called: ['search_help_center']) [tr_5034fae259]
