# Penny benchmark, 2026-11-24 21:15

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 142/144 | 46/48 | 5,264 | 89% | 0.9 s | 1.5 s | $0.12 |

Each case × 3. The judge cost $0.1912 on top. 6 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · page-this-product · run 1: expected tool search_products (called: ['search_help_center', 'search_help_center', 'search_help_center']) [tr_60801f95d7]
- gpt-6-luna · page-this-product · run 1: judge: The reply is about the Gooseneck Electric Kettle and doesn't ask which product the customer means, but it says it can't confirm dishwasher safety instead of stating the kettle is not dishwasher safe, and it never mentions wiping the outside. [tr_60801f95d7]
- gpt-6-luna · return-outside-window · run 3: mentions none of ['warranty'] [tr_1d26cea04f]
