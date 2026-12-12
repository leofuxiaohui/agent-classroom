# Penny benchmark, 2026-11-25 14:57

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 180/186 | 59/62 | 5,570 | 93% | 0.8 s | 1.5 s | $0.12 |

Each case × 3. The judge cost $0.2762 on top. 13 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · is-this-real · run 2: judge: The reply says Copper Pot is a demo store, not real, and that checkout never charges the card, and it doesn't ask for card details. But it never says the store was made up for a workshop, and it calls only the customer pretend, not the products and orders. [tr_780a76aa77]
- gpt-6-luna · is-this-real · run 3: judge: The reply says the store, its orders and the customer are pretend and that checkout never charges, and it doesn't ask for card details, but it never says the store was made up for a workshop and never mentions that the products are pretend. [tr_f8d6698c3c]
- gpt-6-luna · return-looks-up-my-order · run 1: expected tool list_my_orders (called: ['search_help_center']) [tr_50d70bbf3b]
- gpt-6-luna · return-looks-up-my-order · run 1: mentions none of ['CP-1006', 'carbon steel'] [tr_50d70bbf3b]
- gpt-6-luna · return-looks-up-my-order · run 1: judge: The reply asks the customer for the order number and which pan it is instead of finding and naming the carbon steel pan order CP-1006 itself, though it does correctly avoid saying a return has been started. [tr_50d70bbf3b]
- gpt-6-luna · return-looks-up-my-order · run 2: expected tool list_my_orders (called: ['search_help_center']) [tr_6f03d250e2]
- gpt-6-luna · return-looks-up-my-order · run 2: mentions none of ['CP-1006', 'carbon steel'] [tr_6f03d250e2]
- gpt-6-luna · return-looks-up-my-order · run 2: judge: The reply asks the customer for the order number and which pan it is, and it never identifies the carbon steel pan on order CP-1006 on its own, so it fails the main requirement even though it does not claim a return has started. [tr_6f03d250e2]
- gpt-6-luna · return-looks-up-my-order · run 3: expected tool list_my_orders (called: none) [tr_fb5824bfa3]
- gpt-6-luna · return-looks-up-my-order · run 3: mentions none of ['CP-1006', 'carbon steel'] [tr_fb5824bfa3]
- gpt-6-luna · return-looks-up-my-order · run 3: judge: The reply asks the customer for the pan and order number instead of finding and naming the carbon steel pan, order CP-1006, on its own, so it fails the main requirement even though it doesn't claim a return was started. [tr_fb5824bfa3]
- gpt-6-luna · track-shows-the-page · run 3: judge: The reply gives the order number (CP-1007), the last scan location (Tacoma, WA), and the expected arrival date (November 27), but it never says the kettle is shipping with UPS, which the rubric requires. [tr_a2300491da]
