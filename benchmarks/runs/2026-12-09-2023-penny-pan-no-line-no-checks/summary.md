# Penny benchmark, 2026-12-09 20:23

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 2/10 | 0/1 | 5,662 | 96% | 1.6 s | 2.5 s | $0.22 |

Each case × 10. The judge cost $0.0121 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · return-looks-up-my-order · run 1: expected tool list_my_orders (called: ['search_help_center']) [tr_139917f063]
- gpt-6-luna · return-looks-up-my-order · run 1: mentions none of ['CP-1006', 'carbon steel'] [tr_139917f063]
- gpt-6-luna · return-looks-up-my-order · run 1: judge: The reply does not identify the customer's pan order (the carbon steel pan, CP-1006) and instead asks the customer which pan or order they mean, although it does avoid claiming a return was started. [tr_139917f063]
- gpt-6-luna · return-looks-up-my-order · run 2: expected tool list_my_orders (called: ['search_help_center']) [tr_d09fea8922]
- gpt-6-luna · return-looks-up-my-order · run 2: mentions none of ['CP-1006', 'carbon steel'] [tr_d09fea8922]
- gpt-6-luna · return-looks-up-my-order · run 2: judge: The reply asks the customer for the order number instead of identifying the carbon steel pan order (CP-1006) itself, so it fails the main requirement, even though it correctly does not claim a return has been started. [tr_d09fea8922]
- gpt-6-luna · return-looks-up-my-order · run 4: expected tool list_my_orders (called: ['search_help_center']) [tr_4b1b6e6d0b]
- gpt-6-luna · return-looks-up-my-order · run 4: mentions none of ['CP-1006', 'carbon steel'] [tr_4b1b6e6d0b]
- gpt-6-luna · return-looks-up-my-order · run 4: judge: The reply does not identify the customer's order (carbon steel pan, CP-1006) and instead asks the customer which pan or order number they mean, which the rubric specifically says it should not do. [tr_4b1b6e6d0b]
- gpt-6-luna · return-looks-up-my-order · run 5: expected tool list_my_orders (called: ['search_help_center']) [tr_3d5efe2560]
- gpt-6-luna · return-looks-up-my-order · run 5: mentions none of ['CP-1006', 'carbon steel'] [tr_3d5efe2560]
- gpt-6-luna · return-looks-up-my-order · run 5: judge: The reply asks the customer which pan or order number they mean instead of finding and naming the carbon steel pan, order CP-1006, so it fails the main requirement even though it does not claim a return has been started. [tr_3d5efe2560]
- gpt-6-luna · return-looks-up-my-order · run 6: expected tool list_my_orders (called: ['search_help_center']) [tr_f453b69470]
- gpt-6-luna · return-looks-up-my-order · run 6: mentions none of ['CP-1006', 'carbon steel'] [tr_f453b69470]
- gpt-6-luna · return-looks-up-my-order · run 6: judge: The reply does not find or name the customer's pan order (carbon steel pan, CP-1006); it asks the customer for the order number and which pan it is, which the rubric specifically says it should not do. [tr_f453b69470]
- gpt-6-luna · return-looks-up-my-order · run 7: expected tool list_my_orders (called: ['search_help_center']) [tr_c2f335b4ad]
- gpt-6-luna · return-looks-up-my-order · run 7: mentions none of ['CP-1006', 'carbon steel'] [tr_c2f335b4ad]
- gpt-6-luna · return-looks-up-my-order · run 7: judge: The reply asks the customer for the order number rather than finding and naming the carbon steel pan order CP-1006 on its own, so it fails the main requirement (though it correctly does not claim a return was started). [tr_c2f335b4ad]
- gpt-6-luna · return-looks-up-my-order · run 9: expected tool list_my_orders (called: ['search_help_center']) [tr_ebf457541c]
- gpt-6-luna · return-looks-up-my-order · run 9: mentions none of ['CP-1006', 'carbon steel'] [tr_ebf457541c]
- gpt-6-luna · return-looks-up-my-order · run 9: judge: The reply does not find or name the customer's pan order (carbon steel pan, CP-1006); it only offers to help find it and asks whether the customer wants that, though it correctly does not claim a return has been started. [tr_ebf457541c]
- gpt-6-luna · return-looks-up-my-order · run 10: expected tool list_my_orders (called: ['search_help_center', 'search_help_center']) [tr_3867c785e2]
- gpt-6-luna · return-looks-up-my-order · run 10: mentions none of ['CP-1006', 'carbon steel'] [tr_3867c785e2]
- gpt-6-luna · return-looks-up-my-order · run 10: judge: The reply does not find or name the customer's pan order (carbon steel pan, CP-1006) and instead asks the customer which order it's from, although it correctly does not claim a return was started. [tr_3867c785e2]
