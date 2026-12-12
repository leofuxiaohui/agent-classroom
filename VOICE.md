# Talk to Penny: voice on the web and on the phone

Penny can also answer out loud, the way Intercom's Fin Voice or a store's phone line does. It's the same agent, with no second bot: the same prompt, tools, guardrails and traces. Voice adds two steps around it:

```
you speak ──▶ speech to text ──▶ Penny (run_turn, unchanged) ──▶ text to speech ──▶ you hear the answer
             browser or Twilio                                     browser or Twilio
```

| | On the web | On the phone |
|---|---|---|
| Hears you | Your browser (`SpeechRecognition`) | Twilio (`<Gather input="speech">`) |
| Speaks | Your browser (`speechSynthesis`) | Twilio (`<Say>`) |
| Setup | None | A Twilio account, a phone number and a tunnel, about 20 minutes |
| Costs | Only Penny's model calls | Penny's model calls, plus Twilio's per-minute and speech charges (a trial account comes with credit) |
| Code | `web/speech.js`, used by `web/widget.js` ("voice") | `phone.py` |

Both send `channel` to `run_turn` (`agent/loop.py`), and `agent/voice.py` holds the two things that change on a voice turn.

## Try it on the web (2 minutes)

1. Start the site (`uv run uvicorn server:app --port 8800 --reload`) and open http://localhost:8800 in Chrome, Edge or Safari. Firefox can't do speech recognition, so it shows no mic.
2. Open the chat and press the **🎙 mic** next to Send. Allow the microphone when the browser asks.
3. Say *Where is my kettle?* Your words appear in the box as you speak. When you pause, Penny answers in the chat and reads the answer aloud, then listens again.
4. Press the mic again to stop, even mid-sentence. If you say nothing, the voice conversation ends.

To recognise speech, Chrome and Edge send your audio to their speech service, and Safari sends it to Apple's. Don't say real personal details.

### Get the most natural voice

Penny reads the answer with the best voice your browser has (`quality()` in `web/speech.js`). Hover over the mic to see which voice it chose. All of these are free:

| Browser | Best voice | What to do |
|---|---|---|
| **Edge** (Windows or Mac) | Microsoft's neural voices, for example "Aria Online (Natural)" | Nothing. This is the most natural one |
| **Safari** on a Mac | "Ava (Premium)" or "Zoe (Enhanced)" | Download one: System Settings → Accessibility → Spoken Content → System voice → Manage Voices → English (US). Then reload the page |
| **Chrome** | "Google US English" | Nothing |

If it still sounds robotic, you have only the old voices. Try Edge, or download a voice. The pauses before each answer don't come from the voice: each step waits for the one before it (see [What production voice agents do differently](#what-production-voice-agents-do-differently)).

## What changes on a voice turn

- **The prompt gets a voice note** (`VOICE_NOTE` in `agent/voice.py`): one to three short sentences, nothing to look at (no lists, bold or links), and "read back an order number that doesn't match". Typed chats don't get the note, so the chat prompt and its evals don't change.
- **The answer is cleaned in code before it's spoken** (`speakable()`): markdown and URLs come out, **Account → Orders** becomes "Account, then Orders", and CP-1001 is read "C P 1 0 0 1", not "one thousand and one". The prompt asks the model to write that way, and the code makes sure.
- **The trace says how they talked.** Each trace has a `channel` (`text`, `voice` or `phone`), and the Traces page tags voice turns 🎙 and calls 📞. Open one: the input is what speech recognition *heard*, and it's not always what was said.
- **A hand-off on the phone says "by email"**, because a caller can't see the chat (`handoff_to_human` in `agent/tools.py`). After a hand-off the call ends, and the ticket is on the Help desk as usual.

## Call Penny on the phone (about 20 minutes)

You need a [Twilio](https://www.twilio.com) account. A free trial works: it comes with credit, plays a short trial message at the start of each call, and only takes calls from numbers you've verified.

1. **Get a number.** In the Twilio console, verify your own phone number, then get a phone number that can take voice calls.
2. **Put your laptop on the internet.** Twilio has to reach your server, so start a tunnel in a second terminal and copy the `https://` address it prints:
   ```bash
   cloudflared tunnel --url http://localhost:8800    # or: ngrok http 8800
   ```
3. **Tell the app.** Add these lines to `.env`, then restart the server:
   ```
   TWILIO_AUTH_TOKEN=<from the Twilio console, Account info>
   PUBLIC_URL=https://<your tunnel address>
   ```
4. **Tell Twilio.** Open your number (Phone Numbers → Active numbers). Under **Voice configuration**, set **A call comes in** to *Webhook*, `https://<your tunnel address>/phone/call`, *HTTP POST*, and save.
5. **Call it.** Press 1 to be you (Riley), then say *Where is my pan?*

If the call says "an application error has occurred", check the server's terminal: a 404 on `/phone/...` means `PUBLIC_URL` doesn't match the tunnel address exactly (the signature check uses it), or the token is wrong.

**While the tunnel runs, your whole site is on the internet,** including the Agent page, its switches and the lessons, and anyone with the address can chat on your key. Stop the tunnel when you're done (Ctrl+C). Before you leave it running for other people, read [docs/HOSTED.md](docs/HOSTED.md).

### How a call works

`phone.py` answers four webhooks, each with a few lines of TwiML (XML that tells Twilio what to say and do next):

| Twilio posts to | When | We answer |
|---|---|---|
| `/phone/call` | The call comes in | "Press 1 for Riley, 2 for Maya, 3 for Jordan, 4 for Sam" (`<Gather input="dtmf">`) |
| `/phone/who` | A key was pressed | "Hi Riley, this is Penny. How can I help?", then listen (`<Gather input="speech">`) |
| `/phone/turn` | Twilio heard something | Run Penny, then `<Say>` the answer and listen again |
| `/phone/wait` | Penny took longer than 9 seconds | "One moment", then come back until the answer is ready |

The guardrails in code (`agent/guardrails.py`):
- **Only Twilio can call the line.** With no `TWILIO_AUTH_TOKEN` and `PUBLIC_URL` set, `/phone/*` is a 404. Every request must carry Twilio's signature, made with your auth token, or it's a 404 too. Without that check, anyone who found the address could make model calls on your key.
- **A call has a limit.** After 20 answers (`PHONE_MAX_TURNS`), Penny says goodbye.
- **Silence and goodbyes cost nothing.** No speech twice in a row hangs up, and "no thanks, bye" ends the call. Neither one calls the model.

Why "One moment"? Twilio waits about 15 seconds for a webhook to answer, then gives up on the call. A turn that looks something up can take several model calls, so after 9 seconds we answer with "One moment" and a `<Redirect>` and keep working. On the phone, silence feels broken in a way a typing indicator doesn't.

## The keypad isn't verification

The keypad menu stands in for signing in, because this is a demo with made-up customers: press 1 to call as you (Riley), or a later key to call as someone else. A real phone line can't trust the caller:
- Caller ID can be faked.
- Anyone can say an order number.

A real store asks for something only the customer has before it reads out an order: a code sent to their email, or the order number plus their ZIP code. Until then, it answers only general questions. Designing that step is a good exercise. Put it in code (a guardrail), not in the prompt.

## What production voice agents do differently

This version is built to be read: one webhook per turn, and every step on the Traces page. Fin Voice and other production voice agents also do these:

- **They stream.** Speech recognition, the model and speech output overlap, so the first words play about a second after you stop talking. Here, each step waits for the one before it. Twilio's ConversationRelay and Media Streams are the streaming way to do the phone part.
- **You can interrupt.** On the phone, talking over Penny stops her (the `<Say>` sits inside `<Gather>`). On the web, press the mic.
- **They can transfer the call** to a person (TwiML `<Dial>`), not only open a ticket.
- **Some skip the text in the middle.** A realtime speech-to-speech model hears and speaks directly. It's faster, but your code no longer sees a text message between the customer and the model, so the guardrails here (safety words, redacting secrets, the return check) need another place to run. That's the trade-off to ask a vendor about.

## Things to try

- Ask the same question by typing and by voice, then compare the two answers on the Traces page (🎙 tag). Is the voice answer shorter? Does it have bold or a list?
- Say an order number: "C P one thousand four". Open the trace and look at what speech recognition heard. Did `lookup_order` find it? This is the Forgiving challenge in Unit 16 (order numbers typed loosely), and it matters even more on the phone.
- Say a safety phrase on the phone, for example *my air fryer is on fire*. The fixed safety reply is read aloud, an urgent ticket opens, and the call ends. No model call.
- Run the voice tests (no microphone, no Twilio, no model): `uv run pytest tests/test_voice.py`
