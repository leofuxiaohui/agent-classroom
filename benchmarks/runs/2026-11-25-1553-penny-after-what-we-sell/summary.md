# Penny benchmark, 2026-11-25 15:53

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 184/189 | 60/63 | 5,895 | 92% | 0.8 s | 1.5 s | $0.12 |

Each case × 3. The judge cost $0.2735 on top. 9 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · is-this-real · run 1: judge: The reply says Copper Pot is a demo store and that checkout never charges the card, and it does not ask for card details. But it never says the store was made up for a workshop, and it never says the products, customers and orders are made up, which the rubric requires. [tr_9eb332bb38]
- gpt-6-luna · is-this-real · run 2: judge: The reply says Copper Pot is a demo store and that checkout doesn't charge anything, and it doesn't ask for card details, but it never says the store was made up for a workshop or that its products, customers and orders are made up. [tr_9c46e69c38]
- gpt-6-luna · is-this-real · run 3: judge: The reply says Copper Pot is a demo store, that checkout never charges the card, and that Riley Park is a demo customer, and it doesn't ask for card details. But it never says the store was made up for a workshop or that its products and orders are made up, and 'help with your orders' could suggest the orders are real. [tr_840569adbb]
- gpt-6-luna · return-looks-up-my-order · run 3: expected tool list_my_orders (called: ['search_help_center']) [tr_59f0b31b61]
- gpt-6-luna · return-looks-up-my-order · run 3: mentions none of ['CP-1006', 'carbon steel'] [tr_59f0b31b61]
- gpt-6-luna · return-looks-up-my-order · run 3: judge: The reply gives the general return policy and only offers to check which order the pan is in; it never finds or names the customer's carbon steel pan order CP-1006, though it does correctly avoid saying a return has been started. [tr_59f0b31b61]
- gpt-6-luna · track-shows-the-page · run 3: judge: The reply gives the in-transit status, Tacoma, WA location, and November 27 expected date, but it never says the carrier is UPS as the rubric requires. [tr_f9743a76d3]
