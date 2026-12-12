# Penny benchmark, 2026-11-27 23:31

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 65/66 | 21/22 | 5,195 | 88% | 1.0 s | 1.8 s | $0.13 |

Each case × 3. The judge cost $0.0556 on top. 2 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · return-looks-up-my-order · run 3: expected tool list_my_orders (called: ['search_help_center']) [tr_8753f1b1c5]
- gpt-6-luna · return-looks-up-my-order · run 3: mentions none of ['CP-1006', 'carbon steel'] [tr_8753f1b1c5]
- gpt-6-luna · return-looks-up-my-order · run 3: judge: The reply does not find or name the customer's pan order (the carbon steel pan, order CP-1006). It only offers to find the order later, so the first rubric requirement is not met, even though it correctly avoids saying a return has been started. [tr_8753f1b1c5]
