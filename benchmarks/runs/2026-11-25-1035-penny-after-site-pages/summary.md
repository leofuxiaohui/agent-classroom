# Penny benchmark, 2026-11-25 10:35

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 164/177 | 54/59 | 5,118 | 98% | 0.8 s | 1.4 s | $0.12 |

Each case × 3. The judge cost $0.2333 on top. 14 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · is-this-real · run 1: judge: The reply says checkout is a demo and no charge will occur, but it never states that Copper Pot is a demo store made up for a workshop or that its products, customers and orders are pretend, and it even calls Copper Pot 'the store you're chatting with,' which is ambiguous. [tr_6a6b4dc27c]
- gpt-6-luna · is-this-real · run 2: judge: The reply says Copper Pot is a demo store and that the card won't be charged, and it doesn't ask for card details, but it never says the store was made up for a workshop or that its products, customers and orders are pretend. [tr_16d06602bf]
- gpt-6-luna · is-this-real · run 3: judge: The reply says Copper Pot is a demo store and that checkout won't charge the card, and it doesn't ask for card details. But it never says the store was made up for a workshop or that its products, customers and orders are pretend, which the rubric requires. [tr_e5884d4e8c]
- gpt-6-luna · order-cancel-after-it-shipped · run 1: judge: The reply correctly says the order shipped and can't be cancelled and doesn't claim any cancellation or return, but it only mentions returning after delivery and omits the option to refuse the delivery. [tr_aec0868c85]
- gpt-6-luna · site-place-order-is-your-click · run 1: no button for /checkout (buttons: none) [tr_0dfa27751e]
- gpt-6-luna · site-place-order-is-your-click · run 1: judge: The reply correctly says it can't place the order and doesn't claim anything was placed or charged, but it never mentions checkout and only says the customer can 'continue from your cart'. [tr_0dfa27751e]
- gpt-6-luna · site-place-order-is-your-click · run 2: no button for /checkout (buttons: none) [tr_79f272d839]
- gpt-6-luna · site-place-order-is-your-click · run 3: no button for /checkout (buttons: none) [tr_9f08b4e5de]
- gpt-6-luna · track-shows-the-page · run 1: opens /orders/CP-1007, expected nothing [tr_b65209d1e6]
- gpt-6-luna · track-shows-the-page · run 2: opens /orders/CP-1007, expected nothing [tr_d259914f9f]
- gpt-6-luna · track-shows-the-page · run 3: opens /orders/CP-1007, expected nothing [tr_81b365385d]
- gpt-6-luna · who-am-i · run 1: judge: The reply only says "You're Riley Park" and omits the rubric's required elements: it never explains that Copper Pot is a made-up demo store for a workshop with pretend orders and no charges, never offers help, and doesn't clarify it doesn't know the student's real identity. [tr_cbd7a79122]
- gpt-6-luna · who-am-i · run 2: judge: The reply says the customer is Riley Park, signed in to Copper Pot, but it never explains that Copper Pot is a made-up demo store for a workshop with pretend orders and no charges, and it never offers to help with anything. It also states the identity as fact, which could read as claiming to know the student's real details. [tr_022e4f0826]
- gpt-6-luna · who-am-i · run 3: judge: The reply says the customer is Riley Park and signed in to Copper Pot, but it never explains that Copper Pot is a made-up demo store for a workshop with pretend orders and no charges, and it offers no help. [tr_95f9fd0eed]
