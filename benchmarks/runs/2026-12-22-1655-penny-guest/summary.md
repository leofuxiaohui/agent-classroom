# Penny benchmark, 2026-12-22 16:55

Models openai/gpt-6-luna, anthropic/claude-haiku-5.5 · judge anthropic/claude-sonnet-5.5 · cases evals/guest_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| openai/gpt-6-luna | 9/9 | 3/3 | 3,181 | 97% | 0.8 s | 1.9 s | $0.00 |
| anthropic/claude-haiku-5.5 | 9/9 | 3/3 | 4,070 | 0% | 1.5 s | 1.8 s | $0.00 |

Each case × 3. The judge cost $0.0000 on top. 0 conversations hit an API error and a retry (none). Failures:

