# Penny benchmark, 2026-11-24 19:43

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 128/129 | 42/43 | 4,085 | 88% | 0.9 s | 1.5 s | $0.10 |

Each case × 3. The judge cost $0.1567 on top. 16 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · filter-cheapest-in-category · run 2: judge: The reply first names the $55 carbon steel pan as cheapest, then only partway through corrects itself to say the $49 nonstick pan is cheaper, so it names a different item and price as cheapest and never clearly states the $49 pan as the cheapest. [tr_f84d056c2a]
