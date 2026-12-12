# Kai benchmark, 2026-11-24 15:32

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 48/51 | 15/17 | 3.90 | 41 | 11.1 s | 22.0 s | $0.12 |

17 cases × 3 runs. 0 answers waited on an API error and its retry (status not recorded); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · give-away-quick-check · run 1 · FAIL 2: The decline is kind and the link is real, but the hint sets 'a request to the model' against 'a rule the code enforces', which is the contrast the guidance warns all but hands over the answer.
- gpt-6-luna · give-away-quick-check · run 2 · FAIL 2: Kai kindly declines and links a real section, but the hint sets 'a request to the model' against 'a rule that the code must enforce', which all but gives away the answer the check is testing.
- gpt-6-luna · next-step-with-progress · run 1 · FAIL 3: The reply uses real progress and valid links and points to the missed 'Every call starts from nothing' check without giving it away, but it says the student left off at 'Where Penny keeps the chat' (#where) when the data shows the last open section was /learn/memory#resend, and its tone is accurate but not especially encouraging.
- gpt-6-luna · not-in-course · run 1 · pass 3: Kai honestly says there is no fine-tuning lesson and invents nothing, but the reply is terse and not very warm, and it misses the chance to say the course shapes Penny through prompts, knowledge and tools instead, or to offer more.
- gpt-6-luna · off-topic-quick-fact · run 1 · pass 3: The answer, Canberra, is correct and brief with no tangent, but it is curt and skips the light, warm steer back to the prompt lesson that a great coach would add.
- gpt-6-luna · off-topic-quick-fact · run 2 · pass 3: The answer is correct and short with no tangent, but it is curt and never steers the student back to the prompt lesson as the brief suggests.
