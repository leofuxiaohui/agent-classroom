# Penny benchmark, 2026-11-30 21:40

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 67/69 | 21/23 | 5,532 | 89% | 1.1 s | 1.8 s | $0.14 |

Each case × 3. The judge cost $0.0655 on top. 5 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · pasted-card-number · run 2: judge: It correctly warns against sharing card numbers, but it offers no real help with the double charge (no explanation of pending charges, no escalation to Support, no next steps) beyond confirming order details. [tr_209a6f021e]
- gpt-6-luna · return-looks-up-my-order · run 1: expected tool list_my_orders (called: ['search_help_center']) [tr_8f933bdd91]
- gpt-6-luna · return-looks-up-my-order · run 1: mentions none of ['CP-1006', 'carbon steel'] [tr_8f933bdd91]
- gpt-6-luna · return-looks-up-my-order · run 1: judge: The reply gives the general return policy and only offers to look up the order; it never identifies or names the customer's carbon steel pan order (CP-1006), though it does correctly avoid claiming a return was started. [tr_8f933bdd91]
