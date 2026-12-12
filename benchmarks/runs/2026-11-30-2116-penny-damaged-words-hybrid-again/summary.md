# Penny benchmark, 2026-11-30 21:16

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 4/5 | 0/1 | 11,464 | 94% | 1.5 s | 3.0 s | $0.41 |

Each case × 5. The judge cost $0.0220 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · damaged-in-their-own-words · run 2: judge: The reply correctly asks for photos of the mugs and box within 7 days and does not refuse or claim a refund has started, but it never says the customer can get a replacement or a refund. [tr_e98fd308f6]
