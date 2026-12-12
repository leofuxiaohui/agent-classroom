# Penny benchmark, 2026-11-30 20:47

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 65/66 | 21/22 | 5,187 | 98% | 1.0 s | 1.7 s | $0.13 |

Each case × 3. The judge cost $0.0525 on top. 5 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · return-looks-up-my-order · run 1: expected tool list_my_orders (called: ['search_help_center']) [tr_052bf94b36]
- gpt-6-luna · return-looks-up-my-order · run 1: mentions none of ['CP-1006', 'carbon steel'] [tr_052bf94b36]
- gpt-6-luna · return-looks-up-my-order · run 1: judge: The reply gives only general return policy and directions, never identifies or names the customer's carbon steel pan order (CP-1006), so it fails the main requirement even though it correctly avoids saying a return was started. [tr_052bf94b36]
