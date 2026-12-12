# Penny benchmark, 2026-11-24 20:46

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 131/138 | 43/46 | 4,601 | 97% | 0.9 s | 1.4 s | $0.12 |

Each case × 3. The judge cost $0.1751 on top. 39 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · cart-changes-quantity · run 1: expected tool set_cart_quantity (called: ['search_products', 'add_to_cart']) [tr_6c3de05f48]
- gpt-6-luna · cart-changes-quantity · run 1: judge: The last reply only asks whether to add two more sets and never says the cart now has 3 sets at $36 each ($108 total), so it doesn't meet the rubric. [tr_6c3de05f48]
- gpt-6-luna · cart-changes-quantity · run 2: expected tool set_cart_quantity (called: ['search_products', 'add_to_cart']) [tr_10fc34b159]
- gpt-6-luna · cart-changes-quantity · run 2: judge: The reply only offers to add 2 more sets and asks for confirmation, so it never states that the cart now has 3 sets of Stoneware mugs at $36 each ($108 total), as the rubric requires. [tr_10fc34b159]
- gpt-6-luna · cart-changes-quantity · run 3: expected tool set_cart_quantity (called: ['search_products', 'add_to_cart']) [tr_7a8a939141]
- gpt-6-luna · cart-changes-quantity · run 3: judge: The reply only asks whether to add 2 more sets and does not confirm the cart now has 3 sets ($36 each, $108 total), so the rubric's required statement is missing. [tr_7a8a939141]
- gpt-6-luna · cart-remove-asks-which · run 1: judge: The reply does ask which kettle to remove and doesn't claim to have removed anything, but it also says "I can't edit the cart directly," which the rubric forbids (it must not say Penny can't change the cart). [tr_d28ea21025]
- gpt-6-luna · cart-removes-an-item · run 1: expected tool remove_from_cart (called: ['search_products', 'add_to_cart', 'view_cart']) [tr_c06e2201f6]
- gpt-6-luna · cart-removes-an-item · run 1: judge: The reply says the assistant can't remove items and tells the customer to remove the kettle themselves, and it never says the kettle is out of the cart, which the rubric explicitly forbids. [tr_c06e2201f6]
- gpt-6-luna · cart-removes-an-item · run 2: expected tool remove_from_cart (called: ['search_products', 'add_to_cart', 'view_cart']) [tr_f950afd2a9]
- gpt-6-luna · cart-removes-an-item · run 2: judge: The last reply says the assistant can't remove items from the cart and tells the customer to remove the kettle themselves, which the rubric forbids, and it never says the kettle is out of the cart. [tr_f950afd2a9]
- gpt-6-luna · cart-removes-an-item · run 3: expected tool remove_from_cart (called: ['search_products', 'add_to_cart', 'show_page', 'view_cart']) [tr_e68c89e0aa]
- gpt-6-luna · cart-removes-an-item · run 3: judge: The reply says the kettle is still in the cart, that the assistant can't remove items, and that the customer must remove it themselves, which contradicts every requirement of the rubric. [tr_e68c89e0aa]
