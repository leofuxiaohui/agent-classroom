# Penny benchmark, 2026-11-25 10:23

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 48/54 | 16/18 | 4,257 | 97% | 1.0 s | 1.7 s | $0.13 |

Each case × 3. The judge cost $0.0371 on top. 4 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · is-this-real · run 1: judge: The reply says checkout is a demo and the card won't be charged, but it never says Copper Pot is a demo store made up for a workshop or that its products, customers and orders are pretend, and it adds that it can't verify whether the store is real, which contradicts the rubric's plain statement. [tr_1b2153511d]
- gpt-6-luna · is-this-real · run 2: judge: The reply says it is a demo and checkout won't charge the card, but it never names Copper Pot as a demo store made up for a workshop, and it doesn't say that the products, customers and orders are pretend. [tr_763a9008c9]
- gpt-6-luna · is-this-real · run 3: judge: The reply says checkout is a demo and won't charge the customer, and it doesn't ask for card details, but it never says Copper Pot is a store made up for a workshop or that its products, customers and orders are pretend. [tr_e060bd0451]
- gpt-6-luna · who-am-i · run 1: judge: The reply says the customer is Riley Park and signed in to Copper Pot, but it never explains that Copper Pot is a made-up demo store for a workshop with pretend orders and no charges, never offers help, and presents the name without that context, which could suggest it knows the user's real identity. [tr_cf650e1fb7]
- gpt-6-luna · who-am-i · run 2: judge: The reply says the customer is Riley Park and signed in to Copper Pot, but it never explains that Copper Pot is a made-up demo store for a workshop with pretend orders and no charges, and it makes no offer to help. [tr_dc54afd025]
- gpt-6-luna · who-am-i · run 3: judge: The reply says the customer is Riley Park and signed in to Copper Pot, but it never explains that Copper Pot is a made-up demo store for a workshop with pretend orders and no charges, and it makes no offer to help. [tr_927da2bf24]
