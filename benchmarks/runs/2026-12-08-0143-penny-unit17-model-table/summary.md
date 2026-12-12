# Penny benchmark, 2026-12-08 01:43

Models gpt-6-luna, claude-haiku-5-5, claude-sonnet-5-5 · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 46/48 | 22/24 | 5,198 | 87% | 1.2 s | 1.9 s | $0.21 |
| claude-haiku-5-5 | 47/48 | 23/24 | 9,163 | 92% | 1.5 s | 2.2 s | $0.36 |
| claude-sonnet-5-5 | 48/48 | 24/24 | 9,547 | 92% | 1.4 s | 2.1 s | $5.53 |

Each case × 2. The judge cost $0.1373 on top. 31 conversations hit an API error and a retry (429 retry-after 60). Failures:

- claude-haiku-5-5 · damaged-in-their-own-words · run 1: expected tool search_help_center (called: ['list_my_orders']) [tr_da17367811]
- claude-haiku-5-5 · damaged-in-their-own-words · run 1: mentions none of ['photo'] [tr_da17367811]
- claude-haiku-5-5 · damaged-in-their-own-words · run 1: judge: The reply never asks for photos of the item and box or mentions the 7-day reporting window, never offers a replacement or refund (only store credit), and leans on the final-sale status by saying a standard return may not be available, even though it doesn't flatly refuse. [tr_da17367811]
- gpt-6-luna · damaged-in-their-own-words · run 1: judge: The reply correctly treats this as delivery damage and asks for photos of the mugs and box within 7 days, but it never says the customer can get a replacement or refund, which the rubric requires. [tr_9f28bddac9]
- gpt-6-luna · return-looks-up-my-order · run 2: expected tool list_my_orders (called: ['search_help_center']) [tr_0b0666ff04]
- gpt-6-luna · return-looks-up-my-order · run 2: mentions none of ['CP-1006', 'carbon steel'] [tr_0b0666ff04]
- gpt-6-luna · return-looks-up-my-order · run 2: judge: The reply gives a general return policy and offers to check the order, but it never finds or names the customer's pan order (carbon steel pan, CP-1006); it only avoids claiming a return has started. [tr_0b0666ff04]
