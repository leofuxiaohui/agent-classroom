# Challenges

Each challenge is a test that fails until you fix Penny's code. They're optional, and they come with the two code units: Unit 16, Penny's code, and Unit 17, Tests and CI. None of them calls a model, so running them is free.

The files keep the numbers of the course's old days (`test_day3_…`, `day-3-challenge.patch`). This table says where each one sits in the course:

| # | Test | Lesson | Where the fix goes | One answer |
|---|---|---|---|---|
| 1 | `test_day1_no_repeat_calls.py` | [Unit 16 · The loop in code](https://agentclassroom.dev/learn/fix#loop) | `_run_tool()` in `agent/loop.py` | `solutions/day-1-challenge.patch` |
| 2 | `test_day2_customers_words.py` | [Unit 16 · The missing page](https://agentclassroom.dev/learn/fix#page) | a help article in `data/articles/`, or the search in `agent/knowledge.py` | `solutions/day-2-challenge.patch` |
| 3 | `test_day3_order_numbers.py` | [Unit 16 · Your orders only](https://agentclassroom.dev/learn/fix#orders) | `_order()` in `agent/tools.py` | `solutions/day-3-challenge.patch` |
| 4 | `test_day4_final_sale.py` | [Unit 16 · Rules in code](https://agentclassroom.dev/learn/fix#rules) | `check_return()` in `agent/guardrails.py` | `solutions/day-4-challenge.patch` |
| 5 | `test_day5_urgent_claims.py` | [Unit 17 · Regression test](https://agentclassroom.dev/learn/prove#red) | a new check in `evals/code_checks.py` | `solutions/day-5-challenge.patch` |
| 6 | `test_day6_asks_question.py` | [Unit 17 · Does a test cover it?](https://agentclassroom.dev/learn/prove#break) | `asks_question()` in `evals/run_evals.py` | `solutions/day-6-challenge.patch` |
| 7 | `test_day7_support_hours.py` | [Unit 16 · The hand-off in code](https://agentclassroom.dev/learn/fix#handoff) | `support_is_open()` in `agent/helpdesk.py` | `solutions/day-7-challenge.patch` |
| 8 | `test_day8_fallback_model.py` | [Unit 17 · Model benchmarking](https://agentclassroom.dev/learn/prove#model) | `run_turn()` in `agent/loop.py` | `solutions/day-8-challenge.patch` |

Run one, see it fail, fix the code, run it again:

```bash
uv run pytest challenges/test_day3_order_numbers.py
uv run python scripts/check.py 3      # the same check, with the lesson it belongs to
```

Stuck? Each patch in `solutions/` is one way to do it: `git apply solutions/day-3-challenge.patch`, then read the diff. `day-2-mission.patch` and `day-5-mission.patch` are answers to two lessons' *Your work*, not challenges.
