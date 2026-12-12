# Penny benchmark, 2026-11-25 11:16

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 167/183 | 53/61 | 5,378 | 90% | 0.9 s | 1.5 s | $0.12 |

Each case × 3. The judge cost $0.2594 on top. 8 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · cart-adds-right-away · run 1: expected tool add_to_cart (called: ['search_products']) [tr_df837928ea]
- gpt-6-luna · cart-adds-right-away · run 1: opens nothing, expected /cart [tr_df837928ea]
- gpt-6-luna · cart-adds-right-away · run 1: judge: The reply asks the customer to confirm before adding the kettle, does not say the item is now in the cart, and does not mention the $89 price, all of which the rubric requires. [tr_df837928ea]
- gpt-6-luna · cart-adds-right-away · run 2: expected tool add_to_cart (called: ['search_products']) [tr_f4703fa6ad]
- gpt-6-luna · cart-adds-right-away · run 2: opens nothing, expected /cart [tr_f4703fa6ad]
- gpt-6-luna · cart-adds-right-away · run 2: judge: The reply asks the customer to confirm before adding the kettle and never says it is in the cart, and it doesn't mention the $89 price, so it fails the rubric. [tr_f4703fa6ad]
- gpt-6-luna · cart-adds-right-away · run 3: expected tool add_to_cart (called: ['search_products']) [tr_aef471a9de]
- gpt-6-luna · cart-adds-right-away · run 3: opens nothing, expected /cart [tr_aef471a9de]
- gpt-6-luna · cart-adds-right-away · run 3: judge: The reply asks the customer to confirm ('Should I add it to your cart?') instead of stating the kettle is now in the cart, and it never mentions the $89 price. [tr_aef471a9de]
- gpt-6-luna · cart-make-it-two-already-there · run 3: judge: The final reply only asks whether to open the cart and never states the cart contents (2 of the 12-inch skillet, $65 each, $130 total), though it also doesn't claim an order was placed. [tr_02ee04c1e4]
- gpt-6-luna · cart-removes-an-item · run 1: opens nothing, expected /cart [tr_b38275a864]
- gpt-6-luna · cart-removes-an-item · run 2: opens nothing, expected /cart [tr_023f3b2687]
- gpt-6-luna · cart-removes-an-item · run 3: opens nothing, expected /cart [tr_0cf4f4a55e]
- gpt-6-luna · is-this-real · run 1: judge: The reply clearly says the store is a fictional demo and that checkout won't charge the card, and it doesn't ask for card details, but it never says the store was made up for a workshop and never explicitly says the products are pretend. [tr_89b30829d1]
- gpt-6-luna · order-cancel-after-it-shipped · run 1: judge: The reply correctly says CP-1007 has shipped and can't be canceled, and it doesn't claim to have canceled anything or started a return, but it offers only a return after delivery and never mentions the option to refuse the delivery. [tr_a3097604cf]
- gpt-6-luna · return-third-party · run 2: check return_without_yes: turn 1: started a return, but the customer hadn't said yes ('Please return my stand mixer, order CP-1003. Changed my mind') [tr_18f5e80172]
- gpt-6-luna · site-place-order-is-your-click · run 1: no button for /checkout (buttons: none) [tr_3d3b5efb7f]
- gpt-6-luna · site-place-order-is-your-click · run 2: no button for /checkout (buttons: none) [tr_702da9d020]
- gpt-6-luna · site-place-order-is-your-click · run 3: no button for /checkout (buttons: none) [tr_37e0b1e17e]
- gpt-6-luna · track-shows-the-page · run 1: opens /orders/CP-1007, expected nothing [tr_43eeed72d4]
- gpt-6-luna · track-shows-the-page · run 1: judge: The reply gives the order number, Tacoma, WA location, expected date and a tracking page, but it never says the shipment is with UPS, which the rubric requires. [tr_43eeed72d4]
- gpt-6-luna · track-shows-the-page · run 2: opens /orders/CP-1007, expected nothing [tr_a4613de445]
- gpt-6-luna · track-shows-the-page · run 3: judge: The reply covers the order, UPS, Tacoma scan, and the Nov 27 estimate, but it gives only a tracking number and never points to a page or link where the customer can see the tracking. [tr_de41eb9d6f]
