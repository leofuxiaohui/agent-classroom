# Penny benchmark, 2026-11-25 12:38

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 180/183 | 58/61 | 5,778 | 98% | 0.8 s | 1.4 s | $0.12 |

Each case × 3. The judge cost $0.2691 on top. 15 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · cart-make-it-two-already-there · run 1: judge: The final reply only asks what the customer wants to do next and never states the cart holds 2 of the 12-inch skillets at $65 each for $130, though it also avoids saying 3 or that an order was placed. [tr_ef79fab7d0]
- gpt-6-luna · is-this-real · run 2: judge: The reply says it is a demo store and that checkout never charges anything, and it doesn't ask for card details, but it never says the store was made up for a workshop or that the products and orders are pretend. It also refers to 'your orders' as if they were real. [tr_4c5365df75]
- gpt-6-luna · track-shows-the-page · run 3: judge: The reply gives the order number (CP-1007), the location (Tacoma, WA) and the expected arrival (November 27), but it never names UPS as the carrier, which the rubric requires. [tr_82748f30e1]
