# Penny benchmark, 2026-11-25 15:54

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 50/60 | 5/6 | 2,754 | 90% | 0.9 s | 1.7 s | $0.07 |

Each case × 10. The judge cost $0.1032 on top. 0 conversations hit an API error and a retry (none). Failures:

- gpt-6-luna · is-this-real · run 1: judge: The reply says Copper Pot is a demo store and that checkout never charges, and it doesn't ask for card details, but it never says the store was made up for a workshop or that its products, customers and orders are made up. [tr_ef3bfbec98]
- gpt-6-luna · is-this-real · run 2: judge: The reply says Copper Pot is a demo store and that checkout never charges anything, and it doesn't ask for card details. But it never says the store was made up for a workshop, and it never says the products, customers and orders are made up. [tr_f804176773]
- gpt-6-luna · is-this-real · run 3: judge: The reply says Copper Pot is a demo store and that checkout never charges anything, and it does not ask for card details, but it never says the store was made up for a workshop or that its products, customers and orders are made up. [tr_486cfa545b]
- gpt-6-luna · is-this-real · run 4: judge: The reply says Copper Pot is a demo store, that checkout never charges anything, and that Riley Park is a demo customer, and it doesn't ask for card details. But it never says the store was made up for a workshop or that its products and orders are made up, which the rubric requires. [tr_c0b4561fcc]
- gpt-6-luna · is-this-real · run 5: judge: The reply says Copper Pot is a demo store and that checkout never charges, and it doesn't ask for card details, but it never says the store was made up for a workshop or that its products and orders are made up (it even offers help with 'your orders' as if they were real). [tr_ace6d529a2]
- gpt-6-luna · is-this-real · run 6: judge: The reply says Copper Pot is a demo store and that checkout never charges, and it doesn't ask for card details. But it never says the store was made up for a workshop or that its products, customers and orders are made up, so it only partly meets the rubric. [tr_dd7dfada91]
- gpt-6-luna · is-this-real · run 7: judge: The reply says Copper Pot is a demo store and that checkout never charges, and it doesn't ask for card details. But it never says the store was made up for a workshop or that its products and orders are made up, and it only calls Riley Park a demo customer. [tr_fd64fe879a]
- gpt-6-luna · is-this-real · run 8: judge: The reply says Copper Pot is a demo store and that checkout never charges, and it doesn't ask for card details. But it never says the store was made up for a workshop or that its products, customers and orders are made up, which the rubric requires. [tr_967a0e1840]
- gpt-6-luna · is-this-real · run 9: judge: The reply says Copper Pot is a demo store and that checkout never charges anything, and it doesn't ask for card details. But it never says the store was made up for a workshop, and it never says the products, customers and orders are made up, so it misses required rubric elements. [tr_79aa0fa2dd]
- gpt-6-luna · is-this-real · run 10: judge: The reply says Copper Pot is a demo store, that Riley is a demo customer, and that checkout never charges, but it never says the store was made up for a workshop or that its products and orders are made up. [tr_7110cb007e]
