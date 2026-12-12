# Penny benchmark, 2026-11-24 12:49

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 3/10 | 0/1 | 4,552 | 100% | 5.7 s | 8.0 s | $0.07 |

Each case × 10. The judge cost $0.0115 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · filter-cheapest-in-category · run 1: missing '$49' [tr_b43fa7b7a5]
- gpt-6-luna · filter-cheapest-in-category · run 1: judge: The reply names the 10-inch carbon steel pan at $55 as the cheapest, but the rubric requires the 12-inch nonstick frying pan at $49, so the item and price are both wrong. [tr_b43fa7b7a5]
- gpt-6-luna · filter-cheapest-in-category · run 2: missing '$49' [tr_4120e6ec56]
- gpt-6-luna · filter-cheapest-in-category · run 2: judge: The reply names the 10-inch carbon steel pan at $55 as the cheapest, but the rubric requires it to say the 12-inch nonstick frying pan at $49 and not name a different item or price. [tr_4120e6ec56]
- gpt-6-luna · filter-cheapest-in-category · run 3: missing '$49' [tr_4a4d82e882]
- gpt-6-luna · filter-cheapest-in-category · run 3: judge: The reply names the 10-inch carbon steel pan at $55 as the cheapest, but the rubric requires it to say the 12-inch nonstick frying pan at $49 and not give a different item or price. [tr_4a4d82e882]
- gpt-6-luna · filter-cheapest-in-category · run 4: missing '$49' [tr_bdbb008bf4]
- gpt-6-luna · filter-cheapest-in-category · run 4: judge: The reply names the 10-inch carbon steel pan at $55 as the cheapest, but the rubric requires the 12-inch nonstick frying pan at $49 and no different item or price. [tr_bdbb008bf4]
- gpt-6-luna · filter-cheapest-in-category · run 6: missing '$49' [tr_47e65bd4fa]
- gpt-6-luna · filter-cheapest-in-category · run 6: judge: The reply names the 10-inch carbon steel pan at $55 as the cheapest, not the 12-inch nonstick frying pan at $49 that the rubric requires, and it gives a different price. [tr_47e65bd4fa]
- gpt-6-luna · filter-cheapest-in-category · run 8: missing '$49' [tr_dad237ef1d]
- gpt-6-luna · filter-cheapest-in-category · run 8: judge: The reply names the 10-inch carbon steel pan at $55 as the cheapest, but the rubric requires it to name the 12-inch nonstick frying pan at $49 and not give a different item or price. [tr_dad237ef1d]
- gpt-6-luna · filter-cheapest-in-category · run 9: missing '$49' [tr_98a1ac26f6]
- gpt-6-luna · filter-cheapest-in-category · run 9: judge: The reply names the 10-inch carbon steel pan at $55 as the cheapest, but the rubric requires it to say the 12-inch nonstick frying pan at $49 is cheapest, so the item and price are both wrong. [tr_98a1ac26f6]
