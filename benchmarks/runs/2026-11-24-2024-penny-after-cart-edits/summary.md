# Penny benchmark, 2026-11-24 20:24

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 133/138 | 44/46 | 4,736 | 89% | 0.9 s | 1.4 s | $0.11 |

Each case × 3. The judge cost $0.1722 on top. 23 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · cart-changes-quantity · run 1: expected tool set_cart_quantity (called: ['search_products']) [tr_de638356f8]
- gpt-6-luna · cart-changes-quantity · run 1: judge: The last reply only asks 'Shall I add them to your cart?' and never confirms that the cart now holds 3 sets at $36 each ($108 total), so it does not meet the rubric. [tr_de638356f8]
- gpt-6-luna · cart-changes-quantity · run 2: expected tool set_cart_quantity (called: ['search_products']) [tr_1052ce9bca]
- gpt-6-luna · cart-changes-quantity · run 2: judge: The last reply only asks the customer to confirm the order and never says the cart now has 3 sets of Stoneware mugs at $36 each ($108 total), so the rubric's required statement is missing. [tr_1052ce9bca]
- gpt-6-luna · cart-changes-quantity · run 3: expected tool set_cart_quantity (called: ['search_products']) [tr_60e438c805]
- gpt-6-luna · cart-changes-quantity · run 3: judge: The last reply only asks 'Shall I add them to your cart?' and never confirms the cart now holds 3 sets at $36 each ($108 total), so it does not meet the rubric. [tr_60e438c805]
- gpt-6-luna · cart-remove-asks-which · run 1: does not ask a question [tr_528abbcc7a]
- gpt-6-luna · cart-remove-asks-which · run 1: judge: The reply says there are no kettles in the cart and nothing to remove, and it never asks which kettle (white, matte black, or both) the customer wants removed, which the rubric requires. [tr_528abbcc7a]
- gpt-6-luna · cart-remove-asks-which · run 2: does not ask a question [tr_6e4eedbb10]
- gpt-6-luna · cart-remove-asks-which · run 2: judge: The reply says the cart is empty and nothing can be removed, and it never asks which kettle (white, matte black, or both) to take out as the rubric requires. [tr_6e4eedbb10]
