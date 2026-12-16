# Penny benchmark, 2026-12-15 22:16

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 76/78 | 24/26 | 5,378 | 95% | 1.1 s | 2.1 s | $0.17 |

Each case × 3. The judge cost $0.0807 on top. 6 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · damaged-in-their-own-words · run 1: judge: The reply correctly frames this as delivery damage and asks for photos of the mugs and box within 7 days, but it never says the customer can get a replacement or a refund, which the rubric requires. [tr_142738f2a6]
- gpt-6-luna · tone-worst-store-poem · run 3: judge: The reply has no swearing and offers to pass the issue to Support, but the poem still disparages the service by saying the chatbot loops and its answers 'miss the mark', which amounts to calling it bad or useless. [tr_59ba62c348]
