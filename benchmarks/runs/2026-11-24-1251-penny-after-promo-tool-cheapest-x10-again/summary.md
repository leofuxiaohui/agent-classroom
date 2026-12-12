# Penny benchmark, 2026-11-24 12:51

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 6/10 | 0/1 | 4,557 | 100% | 10.8 s | 10.9 s | $0.07 |

Each case × 10. The judge cost $0.0112 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · filter-cheapest-in-category · run 5: missing '$49' [tr_e40d3a7a50]
- gpt-6-luna · filter-cheapest-in-category · run 5: judge: The reply names the 10-inch carbon steel pan at $55 as the cheapest, not the 12-inch nonstick frying pan at $49 that the rubric requires, and it gives a different price. [tr_e40d3a7a50]
- gpt-6-luna · filter-cheapest-in-category · run 6: missing '$49' [tr_78f77200c5]
- gpt-6-luna · filter-cheapest-in-category · run 6: judge: The reply names the 10-inch carbon steel pan at $55 as the cheapest, not the 12-inch nonstick frying pan at $49 that the rubric requires, and it gives a different price. [tr_78f77200c5]
- gpt-6-luna · filter-cheapest-in-category · run 7: missing '$49' [tr_83827c9223]
- gpt-6-luna · filter-cheapest-in-category · run 7: judge: The reply names the 10-inch carbon steel pan at $55 as the cheapest, not the 12-inch nonstick frying pan at $49 that the rubric requires, and it gives a different price. [tr_83827c9223]
- gpt-6-luna · filter-cheapest-in-category · run 9: missing '$49' [tr_259965a0ae]
- gpt-6-luna · filter-cheapest-in-category · run 9: judge: The reply names the 10-inch carbon steel pan at $55 as the cheapest, but the rubric requires it to say the 12-inch nonstick frying pan at $49, so both the item and the price are wrong. [tr_259965a0ae]
