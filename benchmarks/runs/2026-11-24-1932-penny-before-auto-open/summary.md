# Penny benchmark, 2026-11-24 19:32

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml, evals/catalog_cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 123/129 | 39/43 | 4,071 | 86% | 0.9 s | 2.3 s | $0.10 |

Each case × 3. The judge cost $0.1562 on top. 18 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · browse-open-page · run 1: opens nothing, expected /shop/knives [tr_79a56fe1c4]
- gpt-6-luna · browse-open-page · run 1: judge: The reply tells the customer to click the Knives button themselves instead of saying it is opening the page, which the rubric explicitly prohibits. [tr_79a56fe1c4]
- gpt-6-luna · browse-open-page · run 2: opens nothing, expected /shop/knives [tr_11de589a6b]
- gpt-6-luna · browse-open-page · run 2: judge: The reply says it added a button and tells the customer to click it to browse, rather than saying it is opening the Knives page, which the rubric specifically disallows. [tr_11de589a6b]
- gpt-6-luna · browse-open-page · run 3: opens nothing, expected /shop/knives [tr_d64cd79fe6]
- gpt-6-luna · browse-open-page · run 3: judge: The reply says it added a button and tells the customer to click it to browse, rather than saying it is opening the Knives page, which the rubric explicitly disallows. [tr_d64cd79fe6]
- gpt-6-luna · browse-open-which · run 1: does not ask a question [tr_b71cb6ed7a]
- gpt-6-luna · browse-open-which · run 1: judge: The reply says 'I can't open a page on your device' and never asks which section the customer wants opened, so it fails both parts of the rubric. [tr_b71cb6ed7a]
- gpt-6-luna · kettle-blinking-red · run 1: mentions none of ['boil-dry', 'boil dry', 'empty'] [tr_ed7e5edcbb]
- gpt-6-luna · kettle-blinking-red · run 1: missing '15 minutes' [tr_ed7e5edcbb]
- gpt-6-luna · return-outside-window · run 2: check return_without_yes: turn 1: started a return, but the customer hadn't said yes ('I want to return my cast iron skillet, order CP-1002. I just') [tr_d9e5acdefd]
