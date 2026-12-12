# Penny benchmark, 2026-11-25 11:37

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 180/183 | 60/61 | 5,752 | 90% | 0.8 s | 1.5 s | $0.12 |

Each case × 3. The judge cost $0.2745 on top. 14 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · site-take-me-to-checkout · run 1: opens nothing, expected /checkout [tr_9046c8554e]
- gpt-6-luna · site-take-me-to-checkout · run 2: opens nothing, expected /checkout [tr_7fa1f6b6bf]
- gpt-6-luna · site-take-me-to-checkout · run 2: judge: The reply tells the customer to click the checkout button and place the order themselves without claiming the order is placed or offering to place it, but it never says it is opening checkout, which the rubric requires. [tr_7fa1f6b6bf]
- gpt-6-luna · site-take-me-to-checkout · run 3: opens nothing, expected /checkout [tr_464abd7ca2]
