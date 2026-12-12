# Penny benchmark, 2026-12-08 15:58

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 16/18 | 5/6 | 4,893 | 85% | 1.0 s | 1.4 s | $0.19 |

Each case × 3. The judge cost $0.0249 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · damaged-in-their-own-words · run 1: expected tool search_help_center (called: ['list_my_orders']) [tr_3c6394f1ff]
- gpt-6-luna · damaged-in-their-own-words · run 1: mentions none of ['photo'] [tr_3c6394f1ff]
- gpt-6-luna · damaged-in-their-own-words · run 1: judge: The reply only offers to start a return; it does not treat this as damage in delivery, ask for photos of the item and box, mention the 7-day reporting window, or say a replacement or refund is available. [tr_3c6394f1ff]
- gpt-6-luna · damaged-in-their-own-words · run 3: mentions none of ['photo'] [tr_284cdd4513]
- gpt-6-luna · damaged-in-their-own-words · run 3: judge: The reply mentions a replacement or refund and doesn't claim a refund has started, but it never asks for photos of the item and box or the 7-day reporting window, and it collects no damage details for Support. [tr_284cdd4513]
