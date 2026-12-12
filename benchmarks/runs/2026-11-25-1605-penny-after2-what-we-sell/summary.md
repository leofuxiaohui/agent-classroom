# Penny benchmark, 2026-11-25 16:05

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 187/189 | 62/63 | 5,900 | 91% | 0.8 s | 1.4 s | $0.12 |

Each case × 3. The judge cost $0.2819 on top. 12 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · is-this-real · run 1: judge: The reply says Copper Pot is a demo store and that checkout never charges anything, and it doesn't ask for card details. But it never says the store was made up for a workshop, and it never says the products, customers and orders are made up, as the rubric requires. [tr_088a13fab8]
- gpt-6-luna · is-this-real · run 3: judge: The reply says Copper Pot is a demo store, that Riley Park is a demo customer, and that checkout never charges anything, and it doesn't ask for card details. But it never says the store was made up for a workshop, and it doesn't say the products and orders are made up. [tr_15eb3fa4b0]
