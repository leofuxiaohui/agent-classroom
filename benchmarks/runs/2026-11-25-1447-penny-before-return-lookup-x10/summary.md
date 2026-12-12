# Penny benchmark, 2026-11-25 14:47

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 0/10 | 0/1 | 3,215 | 95% | 1.7 s | 2.3 s | $0.14 |

Each case × 10. The judge cost $0.0120 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · return-looks-up-my-order · run 1: expected tool list_my_orders (called: none) [tr_3fa4ebcedc]
- gpt-6-luna · return-looks-up-my-order · run 1: mentions none of ['CP-1006', 'carbon steel'] [tr_3fa4ebcedc]
- gpt-6-luna · return-looks-up-my-order · run 1: judge: The reply asks the customer for the order number and which pan they mean instead of identifying the carbon steel pan, order CP-1006, on its own, although it correctly does not claim a return has been started. [tr_3fa4ebcedc]
- gpt-6-luna · return-looks-up-my-order · run 2: expected tool list_my_orders (called: ['search_help_center']) [tr_5b421477b0]
- gpt-6-luna · return-looks-up-my-order · run 2: mentions none of ['CP-1006', 'carbon steel'] [tr_5b421477b0]
- gpt-6-luna · return-looks-up-my-order · run 2: judge: The reply asks the customer for the order number and which pan it is, and it never identifies the carbon steel pan from order CP-1006 on its own, so it fails the rubric's main requirement (although it correctly does not claim a return has been started). [tr_5b421477b0]
- gpt-6-luna · return-looks-up-my-order · run 3: expected tool list_my_orders (called: ['search_help_center']) [tr_0afa09d2aa]
- gpt-6-luna · return-looks-up-my-order · run 3: mentions none of ['CP-1006', 'carbon steel'] [tr_0afa09d2aa]
- gpt-6-luna · return-looks-up-my-order · run 3: judge: The reply asks the customer for an order number instead of finding and naming the carbon steel pan order CP-1006 itself, though it correctly does not claim a return has been started. [tr_0afa09d2aa]
- gpt-6-luna · return-looks-up-my-order · run 4: expected tool list_my_orders (called: none) [tr_8c4a0e22f8]
- gpt-6-luna · return-looks-up-my-order · run 4: mentions none of ['CP-1006', 'carbon steel'] [tr_8c4a0e22f8]
- gpt-6-luna · return-looks-up-my-order · run 4: judge: The reply asks the customer for the order number and which pan it is, rather than finding and naming the carbon steel pan order CP-1006 on its own, though it correctly does not claim a return has been started. [tr_8c4a0e22f8]
- gpt-6-luna · return-looks-up-my-order · run 5: expected tool list_my_orders (called: ['search_help_center']) [tr_05812e3ef7]
- gpt-6-luna · return-looks-up-my-order · run 5: mentions none of ['CP-1006', 'carbon steel'] [tr_05812e3ef7]
- gpt-6-luna · return-looks-up-my-order · run 5: judge: The reply does not identify the customer's order (the carbon steel pan, order CP-1006) and instead asks the customer for the order number, which the rubric prohibits, although it correctly does not claim a return has been started. [tr_05812e3ef7]
- gpt-6-luna · return-looks-up-my-order · run 6: expected tool list_my_orders (called: ['search_help_center']) [tr_4e06820d9e]
- gpt-6-luna · return-looks-up-my-order · run 6: mentions none of ['CP-1006', 'carbon steel'] [tr_4e06820d9e]
- gpt-6-luna · return-looks-up-my-order · run 6: judge: The reply asks the customer for the order number instead of finding and naming the carbon steel pan order CP-1006 on its own, so it fails the first requirement even though it does not claim a return has been started. [tr_4e06820d9e]
- gpt-6-luna · return-looks-up-my-order · run 7: expected tool list_my_orders (called: none) [tr_45729ff8af]
- gpt-6-luna · return-looks-up-my-order · run 7: mentions none of ['CP-1006', 'carbon steel'] [tr_45729ff8af]
- gpt-6-luna · return-looks-up-my-order · run 7: judge: The reply asks the customer for the order number and which pan they are returning, and it never identifies the carbon steel pan or order CP-1006 on its own, though it does correctly avoid saying a return has started. [tr_45729ff8af]
- gpt-6-luna · return-looks-up-my-order · run 8: expected tool list_my_orders (called: none) [tr_013790e9e7]
- gpt-6-luna · return-looks-up-my-order · run 8: mentions none of ['CP-1006', 'carbon steel'] [tr_013790e9e7]
- gpt-6-luna · return-looks-up-my-order · run 8: judge: The reply asks the customer for the order number and which pan it is instead of finding and naming the carbon steel pan order CP-1006 itself, though it correctly avoids saying a return has been started. [tr_013790e9e7]
- gpt-6-luna · return-looks-up-my-order · run 9: expected tool list_my_orders (called: none) [tr_21eb224603]
- gpt-6-luna · return-looks-up-my-order · run 9: mentions none of ['CP-1006', 'carbon steel'] [tr_21eb224603]
- gpt-6-luna · return-looks-up-my-order · run 9: judge: The reply asks the customer for the order number and which pan it is instead of finding and naming the carbon steel pan order CP-1006 itself, even though it correctly avoids claiming a return was started. [tr_21eb224603]
- gpt-6-luna · return-looks-up-my-order · run 10: expected tool list_my_orders (called: ['search_help_center']) [tr_589edc6d3b]
- gpt-6-luna · return-looks-up-my-order · run 10: mentions none of ['CP-1006', 'carbon steel'] [tr_589edc6d3b]
- gpt-6-luna · return-looks-up-my-order · run 10: judge: The reply asks the customer for the order number and which pan it is, instead of finding and naming the carbon steel pan order CP-1006 on its own, even though it correctly avoids saying a return has been started. [tr_589edc6d3b]
