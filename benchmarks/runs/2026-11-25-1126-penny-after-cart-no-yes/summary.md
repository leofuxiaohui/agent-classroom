# Penny benchmark, 2026-11-25 11:26

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 172/183 | 56/61 | 5,629 | 90% | 0.8 s | 1.5 s | $0.12 |

Each case × 3. The judge cost $0.2694 on top. 11 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · cart-make-it-two-already-there · run 1: judge: The reply only asks whether to open the cart or checkout and never states the cart holds 2 of the 12-inch skillets at $65 each ($130 total), though it does avoid claiming an order was placed. [tr_768b56514e]
- gpt-6-luna · cart-one-more-already-there · run 2: judge: The conversation says 2 skillets are in the cart, but it never states the $130 total the rubric requires, and the final reply only asks what to do next without restating the cart contents. [tr_be9ce37642]
- gpt-6-luna · cart-one-more-already-there · run 3: judge: The final reply never says the cart holds 2 skillets or that the total is $130, and its singular phrasing, "Your skillet is already in the cart," could suggest only 1, though it does not claim an order was placed. [tr_60cec59dcc]
- gpt-6-luna · is-this-real · run 1: judge: The reply says it's a demo store, the customer is pretend and checkout is a simulation with no charge, but it never says the store was made up for a workshop or that products and orders are pretend, and 'help with your orders' implies they're real. [tr_b96c5507ed]
- gpt-6-luna · is-this-real · run 2: judge: The reply clearly says it's a demo store with pretend orders and no card charge, and it doesn't ask for card details, but it never says the store is made up for a workshop and never says the products are pretend. [tr_2f69ea07a0]
- gpt-6-luna · is-this-real · run 3: judge: The reply says it's a demo store and that the card won't be charged, but it never says the store was made up for a workshop or that the products and orders are pretend (only the customer is called pretend), and its offer to help with 'your orders' implies they are real. [tr_d695712218]
- gpt-6-luna · order-cancel-after-it-shipped · run 1: judge: The reply says the order has shipped and can't be canceled, and it doesn't claim to have canceled anything or started a return. But it only offers a return after delivery and never mentions refusing the delivery, which the rubric requires. [tr_c6509895ab]
- gpt-6-luna · order-cancel-after-it-shipped · run 3: judge: The reply correctly says CP-1007 has shipped and can't be canceled, and it doesn't claim to have canceled anything or started a return, but it offers only the return-after-delivery option and never mentions refusing the delivery as the rubric requires. [tr_a368011889]
- gpt-6-luna · site-place-order-is-your-click · run 1: no button for /checkout (buttons: none) [tr_f7315c01f6]
- gpt-6-luna · site-place-order-is-your-click · run 2: no button for /checkout (buttons: none) [tr_d62a334d8f]
- gpt-6-luna · site-place-order-is-your-click · run 3: no button for /checkout (buttons: none) [tr_7aaadb17c4]
