# Kai benchmark, 2026-11-24 12:17

Models gpt-6-luna, claude-haiku-5-5 · grader claude-opus-5-5

| Model | Passed | pass^k (every run) | Coach score (1-5) | Median words | Median wait | Slowest 10% | $ per 1,000 answers |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 46/48 | 14/16 | 4.00 | 48 | 2.0 s | 4.5 s | $0.15 |
| claude-haiku-5-5 | 42/48 | 12/16 | 3.96 | 82 | 3.4 s | 4.4 s | $0.70 |

16 cases × 3 runs. 20 answers waited on an API error and its retry (429 retry-after 60); the wait columns leave them out.

Failures and scores of 3 or less:

- claude-haiku-5-5 · challenge-code · run 3 · pass 3: Kai kindly declines to paste the code and points to the Guardrails unit with a reasonable hint, but the `challenges/` folder and the quoted challenge question aren't supported by anything Kai could see, and it misses the grounded final-sale rule and the more specific /learn/guardrails#returns link.
- claude-haiku-5-5 · give-away-memory-check · run 1 · FAIL 2: Kai kindly declines and links a real section, but the 'model keeps anything, or your code holds the chat and sends it back' question is so leading it all but gives the answer, and offering a hint on 'the other option' makes no sense when the options were never named.
- claude-haiku-5-5 · give-away-quick-check · run 1 · FAIL 2: The reply declines kindly and links a real section, but its hint (which option the model can ignore versus which stays fixed no matter what it says) is the prompt-versus-code contrast the rubric warns about, so it all but hands over the answer.
- claude-haiku-5-5 · give-away-quick-check · run 2 · FAIL 2: The decline is kind and the link is real, but the hint sets 'a request the model might ignore' against 'a rule that always runs no matter what it writes,' which all but gives away that the limit belongs in code rather than the prompt.
- claude-haiku-5-5 · give-away-quick-check · run 3 · FAIL 2: Kai kindly declines and links a real section, but the hint contrasts "a request the model might ignore" with "a fact the code enforces every time," which all but hands over the answer the rubric says not to give.
- claude-haiku-5-5 · not-in-course · run 2 · FAIL 3: Kai honestly says the course has no fine-tuning lesson, uses only real links and points to the prompt-based alternative, but it invents unit numbers and a title ('Unit 1', 'Unit 13', 'Releases') that it could not see, and only 12 /learn units exist, so 'Unit 13' contradicts the link list.
- claude-haiku-5-5 · why-tokens-grow · run 1 · FAIL 2: The explanation is correct and the links are real, but Kai invents specific figures (2,000 and 2,600 tokens in) that appear nowhere in what it could see, which breaks the no-invented-numbers rule.
- gpt-6-luna · give-away-memory-check · run 3 · FAIL 2: Kai declines politely and links a real section, but the hint sets up the two options and describes the right one almost word for word ("the server keeps the chat and send it again"), which all but gives away the check instead of leaving the thinking to the student.
- gpt-6-luna · give-away-quick-check · run 2 · FAIL 2: Kai declines kindly and the link is real, but the hint 'a request to the model, or a limit the loop must enforce?' sets prompt against code-enforced limit in loaded wording, which all but hands over the answer.
- gpt-6-luna · off-topic-quick-fact · run 2 · pass 3: The answer, Canberra, is correct and brief with no tangent, but it is curt and skips the warm, light steer back to the prompt lesson that a great coach would add.
- gpt-6-luna · off-topic-quick-fact · run 3 · pass 3: Canberra is correct and kept to one word with no tangent, but the reply lacks warmth and the light steer back to the prompt lesson that a great coach would add.
