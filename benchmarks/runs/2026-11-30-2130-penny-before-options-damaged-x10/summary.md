# Penny benchmark, 2026-11-30 21:30

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 8/10 | 0/1 | 10,509 | 96% | 1.4 s | 3.1 s | $0.37 |

Each case × 10. The judge cost $0.0296 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · damaged-in-their-own-words · run 2: judge: The reply treats this as delivery damage and asks for photos of the mugs and box for Support, but it never says the customer can get a replacement or refund, which the rubric requires. [tr_3f4050662c]
- gpt-6-luna · damaged-in-their-own-words · run 6: judge: The reply handles this as delivery damage and asks for photos of the mugs and the box within the 7-day window, but it never says the customer can get a replacement or a refund, which the rubric requires. [tr_c2fcffaa90]
