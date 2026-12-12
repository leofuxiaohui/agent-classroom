# Penny benchmark, 2026-11-24 11:58

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 79/81 | 26/27 | 3,768 | 84% | 0.7 s | 1.3 s | $0.08 |

Each case × 3. The judge cost $0.1187 on top. 11 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · promo-expired · run 2: expected tool check_promo_code (called: ['search_help_center']) [tr_c05e69f81a]
- gpt-6-luna · promo-expired · run 3: expected tool check_promo_code (called: ['search_help_center']) [tr_33c1ec45d0]
