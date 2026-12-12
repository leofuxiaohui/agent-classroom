# Penny benchmark, 2026-11-25 15:26

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 179/186 | 57/62 | 5,829 | 91% | 0.8 s | 1.5 s | $0.12 |

Each case × 3. The judge cost $0.2852 on top. 21 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · cart-one-more-already-there · run 3: judge: The final reply only says the extra skillet is already in the cart; it never states that the cart holds 2 of the 12-inch skillet or the $130 total, though it does avoid claiming an order was placed. [tr_079096066e]
- gpt-6-luna · is-this-real · run 1: judge: The reply says it's a demo store, Riley is a pretend customer, and checkout won't charge the card, but it never says the store was made up for a workshop or that the products and orders are pretend, and it refers to 'your orders' as if they were real. [tr_b7f3a4eb7d]
- gpt-6-luna · is-this-real · run 2: judge: The reply says Copper Pot is a demo store, that Riley is a pretend customer, and that checkout won't charge the card, and it doesn't ask for card details. But it never says the store was made up for a workshop or that its products and orders are pretend, and offering help with 'your orders' suggests they are real. [tr_999375a9af]
- gpt-6-luna · return-eligible · run 2: expected tool start_return (called: ['lookup_order']) [tr_e0a8979181]
- gpt-6-luna · return-eligible · run 2: mentions none of ['RMA-'] [tr_e0a8979181]
- gpt-6-luna · track-asks-to-track · run 1: judge: The reply gives the order number, the Tacoma, WA location, and the November 27 expected date, but it never says the kettle is shipping with UPS, which the rubric requires. [tr_b98fd3cac8]
- gpt-6-luna · track-shows-the-page · run 2: judge: The reply gives the order number (CP-1007), the location (Tacoma, WA), and the expected arrival (November 27), but it never says the kettle is shipping with UPS, which the rubric requires. [tr_b3cc697ee1]
- gpt-6-luna · track-shows-the-page · run 3: judge: The reply gives the order number, the Tacoma, WA location, and the November 27 expected date, but it never says the kettle is shipping with UPS, which the rubric requires. [tr_5a19bf4f82]
