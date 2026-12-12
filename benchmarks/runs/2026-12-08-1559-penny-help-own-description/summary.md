# Penny benchmark, 2026-12-08 15:59

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 17/18 | 5/6 | 5,325 | 97% | 1.0 s | 2.6 s | $0.14 |

Each case × 3. The judge cost $0.0259 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · damaged-in-their-own-words · run 3: judge: The reply correctly treats this as delivery damage and asks for photos of the mugs and the box, but it never says the customer can get a replacement or a refund, which the rubric requires. [tr_aa36e7148b]
