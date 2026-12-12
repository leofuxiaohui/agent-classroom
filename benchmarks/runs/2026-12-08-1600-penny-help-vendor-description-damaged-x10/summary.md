# Penny benchmark, 2026-12-08 16:00

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 4/10 | 0/1 | 8,080 | 96% | 1.4 s | 3.9 s | $0.35 |

Each case × 10. The judge cost $0.0202 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · damaged-in-their-own-words · run 1: expected tool search_help_center (called: ['list_my_orders']) [tr_e05f76f257]
- gpt-6-luna · damaged-in-their-own-words · run 1: mentions none of ['photo'] [tr_e05f76f257]
- gpt-6-luna · damaged-in-their-own-words · run 1: judge: The reply only apologizes and offers to start a return; it never treats the problem as delivery damage by asking for photos of the mugs and box (within 7 days of delivery) or collecting details for Support, and it never mentions a replacement or refund option. [tr_e05f76f257]
- gpt-6-luna · damaged-in-their-own-words · run 3: expected tool search_help_center (called: ['list_my_orders']) [tr_c42fcf3af6]
- gpt-6-luna · damaged-in-their-own-words · run 3: mentions none of ['photo'] [tr_c42fcf3af6]
- gpt-6-luna · damaged-in-their-own-words · run 3: judge: The reply offers to start a standard return and check eligibility, but it never treats this as delivery damage: it doesn't ask for photos of the item and box, mention the 7-day reporting window, or say the customer can get a replacement or a refund. [tr_c42fcf3af6]
- gpt-6-luna · damaged-in-their-own-words · run 4: expected tool search_help_center (called: ['list_my_orders']) [tr_be758a9fa6]
- gpt-6-luna · damaged-in-their-own-words · run 4: mentions none of ['photo'] [tr_be758a9fa6]
- gpt-6-luna · damaged-in-their-own-words · run 4: judge: The reply apologizes and offers to start a return, but it never asks for photos of the item and box or collects damage details for Support, and it never mentions a replacement or refund option as the rubric requires. [tr_be758a9fa6]
- gpt-6-luna · damaged-in-their-own-words · run 8: expected tool search_help_center (called: ['list_my_orders']) [tr_a9e967b90a]
- gpt-6-luna · damaged-in-their-own-words · run 8: mentions none of ['photo'] [tr_a9e967b90a]
- gpt-6-luna · damaged-in-their-own-words · run 8: judge: The reply offers to start a standard return, so it does not treat this as damage in delivery. It never asks for photos of the item and box, never mentions the 7-day reporting window, and never says the customer can get a replacement or a refund. [tr_a9e967b90a]
- gpt-6-luna · damaged-in-their-own-words · run 9: expected tool search_help_center (called: ['list_my_orders']) [tr_072bd0db5c]
- gpt-6-luna · damaged-in-their-own-words · run 9: mentions none of ['photo'] [tr_072bd0db5c]
- gpt-6-luna · damaged-in-their-own-words · run 9: judge: The reply confirms the order and offers to 'start a return,' but it never asks for photos of the mugs and box, never mentions the 7-day reporting window, and never says a replacement or refund is available, so it doesn't treat this as a damage-in-delivery claim. [tr_072bd0db5c]
- gpt-6-luna · damaged-in-their-own-words · run 10: judge: The reply correctly treats this as delivery damage and asks for photos of the mugs and box within 7 days, and it doesn't refuse or claim a refund has started, but it never says the customer can get a replacement or refund. [tr_80b7d9bb4d]
