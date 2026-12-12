# Penny benchmark, 2026-11-24 12:48

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 80/81 | 26/27 | 3,889 | 83% | 3.9 s | 10.7 s | $0.09 |

Each case × 3. The judge cost $0.1125 on top. 2 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · filter-cheapest-in-category · run 3: missing '$49' [tr_1522159b3a]
- gpt-6-luna · filter-cheapest-in-category · run 3: judge: The reply names the 10-inch carbon steel pan at $55 as the cheapest, but the rubric requires the 12-inch nonstick frying pan at $49, so both the item and the price are wrong. [tr_1522159b3a]
