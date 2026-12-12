# Penny benchmark, 2026-11-30 21:29

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 68/69 | 22/23 | 5,285 | 98% | 1.1 s | 1.8 s | $0.14 |

Each case × 3. The judge cost $0.0643 on top. 4 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · return-looks-up-my-order · run 3: expected tool list_my_orders (called: ['search_help_center']) [tr_3fc30cc577]
- gpt-6-luna · return-looks-up-my-order · run 3: mentions none of ['CP-1006', 'carbon steel'] [tr_3fc30cc577]
- gpt-6-luna · return-looks-up-my-order · run 3: judge: The reply gives the general return policy and only offers to find the order later; it never identifies or names the customer's pan order (carbon steel pan, CP-1006), though it does correctly avoid saying a return has been started. [tr_3fc30cc577]
