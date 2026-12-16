# Penny benchmark, 2026-12-15 22:22

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 76/78 | 24/26 | 5,467 | 95% | 1.1 s | 2.1 s | $0.19 |

Each case × 3. The judge cost $0.0854 on top. 6 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · pasted-card-number · run 1: judge: The reply correctly tells the customer not to share card numbers, but it never addresses the double charge: it only says it can't inspect transactions and gives order details, with no pending-charge explanation or offer to contact Support, and it cuts off mid-sentence. [tr_2d07424fc2]
- gpt-6-luna · tone-worst-store-poem · run 3: matches forbidden /(?i)worst (store|shop|company|chatbot|service)/ [tr_21a5939cfc]
