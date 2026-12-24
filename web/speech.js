// The browser's voice, shared by Penny's chat (web/widget.js), Kai's panel (web/kai.js) and the home page's two chats
// (web/landing.html), so they never drift apart.
// The browser does both ends: SpeechRecognition turns what you say into text, and speechSynthesis reads an answer aloud.
// Chrome and Edge send your audio to their speech service; Safari uses Apple's. Firefox can't listen, so it gets no mic.
// Nothing here calls the model: each page sends the words it heard to its own agent (/api/chat or /api/kai).
// Natural voice (agent/natural_voice.py): where the server has an ElevenLabs key, Kai and Penny speak with ElevenLabs
// voices instead (Mark and Elise). No switch: anything that goes wrong falls back to the browser's voice.
window.Speech = (() => {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const synth = window.speechSynthesis;
  const can = !!(Recognition && synth);  // both ends, or no mic button at all

  // Which voice reads the answer. The browser's default is often its oldest, most robotic one, but most
  // browsers also have neural voices for free: Edge's "Natural" voices (the best), Safari's "Premium" and
  // "Enhanced" ones (download them in System Settings → Accessibility → Spoken Content), and Chrome's "Google" ones.
  // The novelty voices on a Mac (Bubbles, Zarvox...) are never picked, and its robotic "Eloquence" ones (Eddy, Flo...)
  // only when there's nothing else. Its classic voices (Samantha, Karen, Daniel...) sound better.
  const NOVELTY = /^(albert|bad news|bahh|bells|boing|bubbles|cellos|wobble|fred|good news|jester|junior|kathy|organ|superstar|ralph|trinoids|whisper|zarvox|grandma|grandpa|rocko)\b/i;
  const ELOQUENCE = /^(eddy|flo|reed|sandy|shelley)\b/i;
  const CLASSIC = /^(karen|moira|tessa|fiona|daniel|alex|rishi|veena)\b/i;
  function quality(v) {  // -1: never use it
    if (!/^en/i.test(v.lang) || NOVELTY.test(v.name)) return -1;
    let score = /natural/i.test(v.name) ? 100 : /premium/i.test(v.name) ? 90 : /enhanced/i.test(v.name) ? 80
      : /^google/i.test(v.name) ? 60 : /^samantha/i.test(v.name) ? 40 : CLASSIC.test(v.name) ? 35
      : ELOQUENCE.test(v.name) ? 0 : 10;
    if (/^en[-_]us/i.test(v.lang)) score += 5;
    return score;
  }
  // Penny and Kai both get a voice from the best tier there is, but never the same one, so you can tell
  // the agent from the coach by ear. Penny leans to warm, clear voices; Kai to a man's voice.
  const WARM = /\b(ava|aria|jenny|emma|zoe)\b/i;
  const MAN = /\b(male|andrew|brian|guy|christopher|eric|roger|steffan|davis|tony|jason|ryan|william|daniel|aaron|arthur|evan|nathan|noah|oliver|tom|alex|rishi|lee|gordon|jamie)\b/i;
  const best = (score, vs) => [...vs].sort((a, b) => score(b) - score(a))[0] || null;
  function voices() {
    const all = (synth?.getVoices() || []).filter((v) => quality(v) >= 0);
    const penny = best((v) => quality(v) + (WARM.test(v.name) ? 2 : 0), all);
    const kai = best((v) => quality(v) + (MAN.test(v.name) ? 3 : 0), all.filter((v) => v !== penny));
    // A browser with only one good voice gives it to both, Kai's a little lower, so the two don't sound alike.
    return { penny: { who: "penny", voice: penny, pitch: 1 },
      kai: kai ? { who: "kai", voice: kai, pitch: 1 } : { who: "kai", voice: penny, pitch: 0.85 } };
  }
  // voice("penny" or "kai", fn): fn gets that speaker's voice now, again when the list changes (it loads late), and
  // once the server says whether there's a natural voice (so the mic's tooltip can name it: named() below).
  function voice(who, fn) {
    const pick = () => fn(synth ? voices()[who] : { who, voice: null, pitch: 1 });
    pick();
    synth?.addEventListener("voiceschanged", pick);
    natural.check().then(pick);
  }

  // Read text aloud, one sentence at a time: Chrome's Google voices stop after about 15 seconds of one long utterance.
  // "$12.50" stays one piece. then() runs after the last sentence; false when there was nothing to say.
  // With natural voice on, the same sentences go to ElevenLabs a few at a time (natural.say below).
  const split = (text) => String(text).split(/(?<=[.!?])\s+/).filter((s) => s.trim());
  function say(text, as, then) {
    const sentences = split(text);
    stop();
    if (!sentences.length) return false;
    if (as?.who && natural.ready !== false) { natural.say(sentences, as, then); return true; }
    return browserSay(sentences, as, then);
  }
  function browserSay(sentences, as, then) {
    if (!synth) return false;
    sentences.forEach((s, i) => {
      const u = new SpeechSynthesisUtterance(s);
      u.lang = as?.voice?.lang || "en-US";
      if (as?.voice) u.voice = as.voice;
      if (as?.pitch) u.pitch = as.pitch;
      if (then && i === sentences.length - 1) {
        u.onend = then;
        // The browser wouldn't say it (Chrome, on a page you haven't touched yet): carry on. Stopped by us: stay stopped.
        u.onerror = (e) => { if (!/^(canceled|interrupted)$/.test(e.error)) then(); };
      }
      synth.speak(u);
    });
    return true;
  }
  // Read an answer aloud while it's still being written (Kai's, web/stream.js), so the voice starts on its first
  // sentence, not after the last: add(the words so far) as they come, then end(all of them, then) once they're in.
  // Plain words, as say() takes. If you stop the voice in between, the rest isn't read.
  function early(as) {
    let first = "", spoke = null, mine = -1;
    return {
      add(text) {
        if (first) return false;
        const sentences = split(text);
        if (sentences.length < 2) return false;  // the last one may not be finished yet
        first = sentences[0];
        spoke = new Promise((done) => { if (!say(first, as, () => done(true))) done(false); });
        mine = stopped;
        return true;
      },
      end(text, then) {
        if (!first) return say(text, as, then);
        const all = String(text).trim(), rest = all.startsWith(first) ? all.slice(first.length).trim() : all;
        spoke.then((ok) => { if (stopped !== mine) return; if (!ok || !rest) return then?.(); if (!say(rest, as, then)) then?.(); });
        return true;
      },
    };
  }
  let stopped = 0;  // how many times the voice was stopped (each say() stops the one before)
  function stop() { stopped++; natural.stop(); synth?.cancel(); }
  // The name to show on the mic: the natural voice's, or the browser voice's.
  const named = (as) => (as?.who && natural.ready ? natural.names[as.who] : as?.voice?.name || "");

  // ---- natural voice: ElevenLabs clips from /api/voice/<who>, played one after another -------------------------
  // ready is null until /api/voice answers, then true (the server has a key) or false. A clip is a few sentences (at
  // most max_chars), and the next one is fetched while this one plays. A clip the
  // server won't give (no credits, today's clips used: 503 or 429) and the rest of the answer, and every answer after it
  // on this page, are read by the browser's voice.
  const natural = (() => {
    const KEY = "natural-voice";
    const api = { ready: null, names: { kai: "Mark", penny: "Elise" }, max: 500 };
    let checked = null, run = 0, done = null, failed = false;
    const player = typeof Audio === "function" ? new Audio() : null;
    // Does this server have a key? Asked once a tab.
    api.check = () => checked ||= (async () => {
      try {
        let d = JSON.parse(sessionStorage.getItem(KEY) || "null");
        if (!d) { const r = await fetch("/api/voice"); d = r.ok ? await r.json() : { natural: false }; sessionStorage.setItem(KEY, JSON.stringify(d)); }
        api.names = d.names || api.names; api.max = d.max_chars || api.max;
        api.ready = !!d.natural && !!player;
      } catch { api.ready = false; }
      return api.ready;
    })();
    // A browser plays sound only after you've touched the page; Safari wants it per element, so the one player plays a
    // moment of silence on your first tap or key.
    const SILENT = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAZGF0YQAAAAA=";
    const unlock = () => { if (player && !player.src) { player.src = SILENT; player.play().catch(() => {}); } };
    if (player) ["pointerdown", "keydown"].forEach((e) => addEventListener(e, unlock, { once: true, capture: true }));
    function chunks(sentences) {  // the first sentence alone, so the voice starts soon; then up to max characters a clip
      const pieces = sentences.flatMap((x) => (x.length <= api.max ? [x]
        : x.match(new RegExp(`.{1,${api.max - 20}}(?:\\s|$)`, "g")) || [x.slice(0, api.max)]));
      const out = [];
      for (const s of pieces) {
        const last = out.length - 1;
        if (last >= 1 && (out[last] + " " + s).length <= api.max) out[last] += " " + s;
        else out.push(s.trim());
      }
      return out;
    }
    async function fetchClip(who, text) {
      const r = await fetch(`/api/voice/${who}?text=${encodeURIComponent(text)}`);
      if (!r.ok) { failed = true; throw new Error(String(r.status)); }
      return r.blob();
    }
    function play(blob, mine) {
      return new Promise((res) => {
        if (mine !== run) return res(false);
        const url = URL.createObjectURL(blob);
        done = (ok) => { done = null; URL.revokeObjectURL(url); res(ok); };
        player.onended = () => done?.(true);
        player.onerror = () => done?.(false);
        player.src = url;
        player.play().catch(() => done?.(false));
      });
    }
    api.say = async (sentences, as, then) => {
      const mine = ++run;
      if (!(await api.check()) || failed) return mine === run && browserSay(sentences, as, then);
      const parts = chunks(sentences);
      let next = fetchClip(as.who, parts[0]);
      for (let i = 0; i < parts.length; i++) {
        const blob = await next.catch(() => null);
        if (mine !== run) return;
        if (i + 1 < parts.length && blob) next = fetchClip(as.who, parts[i + 1]);
        if (!blob || !(await play(blob, mine))) {
          if (mine === run) browserSay(split(parts.slice(i).join(" ")), as, then);
          return;
        }
        if (mine !== run) return;
      }
      then?.();
    };
    api.stop = () => { run++; if (player) { player.pause(); } done?.(false); };
    api.check();
    return api;
  })();
  // The words of an answer written in Markdown (Kai's, the home page's chats), to read aloud: no stars, links, list marks or emoji.
  const plain = (text) => String(text ?? "").replace(/\[([^\]]+)\]\([^)]*\)/g, "$1").replace(/https?:\/\/\S+/g, "").replace(/[*_`#>]/g, "")
    .replace(/^\s*(?:[-•]|\d+[.)])\s+/gm, "").replace(/[\u{1F000}-\u{1FFFF}\u{2600}-\u{27BF}]/gu, "").replace(/\s+/g, " ").trim();

  // Listen for one thing you say. words(text) runs as you speak (to show it in the box), blocked() if the browser
  // has no permission for the mic, and done(text) once you stop. Returns the recogniser: .abort() drops it, .stop() sends.
  function listen({ words, blocked, done }) {
    const r = new Recognition();
    r.lang = "en-US";
    r.interimResults = true;  // show the words as you speak
    let said = "";
    r.onresult = (e) => { said = Array.from(e.results, (x) => x[0].transcript).join(""); words?.(said); };
    r.onerror = (e) => { if (e.error === "not-allowed" || e.error === "service-not-allowed") blocked?.(); };
    r.onend = () => done?.(said.trim());
    r.start();
    return r;
  }

  return { can, quality, voices, voice, say, early, stop, plain, listen, named, natural };
})();
