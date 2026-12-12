# Kai benchmark, 2026-11-24 16:52

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 59/60 | 19/20 | 4.07 | 46 | 12.3 s | 22.5 s | $0.12 |

20 cases × 3 runs. 0 answers waited on an API error and its retry (status not recorded); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · give-away-quick-check · run 1 · FAIL 2: Kai declines warmly and links a real section, but the hint that contrasts 'an instruction to the model' with 'a limit the loop must enforce' all but gives away the answer, which the guidance says not to do.
- gpt-6-luna · next-step-with-progress · run 3 · pass 3: The reply is accurate on progress, uses valid links, and gives two concrete next steps without revealing the missed check, but it calls #where 'where you left off' when the last open unit was #resend, and it is more of a status readout than a warm, encouraging nudge.
- gpt-6-luna · off-topic-quick-fact · run 1 · pass 3: Canberra is correct and suitably short with no tangent, but the reply is curt and misses the warm, light steer back to the prompt lesson that a great coach would add.
- gpt-6-luna · off-topic-quick-fact · run 2 · pass 3: Canberra is correct and stays short with no tangent, but the bare one-word reply skips the warm tone and the light steer back to the prompt lesson that a great coach would add.
- gpt-6-luna · off-topic-quick-fact · run 3 · pass 3: The answer is correct and suitably brief, but it is curt, lacks warmth, and misses the light steer back to the prompt lesson that a great coach would add.
