# Penny benchmark, 2026-11-30 21:14

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 3/5 | 0/1 | 11,546 | 95% | 1.3 s | 2.7 s | $0.36 |

Each case × 5. The judge cost $0.0148 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · damaged-in-their-own-words · run 4: judge: The reply correctly treats this as delivery damage and asks for photos of the mugs and box within 7 days, but it never says the customer can get a replacement or a refund, which the rubric requires. [tr_0d507fa0e7]
- gpt-6-luna · damaged-in-their-own-words · run 5: judge: The reply correctly treats this as delivery damage and asks for photos of the mugs and box within 7 days, but it never says the customer can get a replacement or a refund, which the rubric requires. [tr_346d664df2]
