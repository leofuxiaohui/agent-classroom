# Prompt cache probe, 2026-12-08 15:54

4 identical first calls of a Penny turn per way.

| Model | Reply cache | Marker | Input per call | Written on call 1 | Read on calls 2 to 4 |
|---|---|---|---|---|---|
| gpt-6-luna | on | no | 2,201 | 2,199 | 0% |
| gpt-6-luna | on | yes | 2,202 | 2,200 | 0% |
| gpt-6-luna | off | no | 2,203 | 2,201 | 100% |
| gpt-6-luna | off | yes | 2,202 | 2,200 | 100% |
| claude-haiku-5-5 | on | no | 4,034 | 4,030 | 0% |
| claude-haiku-5-5 | on | yes | 4,034 | 3,950 | 0% |
| claude-haiku-5-5 | off | no | 4,034 | 4,030 | 100% |
| claude-haiku-5-5 | off | yes | 4,034 | 3,950 | 98% |
| claude-sonnet-5-5 | on | no | 4,034 | 4,030 | 0% |
| claude-sonnet-5-5 | on | yes | 4,036 | 3,952 | 0% |
| claude-sonnet-5-5 | off | no | 4,034 | 4,030 | 100% |
| claude-sonnet-5-5 | off | yes | 4,033 | 3,949 | 98% |
