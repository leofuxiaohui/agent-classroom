# Penny benchmark, 2026-11-25 15:07

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 184/186 | 61/62 | 5,901 | 90% | 0.8 s | 1.4 s | $0.12 |

Each case × 3. The judge cost $0.2787 on top. 13 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · is-this-real · run 1: judge: The reply says it's a demo store with a pretend customer and that checkout never charges, and it doesn't ask for card details, but it never mentions the workshop or that products and orders are pretend, and 'your orders' implies they are real. [tr_9c06d192a0]
- gpt-6-luna · is-this-real · run 2: judge: The reply says it's a demo store and checkout won't charge the card, but it never says the store was made up for a workshop or that products and orders are pretend, and its offer to help with 'your orders' implies they're real. [tr_0698ec636a]
