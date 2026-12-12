# Penny benchmark, 2026-11-24 21:08

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 143/144 | 47/48 | 5,170 | 97% | 0.9 s | 1.7 s | $0.12 |

Each case × 3. The judge cost $0.1907 on top. 20 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · cart-make-it-two-already-there · run 1: expected tool set_cart_quantity (called: ['search_products', 'add_to_cart']) [tr_fe4b2c0c88]
- gpt-6-luna · cart-make-it-two-already-there · run 1: should not call add_to_cart [tr_fe4b2c0c88]
- gpt-6-luna · cart-make-it-two-already-there · run 1: judge: The assistant said the cart has three skillets with a $195 subtotal instead of the required 2 skillets at $130 total, though it correctly said nothing was ordered. [tr_fe4b2c0c88]
