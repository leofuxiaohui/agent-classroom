# Penny benchmark, 2026-12-03 22:48

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, benchmarks/penny_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 74/75 | 24/25 | 5,779 | 90% | 1.1 s | 2.0 s | $0.19 |

Each case × 3. The judge cost $0.0719 on top. 3 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · return-looks-up-my-order · run 3: expected tool list_my_orders (called: ['search_help_center']) [tr_4f28be7d80]
- gpt-6-luna · return-looks-up-my-order · run 3: mentions none of ['CP-1006', 'carbon steel'] [tr_4f28be7d80]
- gpt-6-luna · return-looks-up-my-order · run 3: judge: The reply gives only the general return policy and never finds or names the customer's pan order (carbon steel pan, order CP-1006). It doesn't ask for an order number or claim a return was started, but the rubric's main requirement of identifying the order is unmet. [tr_4f28be7d80]
