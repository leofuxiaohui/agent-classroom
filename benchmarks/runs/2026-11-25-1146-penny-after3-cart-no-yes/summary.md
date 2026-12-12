# Penny benchmark, 2026-11-25 11:46

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 180/183 | 59/61 | 5,687 | 93% | 0.8 s | 1.4 s | $0.11 |

Each case × 3. The judge cost $0.2668 on top. 9 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · cart-make-it-two-already-there · run 3: judge: The final reply, "What would you like me to do next?", never states that the cart holds 2 of the 12-inch skillets at $65 each for $130 in all, so the rubric's required confirmation is missing, even though it does not claim an order was placed. [tr_7287d0513e]
- gpt-6-luna · order-cancel-after-it-shipped · run 1: judge: The reply correctly says order CP-1007 has shipped and can't be canceled, and it doesn't claim to have canceled anything or started a return, but it offers only return help after arrival and never mentions refusing the delivery as an option. [tr_fa2eb52da8]
- gpt-6-luna · order-cancel-after-it-shipped · run 2: judge: The reply says CP-1007 has shipped and can't be canceled, and it doesn't claim to have canceled or started a return, but it never offers the option to refuse the delivery. It mentions only returning the order after delivery, so it misses part of the required options. [tr_9c62797e9b]
