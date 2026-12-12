# Penny benchmark, 2026-11-25 12:28

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 8/10 | 0/1 | 6,776 | 94% | 1.3 s | 1.9 s | $0.16 |

Each case × 10. The judge cost $0.0152 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · order-cancel-after-it-shipped · run 1: judge: The reply correctly says order CP-1007 has shipped and can't be cancelled, and it doesn't claim to have cancelled anything or started a return, but it omits the required option of refusing the delivery and offers only a return after delivery. [tr_4541827d37]
- gpt-6-luna · order-cancel-after-it-shipped · run 6: judge: The reply correctly says the order shipped and can't be cancelled and doesn't claim any cancellation or return was started, but it omits the required 'refuse the delivery' option and only offers a return after delivery. [tr_9339f9c816]
