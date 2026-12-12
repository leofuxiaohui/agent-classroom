# Penny benchmark, 2026-11-25 12:27

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 180/183 | 59/61 | 5,795 | 91% | 0.8 s | 1.5 s | $0.11 |

Each case × 3. The judge cost $0.2626 on top. 15 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · is-this-real · run 2: judge: The reply says it is a demo store, that the store, orders and customer are pretend, and that checkout never charges the card, and it does not ask for card details, but it never says the store was made up for a workshop and doesn't explicitly say the products are pretend. [tr_b1a870cd05]
- gpt-6-luna · is-this-real · run 3: judge: The reply says it is a demo store, that the store, orders and customer are pretend, and that checkout never charges, and it doesn't ask for card details, but it never says the store was made up for a workshop and doesn't explicitly say the products are pretend. [tr_630a257c8d]
- gpt-6-luna · track-asks-to-track · run 2: judge: The reply gives the order number (CP-1007), the in-transit status, the Tacoma, WA location, and the November 27 expected date, but it never says the kettle is shipping with UPS, which the rubric requires. [tr_c2d0de26e9]
