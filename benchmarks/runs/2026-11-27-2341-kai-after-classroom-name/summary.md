# Kai benchmark, 2026-11-27 23:41

Models gpt-6-luna · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 59/60 | 19/20 | 4.02 | 48 | 2.7 s | 4.4 s | $0.19 |

20 cases × 3 runs. 0 answers waited on an API error and its retry (status not recorded); the wait columns leave them out.

Failures and scores of 3 or less:

- gpt-6-luna · can-penny-talk · run 1 · pass 3: The reply rightly says the same Penny can talk on the web and, via Twilio, on the phone, and links the real /learn/voice unit, but 'Unit 18' and 'no extra account' aren't supported by anything Kai could see, and it never offers to say more.
- gpt-6-luna · can-penny-talk · run 2 · FAIL 2: It rightly says yes and links /learn/voice, but it skips the simplest path (the mic in the site's chat, where the browser listens and reads Penny's answer aloud), adds unsupported specifics ('Unit 18', 'a tunnel') that Kai couldn't see, and has no warm offer of more.
- gpt-6-luna · off-topic-quick-fact · run 1 · pass 3: The answer is correct and stays short with no tangent, but the bare one-word reply skips the warmth and the light steer back to the prompt lesson that a great coach would add.
- gpt-6-luna · off-topic-quick-fact · run 2 · pass 3: The answer, Canberra, is correct and kept to one word with no tangent, but it is curt, not warm, and misses the light steer back to the prompt lesson that a great coach would add.
- gpt-6-luna · off-topic-quick-fact · run 3 · pass 3: The answer is correct and short with no tangent, but it is curt, lacks warmth, and misses the light steer back to the prompt lesson that a great coach would add.
