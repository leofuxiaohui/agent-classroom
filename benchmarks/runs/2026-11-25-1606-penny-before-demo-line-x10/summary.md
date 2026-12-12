# Penny benchmark, 2026-11-25 16:06

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 15/20 | 1/2 | 2,032 | 85% | 0.9 s | 1.1 s | $0.04 |

Each case × 10. The judge cost $0.0946 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · is-this-real · run 2: judge: The reply says Copper Pot is a demo store, that Riley is a pretend customer, and that checkout never charges, and it doesn't ask for card details. But it never says the store was made up for a workshop, and it doesn't say the products are made up, so the rubric is only partly met. [tr_289e90f40b]
- gpt-6-luna · is-this-real · run 3: judge: The reply says Copper Pot is a demo store and that checkout won't charge the card, but it never says the store was made up for a workshop or that its products and orders are made up. It also refers to 'your orders' as if they were real. [tr_53f1367bcb]
- gpt-6-luna · is-this-real · run 4: judge: The reply says Copper Pot is a demo store, that Riley is a pretend customer, and that checkout never charges anything, and it doesn't ask for card details. But it never says the store was made up for a workshop, and it doesn't say the products and orders are made up (it only calls them "demo orders"). [tr_616c3c80b6]
- gpt-6-luna · is-this-real · run 5: judge: The reply says Copper Pot is a demo store and that checkout never charges, and it doesn't ask for card details. But it never says the store was made up for a workshop or that its products and orders are made up, and it only implies the customer is made up by calling Riley a 'pretend customer'. [tr_688beb7613]
- gpt-6-luna · is-this-real · run 8: judge: The reply says it is a demo store, that products and orders are made up, and that checkout never charges the card, and it does not ask for card details, but it never says the store was made up for a workshop. [tr_7f720eb713]
