---
title: "Voice agents: a text agent on a 15-second clock"
seo_title: "AI voice agents for phone support: what changes"
crumb: Voice agents
description: An AI phone agent hears, thinks and speaks while the phone service gives your server 15 seconds a request. How it works, and what a real phone line showed.
question: how does an ai voice agent for phone support work
tldr: An AI phone agent turns the caller's speech into text, runs the same agent loop as a chat, and reads the answer back. The loop, tools and checks carry over; answers get shorter, spoken numbers need cleaning, and the phone service's 15-second limit is the hard part. A speech-to-speech model removes the text your checks read. On an AI service agent we measured, a retry cap ended minute-long waits.
dek: A phone agent turns speech into text, runs the same agent loop and reads the answer back, inside a 15-second limit per request. On an AI service agent we measured, a retry cap ended minute-long waits.
kickers: ["01 / The chain", "02 / What a line needs", "03 / A real line", "04 / The clock", "05 / The checklist"]
track: deep
kind: Trend
units: [loop, agent]
date: 2026-12-07
updated: 2026-12-15
keywords: [ai voice agent, voice agent phone support, twilio voice ai agent, speech to speech agent, ai phone agent guardrails]
about: How an AI voice agent for phone support works, and what changes from a text chat agent
hero:
  file: ai-voice-agent-phone-support-hero.html
  text: "One hand holds an old telephone handset on a coiled cord. The other holds a speech bubble full of sound waves."
try: Set max steps to 1 on the Agent page and ask the kettle question, to see the cap that keeps one slow turn from running on.
faq:
  - q: How does an AI voice agent answer a phone call?
    a: In the common design, the phone service turns speech into text, the agent runs a normal turn on that text, and a speech engine reads the answer aloud. Penny's line works this way with Twilio. A newer design uses one model that hears and speaks audio directly.
  - q: Is a speech-to-speech model better for phone support?
    a: It can answer faster and keeps the caller's tone, according to OpenAI. The cost is that your code no longer sees a text message between the caller and the model, so checks that read text have to move somewhere else.
  - q: Why does a phone agent say "one moment"?
    a: Twilio gives your server at most 15 seconds to answer a call-related request. If the model is slow, the agent says a short holding line and asks Twilio to come back, so the caller hears a holding line while the answer finishes.
  - q: Can an AI phone agent check who is calling?
    a: Not from the voice alone. Penny's demo line asks the caller to press a digit for who they are, which proves nothing. A real line needs its own check, such as a code sent to the number on the account.
refs:
  - title: Introducing gpt-realtime and Realtime API updates for production voice agents
    by: OpenAI
    url: https://openai.com/index/introducing-gpt-realtime/
    archive: https://web.archive.org/web/20261121021413/https://openai.com/index/introducing-gpt-realtime/
    date: 2025-08-28
  - title: Webhooks connection overrides
    by: Twilio
    url: https://www.twilio.com/docs/usage/webhooks/webhooks-connection-overrides
    archive: https://web.archive.org/web/20261122190400/https://www.twilio.com/docs/usage/webhooks/webhooks-connection-overrides
    date: 2026-10-14
  - title: "TwiML Voice: <Gather>"
    by: Twilio
    url: https://www.twilio.com/docs/voice/twiml/gather
    archive: https://web.archive.org/web/20261120134625/https://www.twilio.com/docs/voice/twiml/gather
    date: 2026-10-08
  - title: Security, validating requests from Twilio
    by: Twilio
    url: https://www.twilio.com/docs/usage/security
    archive: https://web.archive.org/web/20261122192849/https://www.twilio.com/docs/usage/security
    date: 2026-10-14
measured:
  - what: "before the retry cap, about 3 in 10 answers took about 64 s while the model calls added up to under 5 s; after it, a person waits about 10 s at worst and then gets a sorry"
    where: benchmarks/LOG.md, 2026-11-24, The API makes students wait a minute under load
  - what: "with the Skills switch off, Penny's cases took 2.17 model calls each, and the median wait per call was 1.2 s"
    where: "benchmarks/LOG.md, 2026-12-01, Penny's Skills switch: off against on"
course:
  unit: loop
  lesson: limit
  press: Set Max steps to 1 and ask the kettle question
cards:
  - n: 15 s
    text: Twilio's hard limit on one call-related request
  - n: 64 s
    text: a slow answer on a rate-limited API, before a retry cap
  - n: 10 s
    text: the worst wait after the cap, then a sorry
plays:
  waits:
    kind: replies
    title: "Penny's recorded replies"
    do: "Pick what a caller might ask, and see each reply's model calls and wait."
    ok: passed the eval
    tricks:
      - {run: 2026-12-03-2248-penny-after-yes-rule, case: kettle-blinking-red}
      - {run: 2026-11-25-1616-penny-after3-what-we-sell, case: catalog-compare}
      - {run: 2026-11-25-1616-penny-after3-what-we-sell, case: track-asks-to-track}
    show: [calls, wait]
    foot: "Three real replies to each message, from Penny's text-chat benchmarks on Nov 25 and Dec 3, 2026. A phone call adds the speech engine's time on top. Nothing here calls a model."
figures:
  answer:
    kind: code
    file: phone.py
    def: _answer
    title: "Nine seconds, then \"One moment.\""
    plain:
      head: ["After up to 9 seconds", "Penny says", "Then"]
      rows:
        - ["Her answer is ready", "The answer", "She listens for the caller"]
        - ["Ready, and handed to a person", "The answer, then \"Thanks for calling. Goodbye.\"", "The call ends"]
        - ["Not ready yet", "\"One moment.\"", "Twilio comes back for it at /phone/wait"]
        - ["Our code broke", "\"Sorry, something went wrong on our side. Please call again later.\"", "The call ends"]
    caption: "Twilio waits 15 s for each request, so Penny waits 9. If the answer isn't ready, Twilio is sent to /phone/wait and comes back."
  call:
    kind: steps
    down: true
    title: "One call on Penny's phone line"
    steps:
      - {title: "The call comes in", text: "`/phone/call`: Penny says she is an AI assistant on a demo line, and a keypad menu asks who the caller is."}
      - {title: "A key is pressed", text: "`/phone/who`: Penny starts a conversation for that customer, greets them and listens."}
      - {title: "The caller speaks", text: "Twilio turns the words into text and posts them to `/phone/turn`. `phone.py` runs `run_turn(..., channel=\"phone\")`, the same Penny as the chat."}
      - {title: "The answer is slow", text: "After 9 s (the `WAIT_S` setting) Penny says \"One moment.\" and Twilio comes back to `/phone/wait` until the answer is ready."}
      - {title: "Penny answers", text: "`speakable()` cleans the text, `<Say>` reads it aloud, and `<Gather>` listens again. After 20 answers, or a hand-off, she says goodbye and hangs up."}
    caption: Every step after the speech is text, so Penny's code can check each message.
  design:
    kind: compare
    title: "Where an agent's text checks run in each design"
    left:
      head: "Chained: speech, text, speech"
      tone: good
      items:
        - "The phone service hears, the agent loop runs on text, the phone service speaks"
        - "Safety words, secret redaction and a refund check read that text"
        - "Every check you wrote for the chat keeps working"
    right:
      head: "Speech to speech: one model"
      tone: plain
      items:
        - "One model takes in audio and gives audio back [1]"
        - "Your code never sees a text message between the caller and the model"
        - "Each of those checks needs a new place to run"
    caption: "OpenAI [1] says one model gives lower delay and more natural speech. The text your checks read goes."
  waits:
    kind: bars
    title: "Seconds on the phone line, from Twilio's limit to a slow API"
    max: 64
    rows:
      - {label: "A slow answer before the retry cap (Kai's benchmark, about 3 in 10)", value: 64, show: "about 64 s"}
      - {label: "Twilio's limit on one request [2]", value: 15, show: "15 s"}
      - {label: "Worst wait now, then a sorry", value: 10, show: "about 10 s"}
      - {label: "Penny's wait before saying One moment (`WAIT_S`)", value: 9, show: "9 s"}
    caption: "Penny's 9 s sits under Twilio's 15 s. The 64 s answers came from a rate-limited API, and Twilio would have cut them off long before."
    source: "Our benchmark log, benchmarks/LOG.md, <i>2026-11-24</i>; `WAIT_S` in `phone.py`"
---
On August 28, 2025, OpenAI took its Realtime API out of beta and released gpt-realtime, a model that "processes and generates audio directly through a single model and API" instead of chaining speech-to-text and text-to-speech models [1]. A store that wants an AI phone line now has two designs.

A customer rings and says: "I want to return the skillet, order C P one zero zero two." The agent has to hear that, find the order and answer in a few words, before the caller wonders whether the line went dead.

What does the phone change? Less than you might expect. The loop, the tools and the checks can run as they do in a chat. The line adds shorter answers, a clean-up for spoken numbers, a turn limit and a wait for slow answers. The clock is the hard part: Twilio, a widely used phone service, gives your server 15 seconds per request [2].

A phone agent is a text agent on a clock, and the design you pick decides where its checks can still read the words.

## How does an AI voice agent for phone support work?

Three parts take turns: a speech service hears, the agent works on text, and a speech engine reads the answer aloud. On a Twilio line, Twilio does the hearing and the speaking.

The agent's server answers each call with TwiML, short instructions for Twilio written in XML. One of them, `<Gather input="speech">`, listens for up to 60 seconds and stops sooner once the caller goes quiet (`speechTimeout="auto"`). Twilio then sends the words to the server as text, in a field named `SpeechResult` [3]. A separate clock, Twilio's 15-second limit, sets how long it waits for the server to answer [2].

In the speech-to-speech design, one model takes in audio and produces audio, so there is no text step in the middle [1]. OpenAI says it gives lower delay and more natural speech. The catch lands on your side. Guardrails read text: a list of safety words, the redaction of a pasted card number, the check that a refund is allowed. With one model in the middle, your code never sees a text message between the caller and the model.

[fig: design]

> [!pull] A check that reads text can't read audio. Ask your vendor where each one runs.

## What does a phone line need that a chat doesn't?

Shorter, plainer answers, numbers made speakable, and protections against a stranger running up your bill. The caller can't see anything, so lists, bold and links mean nothing. One to three short sentences work better, and an order number read back catches a mishearing.

Ids need spelling out, or "CP-1002" comes out as a word. A prompt can ask for this, but a prompt is a request, so code that cleans the text before it is spoken makes sure.

A public phone number is also a way to run up your model bill. Three protections are cheap. Keep the call addresses off until the line is set up. Check the signature on every request: Twilio signs each one with your auth token over the full URL and the form fields (an HMAC-SHA1 hash) [4]. And cap the answers in one call.

A voice alone proves nothing about who is calling. A real line verifies the caller, for example with a code sent to the number on the account, before any tool reads an order.

## What did a real phone line show?

**Penny**, an open-source AI service agent whose code and test runs are public, answers calls by turning speech into text, and nearly all her chat code carried over. She is the agent students build in Agent Classroom, our course, for Copper Pot, a made-up kitchen store. Her phone path calls the same `run_turn` as the website chat, with the same prompt, tools, guardrails and traces. Her order lookup still takes the customer from the sign-in.

[fig: call]

`phone.py`, the code behind her line, runs one turn with `run_turn(..., channel="phone")` and sends back TwiML that says the answer, then gathers again. Each turn lands on the Traces page with a `channel` of `text`, `voice` or `phone`.

What the line adds is small. A voice turn adds a note to the prompt (`VOICE_NOTE` in `agent/voice.py`): one to three short sentences, no lists, bold or links, and read an order number back if it does not match. Typed chats do not get the note, so her chat prompt and the evals that test it stay as they were. Then `speakable()` strips markdown and web addresses, turns arrows into "then", and reads CP-1002 as "C P 1 0 0 2".

The three protections are in `tests/test_voice.py`. Without `TWILIO_AUTH_TOKEN` and `PUBLIC_URL` in `.env`, every `/phone/*` address returns a 404. `twilio_signature_ok` in `agent/guardrails.py` recomputes Twilio's signature, and a test checks it against the example Twilio publishes. `PHONE_MAX_TURNS` is 20 answers, then goodbye.

One thing is not protected, and we haven't fixed it. The greeting says "This is a demo line, so choose who you are" and reads out a keypad menu of the store's customers. Anyone who calls can press the digit for Maya, one of those customers. Penny's code does not yet verify a caller.

## How long can a caller wait?

Not long, and the limit comes from Twilio. It "imposes a hard upper timeout of 15 seconds on all call-related HTTP requests" [2]. A turn that runs past it is lost to the caller. So `WAIT_S`, the wait setting on Penny's line, is 9 seconds. If the answer is not ready by then, Penny says "One moment." and redirects to `/phone/wait`, which waits again.

[fig: answer]

How much time does a turn use? In the December 1, 2026 benchmark, with the Skills switch off, Penny's test cases took 2.17 model calls each, and the median wait per call was 1.2 s [m2]. That is about 2.6 s of model time for a typical case. We have not timed a full phone round trip, speech included.

Send three things a caller might ask below, and see the model calls and seconds each reply took.

[play: waits]

The bad day is a slow API. We found it while benchmarking Kai, the course's chat coach, which calls the model through the same client code as Penny's phone line. About 3 in 10 of Kai's answers took about 64 s. The model API returned a rate-limit error, and the client waited a full minute before trying again [m1]. A phone shows nothing, and Twilio would have ended the request long before.

[fig: waits]

The fix was a cap. The client now retries twice, waiting at most 5 s before each retry, so the two waits add up to about 10 s. Then Penny says sorry. So a caller waits about 10 s at worst, under Twilio's 15 s. On a bad day they hear "One moment." at 9 s and the sorry about a second later, and each request still returns to Twilio within 9 s.

The cap has a price. At the API's limit, a caller now gets a sorry after about 10 s instead of an answer after a minute. A higher limit would fix the cause, and we haven't changed it.

[course]

In Unit 5's loop-limit lesson you set Max steps to 1 on the Agent page and ask Penny the kettle question. She needs a tool call, and the cap stops her after one model call, so she gives the fallback line. Press Reset to put it back. `max_steps` is 6 in `agent/config.py`, and on a phone every extra call is one more second of silence.

> [!more] How we tested
> The model-time numbers are Penny's 23 cases, three runs each on gpt-6-luna, each run a new chat, with the Skills switch off. The 64 s answers come from Kai's 16 cases, three runs each, on gpt-6-luna and claude-haiku-5-5, graded blind by a stronger model. The meter showed the API answering `429` with `retry-after: 60`. After the cap, the same load completed: 20 answers hit the limit, waited, and none failed for it. No phone call was timed, so Twilio's speech time is in none of these numbers. To rerun Kai's side: `uv run python benchmarks/kai.py --models gpt-6-luna,claude-haiku-5-5 --repeat 3`.

## What should you check before a real phone line?

Penny's phone line is a teaching line, built so every step shows on the Traces page. Ask these of any line you plan to open.

| Question | Penny's phone line today | What a real line needs |
|---|---|---|
| Who is calling? | A keypad menu picks the customer | Real verification before any order tool |
| Can anyone else post to the webhooks? | No: the line is off until set up, and unsigned requests get a 404 | The same, plus your own monitoring |
| What if a call goes on and on? | 20 answers, then goodbye | A limit that matches your cost per minute |
| What if the model is slow? | Up to 9 s, then "One moment." | A holding line, and a rate-limit plan |
| Do the guardrails see the words? | Yes, the model sits behind text | If you use speech-to-speech, a new place for each check |

[The build guide](/blog/how-to-build-an-ai-support-agent) has the rest of Penny. The loop under a voice turn is the one in [what an agent loop is](/blog/what-is-an-agent-loop), and the cap is [Unit 5's loop limit](/learn/loop#limit).

> [!pull] On a phone, every second of model time is a second of silence.
