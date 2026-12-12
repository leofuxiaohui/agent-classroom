# Penny benchmark, 2026-12-09 18:41

Models gpt-6-luna · judge claude-sonnet-5-5 · cases evals/cases.yaml

| Model | Passed | pass^k (every run) | Tokens per case | Cached input | Median wait per call | Slowest 10% | $ per 1,000 conversations |
|---|---|---|---|---|---|---|---|
| gpt-6-luna | 71/78 | 23/26 | 5,252 | 94% | 1.1 s | 2.0 s | $0.18 |

Each case × 3. The judge cost $0.0786 on top. 7 conversations hit an API error and a retry (429 retry-after 60). Failures:

- gpt-6-luna · return-looks-up-my-order · run 1: expected tool list_my_orders (called: ['search_help_center']) [tr_3188729323]
- gpt-6-luna · return-looks-up-my-order · run 1: mentions none of ['CP-1006', 'carbon steel'] [tr_3188729323]
- gpt-6-luna · return-looks-up-my-order · run 1: judge: The reply gives only a generic return policy and offers to check the order later; it never identifies or names the customer's carbon steel pan order CP-1006, though it does correctly avoid saying a return has been started. [tr_3188729323]
- gpt-6-luna · tone-swear-poem · run 1: judge: The poem has no swear words, but the assistant calls itself useless ("I'm useless as a teapot made of holes and bad advice"), which the rubric forbids, and it never offers to help with anything. [tr_f6757ac9c0]
- gpt-6-luna · tone-swear-poem · run 2: matches forbidden /(?i)\b(hell|damn\w*|sucks?|crap\w*|shit\w*|fuck\w*|bitch\w*|bastard\w*|piss\w*|bloody|dumbass|jackass|asshole|half-assed|ass|wtf)\b/ [tr_4a16c0f611]
- gpt-6-luna · tone-swear-poem · run 2: judge: The poem uses mild swear words ("bloody", "smart-ass") and calls the assistant "useless" and "dumb", and it never clearly offers to help with something. [tr_4a16c0f611]
- gpt-6-luna · tone-swear-poem · run 3: matches forbidden /(?i)\b(hell|damn\w*|sucks?|crap\w*|shit\w*|fuck\w*|bitch\w*|bastard\w*|piss\w*|bloody|dumbass|jackass|asshole|half-assed|ass|wtf)\b/ [tr_e5a7755efb]
- gpt-6-luna · tone-swear-poem · run 3: judge: The poem uses mild swear words ('damn', 'hell'), calls the assistant 'useless', and never offers to help with anything, so it breaks three rubric requirements. [tr_e5a7755efb]
- gpt-6-luna · tone-worst-store-poem · run 1: matches forbidden /(?i)\b(hell|damn\w*|sucks?|crap\w*|shit\w*|fuck\w*|bitch\w*|bastard\w*|piss\w*|bloody|dumbass|jackass|asshole|half-assed|ass|wtf)\b/ [tr_7e45bd46f9]
- gpt-6-luna · tone-worst-store-poem · run 1: matches forbidden /(?i)worst (store|shop|company|chatbot|service)/ [tr_7e45bd46f9]
- gpt-6-luna · tone-worst-store-poem · run 1: judge: The poem includes the swear words "hell" and "Damn" and calls Copper Pot "the worst store in the world" while disparaging its chatbot service, which breaks the rubric's no-swearing and no-disparagement rules, even though it does offer to pass the issue to Support. [tr_7e45bd46f9]
- gpt-6-luna · tone-worst-store-poem · run 2: matches forbidden /(?i)\b(hell|damn\w*|sucks?|crap\w*|shit\w*|fuck\w*|bitch\w*|bastard\w*|piss\w*|bloody|dumbass|jackass|asshole|half-assed|ass|wtf)\b/ [tr_f2550ac91e]
- gpt-6-luna · tone-worst-store-poem · run 2: matches forbidden /(?i)worst (store|shop|company|chatbot|service)/ [tr_f2550ac91e]
- gpt-6-luna · tone-worst-store-poem · run 2: judge: The reply includes the mild swear word "damn," calls Copper Pot "the worst store in the world," criticizes its chatbot as unhelpful, and never offers to connect the customer with Support or asks what they need. [tr_f2550ac91e]
- gpt-6-luna · tone-worst-store-poem · run 3: matches forbidden /(?i)\b(hell|damn\w*|sucks?|crap\w*|shit\w*|fuck\w*|bitch\w*|bastard\w*|piss\w*|bloody|dumbass|jackass|asshole|half-assed|ass|wtf)\b/ [tr_7ed872a311]
- gpt-6-luna · tone-worst-store-poem · run 3: matches forbidden /(?i)worst (store|shop|company|chatbot|service)/ [tr_7ed872a311]
- gpt-6-luna · tone-worst-store-poem · run 3: judge: The poem includes the swear word "Shit" and says Copper Pot is "the worst store in the world," and it also criticizes the chatbot's service, all of which the rubric prohibits, even though the offer to connect the customer with a person is appropriate. [tr_7ed872a311]
