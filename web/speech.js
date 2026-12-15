// The browser's voice, shared by Penny's chat (web/widget.js), Kai's panel (web/kai.js) and the home page's two chats
// (web/landing.html), so they never drift apart.
// The browser does both ends: SpeechRecognition turns what you say into text, and speechSynthesis reads an answer aloud.
// Chrome and Edge send your audio to their speech service; Safari uses Apple's. Firefox can't listen, so it gets no mic.
// Nothing here calls the model: each page sends the words it heard to its own agent (/api/chat or /api/kai).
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
    return { penny: { voice: penny, pitch: 1 }, kai: kai ? { voice: kai, pitch: 1 } : { voice: penny, pitch: 0.85 } };
  }
  // voice("penny" or "kai", fn): fn gets that speaker's voice now, and again when the list changes (it loads late).
  function voice(who, fn) {
    if (!synth) return;
    const pick = () => fn(voices()[who]);
    pick();
    synth.addEventListener("voiceschanged", pick);
  }

  // Read text aloud, one sentence at a time: Chrome's Google voices stop after about 15 seconds of one long utterance.
  // "$12.50" stays one piece. then() runs after the last sentence; false when there was nothing to say.
  function say(text, as, then) {
    if (!synth) return false;
    const sentences = String(text).split(/(?<=[.!?])\s+/).filter((s) => s.trim());
    synth.cancel();
    if (!sentences.length) return false;
    sentences.forEach((s, i) => {
      const u = new SpeechSynthesisUtterance(s);
      u.lang = as?.voice?.lang || "en-US";
      if (as?.voice) u.voice = as.voice;
      if (as?.pitch) u.pitch = as.pitch;
      if (then && i === sentences.length - 1) u.onend = then;
      synth.speak(u);
    });
    return true;
  }
  const stop = () => synth?.cancel();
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

  return { can, quality, voices, voice, say, stop, plain, listen };
})();
