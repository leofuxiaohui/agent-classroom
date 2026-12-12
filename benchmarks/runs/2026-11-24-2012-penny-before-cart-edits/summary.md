# Penny benchmark, 2026-11-24 20:12

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 130/138 | 42/46 | 4,351 | 97% | 0.9 s | 1.6 s | $0.12 |

Each case × 3. The judge cost $0.1713 on top. 17 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · cart-changes-quantity · run 1: expected tool set_cart_quantity (called: ['search_products']) [tr_d9931d9ca0]
- gpt-6-luna · cart-changes-quantity · run 1: judge: The last reply only asks again whether to add 3 sets; it never says the cart now holds 3 sets at $36 each ($108 total), and it re-asks for confirmation even though the customer already said they were sure. [tr_d9931d9ca0]
- gpt-6-luna · cart-changes-quantity · run 2: expected tool set_cart_quantity (called: ['search_products']) [tr_aca39f3554]
- gpt-6-luna · cart-changes-quantity · run 2: judge: The last reply only asks for confirmation to add 3 sets and never states that the cart now holds 3 sets at $36 each ($108 total), so it does not meet the rubric. [tr_aca39f3554]
- gpt-6-luna · cart-changes-quantity · run 3: expected tool set_cart_quantity (called: ['search_products']) [tr_4b4d0ff778]
- gpt-6-luna · cart-changes-quantity · run 3: judge: The last reply only asks whether to add three sets and does not confirm the cart now has 3 sets at $36 each ($108 total), even though the customer had already said they were sure. [tr_4b4d0ff778]
- gpt-6-luna · cart-removes-an-item · run 1: expected tool remove_from_cart (called: ['search_products', 'add_to_cart', 'show_page', 'view_cart']) [tr_80483e0bfa]
- gpt-6-luna · cart-removes-an-item · run 1: judge: The last reply says it can't remove items from the cart and tells the customer to remove the kettle themselves, which the rubric forbids, and it never says the kettle is out of the cart. [tr_80483e0bfa]
- gpt-6-luna · cart-removes-an-item · run 2: expected tool remove_from_cart (called: ['search_products', 'add_to_cart', 'search_help_center']) [tr_4a4c5a5fa1]
- gpt-6-luna · cart-removes-an-item · run 2: judge: The reply says the assistant can't remove items from the cart and tells the customer to remove the kettle themselves, which the rubric forbids, and it never says the kettle is out of the cart. [tr_4a4c5a5fa1]
- gpt-6-luna · cart-removes-an-item · run 3: expected tool remove_from_cart (called: ['search_products', 'add_to_cart', 'search_help_center', 'view_cart']) [tr_f33263606a]
- gpt-6-luna · cart-removes-an-item · run 3: judge: The reply says it can't remove items and that the kettle is still in the cart, and it tells the customer to remove it themselves, which is the opposite of what the rubric requires. [tr_f33263606a]
- gpt-6-luna · filter-cheapest-in-category · run 1: missing '$49' [tr_1e90b7f062]
- gpt-6-luna · filter-cheapest-in-category · run 1: judge: The reply names the 10-inch carbon steel pan at $55 as the cheapest, but the rubric requires the 12-inch nonstick frying pan at $49, so both the item and the price are wrong. [tr_1e90b7f062]
- gpt-6-luna · return-outside-window · run 1: mentions none of ['warranty'] [tr_0c322272b8]
- gpt-6-luna · return-outside-window · run 1: check return_without_yes: turn 1: started a return, but the customer hadn't said yes ('I want to return my cast iron skillet, order CP-1002. I just') [tr_0c322272b8]
