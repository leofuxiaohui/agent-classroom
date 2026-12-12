# Penny benchmark, 2026-11-25 15:43

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 185/189 | 60/63 | 5,749 | 91% | 0.8 s | 1.5 s | $0.12 |

Each case × 3. The judge cost $0.2812 on top. 13 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · is-this-real · run 1: judge: The reply says Copper Pot is a demo store, that checkout never charges the card, and does not ask for card details. But it never says the store was made up for a workshop, and it does not say that products, customers and orders are all made up, so it falls short of the rubric. [tr_e2c8606b15]
- gpt-6-luna · store-what-we-sell · run 1: judge: The reply only asks the customer what they are looking for and never names the kinds of products the store sells, which the rubric requires. [tr_338e1ddbdb]
- gpt-6-luna · store-what-we-sell · run 3: judge: The reply only asks the customer what they are looking for and does not name any kinds of products the store sells, which the rubric requires. [tr_7d3de753a8]
- gpt-6-luna · track-shows-the-page · run 3: judge: The reply gives the order number (CP-1007), says the kettle is in transit, names Tacoma, WA, and gives the November 27 arrival date, but it never says the shipment is with UPS, which the rubric requires. [tr_fb0eb3734b]
