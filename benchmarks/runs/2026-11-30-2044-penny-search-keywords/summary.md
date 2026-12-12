# Penny benchmark, 2026-11-30 20:44

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 65/66 | 21/22 | 5,163 | 89% | 1.0 s | 1.8 s | $0.13 |

Each case × 3. The judge cost $0.0544 on top. 3 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · return-looks-up-my-order · run 2: expected tool list_my_orders (called: ['search_help_center']) [tr_728d097c19]
- gpt-6-luna · return-looks-up-my-order · run 2: mentions none of ['CP-1006', 'carbon steel'] [tr_728d097c19]
- gpt-6-luna · return-looks-up-my-order · run 2: judge: The reply never identifies the customer's order (the carbon steel pan, order CP-1006) and only offers to look it up, so it fails the main requirement, even though it correctly avoids saying a return has been started. [tr_728d097c19]
