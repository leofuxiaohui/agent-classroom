// Kai, the workshop's coach: a drawer on the right of every page (the "Ask Kai" button at the foot of the sidebar).
// Kai is your coach: the guide of every unit. The chat lives in sessionStorage, so it survives page
// changes in this tab. Open it with #kai on any page. The welcome and the suggestion chips are made here from your
// progress, with no model call; a question goes to POST /api/kai (workshop/coach.py), with a compact progress summary.
// Voice is the browser's (web/speech.js, the same code as the mic in Penny's chat), in a different voice from Penny's.
// Not on the store's website: Penny is the only agent there, and Kai gives a tour instead (web/tour.js).
(() => {
  const open = document.getElementById("kai-open");
  if (!open) return;
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const store = (k, fallback) => { try { return JSON.parse(localStorage.getItem(k)) ?? fallback; } catch { return fallback; } };
  const MAX_SIDE = 1568, MAX_BYTES = 4.5 * 1024 * 1024;  // a picture is shrunk to this before it is sent (the server refuses over 5 MB)

  const face = window.face ? window.face("Kai", { size: "sm" }) : "";
  open.querySelector(".kai-face").innerHTML = face;

  // ---- the panel ----
  const panel = document.createElement("aside");
  panel.id = "kai-panel"; panel.setAttribute("role", "dialog"); panel.setAttribute("aria-label", "Kai, your coach"); panel.hidden = true;
  panel.innerHTML = `<header class="kai-head">${window.face ? window.face("Kai", { size: "md" }) : ""}
      <div class="kai-title"><b>Kai · Your coach</b><span>Ask me about building agents</span></div>
      <button type="button" class="kai-x" id="kai-new" title="Start a new chat" aria-label="Start a new chat">New</button>
      <button type="button" class="kai-x" id="kai-close" aria-label="Close Kai">&#x2715;</button></header>
    <button type="button" class="kai-tour" id="kai-tour" hidden></button>
    <div class="kai-log" id="kai-log" role="log" aria-live="polite" aria-label="Chat with Kai"></div>
    <div class="kai-chips" id="kai-chips"></div>
    <div class="kai-quoting" id="kai-quoting" hidden><blockquote></blockquote><button type="button" aria-label="Remove the quote">&#x2715;</button></div>
    <div class="kai-shot" id="kai-shot" hidden><img alt="Your screenshot, attached"><button type="button" aria-label="Remove the picture">&#x2715;</button></div>
    <form class="kai-form" id="kai-form">
      <textarea id="kai-in" rows="1" placeholder="Ask Kai a question…" aria-label="Your question for Kai"></textarea>
      <button type="button" class="kai-btn" id="kai-mic" aria-label="Talk to Kai" aria-pressed="false" hidden><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="3" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg></button>
      <button type="submit" class="kai-send" id="kai-send" aria-label="Send"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg></button>
    </form>
    <p class="kai-foot">Kai is an AI coach and can be wrong. It answers from this workshop's lessons.</p>`;
  document.body.appendChild(panel);
  const $ = (id) => document.getElementById(id);
  const log = $("kai-log"), chips = $("kai-chips"), input = $("kai-in"), form = $("kai-form"), send = $("kai-send"),
    mic = $("kai-mic"), shot = $("kai-shot"), quoting = $("kai-quoting");

  // ---- the chat, kept in this tab ----
  // entries: [{ role: "user"|"assistant", text, img?, quote?, context?, welcome? }]. A welcome is shown but never sent to
  // the model. A quote is words from the page the question is about (web/learn/ask.js): shown over the question, sent with it.
  let S = store_s();
  function store_s() { try { return JSON.parse(sessionStorage.getItem("kai.chat")) || { entries: [], open: false }; } catch { return { entries: [], open: false }; } }
  const save = () => {
    S.entries = S.entries.slice(-40);
    const keep = { ...S, entries: S.entries.map((e) => ({ ...e, img: undefined })) };  // pictures are too big to keep
    try { sessionStorage.setItem("kai.chat", JSON.stringify(keep)); } catch {}
  };
  let attached = null, busy = false, spoken = false, listening = null, talking = false;  // talking: a voice chat is on

  // ---- your progress, from this browser (the keys web/xp.js and web/learn/lesson.js write) ----
  function units() {
    return [...document.querySelectorAll(".side [data-lesson]")].map((a) => ({ id: a.dataset.lesson, href: a.getAttribute("href"),
      name: [...a.childNodes].filter((x) => !x.classList?.contains("side-n")).map((x) => x.textContent).join("").trim(),
      done: !!localStorage.getItem(`learn.done.${a.dataset.lesson}`), optional: a.hasAttribute("data-optional") }));
  }
  function progress() {
    const lv = window.XP ? XP.level() : { xp: 0, n: 1, name: "Newcomer" }, out = {};
    for (const u of units()) {
      const done = store(`learn.done.${u.id}`, null), ans = store(`learn.ans.${u.id}`, {});
      const quick = Object.fromEntries(Object.entries(ans).filter(([k]) => k.startsWith("s:")));  // the server knows which were wrong
      if (done || Object.keys(quick).length)
        out[u.id] = { done: !!done, got: done?.got, of: done?.of, ans: quick, checks: Number(localStorage.getItem(`learn.checks.${u.id}`)) || 0 };
    }
    const last = store("learn.last", null);
    return { xp: lv.xp, level: `${lv.n} (${lv.name})`, units: out, last: last ? { name: last.name, where: last.where } : null };
  }

  // ---- the welcome and the chips: no model call ----
  const path = () => location.pathname;
  // Kai is told the lesson too: in a unit the address ends in the lesson you're reading (/learn/memory#forget).
  const here = () => path() + (/^#[\w-]+$/.test(location.hash) && location.hash !== "#kai" ? location.hash : "");
  function welcome() {
    // The required units, as the sidebar and the certificate count them: the Grow units (data-optional) come after.
    const all = units().filter((u) => !u.optional), done = all.filter((u) => u.done), todo = all.find((u) => !u.done), lv = window.XP ? XP.level() : null;
    const met = localStorage.getItem("kai.met");
    localStorage.setItem("kai.met", "1");
    const bits = [], last = store("learn.last", null), open = last && !last.done && last.href ? last : null;
    if (!done.length && !(lv?.xp)) bits.push(open ? "You've made a start, and that's the hardest part." : "You haven't started a unit yet, and that's a perfectly good place to be.");
    else bits.push(`You've finished **${done.length} of ${all.length}** units and earned **${lv.xp} XP** (level ${lv.n}, ${lv.name}). Nice work.`);
    if (all.length && !todo) bits.push("Every unit is done. You can print your [certificate](/certificate).");
    // learn.last is the screen on show, so on that unit's own page a "pick up" link would point at this very page.
    else if (open && open.href.split("#")[0] === path()) bits.push(`You're in **Unit ${open.n} · ${open.name}**, ${String(open.where || "").toLowerCase()}.`);
    else if (open) bits.push(`Pick up where you left off: [Unit ${open.n} · ${open.name}](${open.href}), ${String(open.where || "").toLowerCase()}.`);
    else if (todo) bits.push(`Next up: [${todo.name}](${todo.href}).`);
    const hi = met ? "Welcome back! I'm here whenever you want a hand." : "Hi, I'm Kai, your coach for this workshop. I can answer questions, help you find things and plan what to learn next.";
    return `${hi}\n\n${bits.join(" ")}`;
  }
  const CHIPS = [
    [/^\/learn\/.+/, ["What's this unit about?", "Give me a hint for where I am", "What should I do next?"]],
    [/^\/units\/?$/, ["Where should I start?", "What should I do next?", "How do I earn badges?"]],
    [/^\/agent/, ["Walk me through what the Agent page shows", "How do the parts fit together?", "What should I do next?"]],
    [/^\/traces/, ["How do I read a trace?", "What do the switches do?", "What is a span?"]],
    [/^\/monitor/, ["What should I watch on Monitor?", "What makes a good alert?", "What should I do next?"]],
    [/^\/review/, ["How do I review conversations well?", "What is error analysis?", "What should I do next?"]],
    [/^\/crm/, ["What is the CRM for?", "How does Penny use this data?", "What should I do next?"]],
    [/^\/desk/, ["What happens when Penny hands off?", "What is the Help desk for?", "What should I do next?"]],
    [/^\/certificate/, ["What have I learned so far?", "What should I do next?", "How do I earn the rest?"]],
    [/^\/$/, ["How does Penny work?", "Where do I start?", "What can I do on this site?"]],
  ];
  const chipsFor = () => (CHIPS.find(([re]) => re.test(path())) || [0, ["What have I learned so far?", "What should I do next?", "Where do I start?"]])[1];

  // ---- drawing ----
  // A little safe Markdown: paragraphs, **bold**, `code`, lists, and links to pages on this site. Everything is escaped first.
  function md(text) {
    const inline = (t) => esc(t).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\[([^\]]+)\]\((\/(?!\/)[^\s)"'<>\\]*)\)/g, '<a href="$2">$1</a>');
    const out = []; let list = null;
    for (const line of String(text).split("\n")) {
      const item = line.match(/^\s*(?:[-*•]|(\d+)[.)])\s+(.*)$/), tag = item ? (item[1] ? "ol" : "ul") : null;
      if (list && list !== tag) { out.push(`</${list}>`); list = null; }
      if (item) { if (!list) out.push(`<${(list = tag)}>`); out.push(`<li>${inline(item[2])}</li>`); }
      else if (line.trim()) out.push(`<p>${inline(line.replace(/^#{1,6}\s+/, ""))}</p>`);
    }
    if (list) out.push(`</${list}>`);
    return out.join("");
  }
  function draw() {
    log.innerHTML = S.entries.map((e) => `<div class="msg ${e.role === "user" ? "user" : "bot"}">${e.img ? `<img class="kai-pic" src="${esc(e.img)}" alt="Your screenshot">` : ""}${e.quote ? `<blockquote class="kai-quote">${esc(e.quote)}</blockquote>` : ""}${md(e.text)}</div>`).join("")
      + (busy && S.entries.at(-1)?.role !== "assistant" ? `<div class="msg bot typing" aria-label="Kai is thinking"><span></span><span></span><span></span></div>` : "");  // his words are coming: no dots
    log.scrollTop = log.scrollHeight;
    // The chips start a chat, as Penny's starters do: they're for the page, not for what you just asked (a quick
    // check's "Ask Kai for more", say), so they go once you've asked anything and come back with New.
    const asked = S.entries.some((e) => e.role === "user");
    chips.innerHTML = busy || asked ? "" : chipsFor().map((c) => `<button type="button" class="du-chip" data-q="${esc(c)}">${esc(c)}</button>`).join("");
  }

  // ---- opening and closing ----
  // On a phone the panel fills the screen (web/sheet.js): Back closes it, it fits above the keyboard, and the cursor
  // only goes in the box when you tap it, so the keyboard doesn't pop up over Kai's answer.
  const FULL = "(max-width: 600px)";
  const typeHere = () => { if (!Sheet.covers(FULL)) input.focus(); };
  function show(on, focus = true) {
    S.open = on; panel.hidden = !on;
    document.body.classList.toggle("kai-open", on);
    open.setAttribute("aria-expanded", on);
    if (on) {
      Sheet.open({ name: "kai", el: panel, close: () => show(false, false), media: FULL });
      fresh();
      tourOffer();
      draw();
      if (focus) typeHere();
    } else { Sheet.shut("kai"); stopTalk(); if (focus) (open.offsetWidth ? open : $("side-tab") || open).focus(); }  // his button hides with the menu
    save();
  }
  // The welcome follows your progress: until you've asked something, it's made again each time the panel opens,
  // when you come back to the tab, and when another tab changes your progress. (A question always sends it fresh.)
  function fresh() {
    if (S.entries.some((e) => !e.welcome)) return;
    S.entries = [{ role: "assistant", text: welcome(), welcome: true }];
  }
  const redo = () => { if (S.open && !busy) { fresh(); draw(); save(); } };
  addEventListener("storage", (e) => { if (/^(learn\.|xp)/.test(e.key || "")) redo(); });
  document.addEventListener("visibilitychange", () => { if (!document.hidden) redo(); });
  open.addEventListener("click", () => show(!S.open));
  // On a page with a tour of its own (the CRM, the Help desk: window.PAGE_TOUR, drawn by web/tour.js), the panel
  // opens with the tour on top, so Kai's button is the way back to it, as on the store. It closes the panel and
  // starts the tour (PAGE_TOUR.start(), set by web/tour.js), as the yellow Tutorial button on Kai's card does, which
  // may be folded away. The page's script sets PAGE_TOUR after this file runs, so it's read here.
  const tourRow = $("kai-tour");
  function tourOffer() {
    const T = window.PAGE_TOUR, go = typeof T?.start === "function";
    tourRow.hidden = !go;
    if (!go) return;
    const where = String(T.name || "").replace(/ tour$/i, "") || "this page";
    tourRow.innerHTML = `<span class="kai-tour-ico" aria-hidden="true">&#9654;</span><span><b>Show me around the ${esc(where)}</b>`
      + `<small>A tutorial, about a minute</small></span>`;
  }
  tourRow.addEventListener("click", () => {
    show(false, false); window.PAGE_TOUR?.start?.(open);
  });
  // Anything with data-kai opens the panel too, like Kai's chips on a unit's Intro. data-kai="a question" asks it.
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-kai]"); if (!b) return;
    e.preventDefault(); show(true); if (b.dataset.kai) ask(b.dataset.kai);
  });
  // Until you've opened Kai once, a note says what Kai is for: once per student, after 20 seconds on a lesson, so
  // it never greets you before you've had a look. It sits to the right of the sidebar, pointing at the button, so
  // the menu above the button (the next unit) stays readable. Not on a phone, where the button is in the top bar.
  if (!localStorage.getItem("kai.met") && !localStorage.getItem("kai.hinted") && /^\/learn\/./.test(location.pathname)) {
    setTimeout(() => {
      if (S.open || !open.offsetWidth || innerWidth <= 860 || localStorage.getItem("kai.met")) return;
      localStorage.setItem("kai.hinted", "1");
      const hint = Object.assign(document.createElement("p"), { className: "kai-hint" });
      hint.setAttribute("role", "status");
      hint.innerHTML = '<span>Stuck, or curious? I\'m Kai, your coach. Ask me anything about this unit.</span>'
        + '<button type="button" aria-label="Close the tip">&#x2715;</button>';
      document.body.append(hint);
      const at = () => { const r = open.getBoundingClientRect(); hint.style.left = `${r.right + 14}px`; hint.style.top = `${r.top + r.height / 2}px`; };
      const gone = () => { hint.remove(); removeEventListener("resize", at); removeEventListener("scroll", at, true); };
      at(); addEventListener("resize", at); addEventListener("scroll", at, true);
      hint.querySelector("button").addEventListener("click", gone);
      open.addEventListener("click", gone, { once: true });
    }, 20000);
  }
  $("kai-close").addEventListener("click", () => show(false));
  $("kai-new").addEventListener("click", () => { S.entries = []; attached = null; shot.hidden = true; unquote(); stopTalk(); ready(); show(true); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && S.open) show(false); });
  chips.addEventListener("click", (e) => { const b = e.target.closest("[data-q]"); if (b) ask(b.dataset.q); });
  // #kai or ?kai opens it. It also stays open across pages, but not on a phone, where it would cover the page you
  // just opened from one of its links.
  const asked = location.hash === "#kai" || new URLSearchParams(location.search).has("kai");
  if (asked || (S.open && !Sheet.covers(FULL))) show(true, location.hash === "#kai");
  else S.open = false;

  // ---- asking ----
  // A quote waiting for your question: "Ask Kai" on words you selected in a lesson (web/learn/ask.js). It shows over the
  // box until you send, and goes with that question. Sent with the box empty, it asks what the words mean.
  const ABOUT = "What does this mean?";
  let quoted = null;
  function unquote() { quoted = null; quoting.hidden = true; ready(); }
  quoting.querySelector("button").addEventListener("click", () => { unquote(); typeHere(); });
  async function ask(text, viaVoice = false, context = "", quote = "") {
    text = text.trim();
    if (!text && !attached && quoted) text = ABOUT;
    if ((!text && !attached) || busy) return;
    if (!quote && quoted) ({ quote, context } = { quote: quoted.quote, context: [context, quoted.context].filter(Boolean).join("\n\n") });
    unquote();
    if (!viaVoice) stopTalk();  // typed, a chip or a question from the page: the voice chat ends
    spoken = viaVoice;
    const img = attached;
    S.entries.push({ role: "user", text: text || "What do you see here?", img, ...(quote ? { quote } : {}), ...(context ? { context } : {}) });
    attached = null; shot.hidden = true; input.value = ""; fit();
    busy = true; send.disabled = true; draw(); save();
    const messages = S.entries.filter((e) => !e.welcome).slice(-12).map((e) => ({ role: e.role, content: e.context ? `${e.text}\n\n${e.context}` : e.text }));
    // His words show as he writes them (web/stream.js), and asked out loud he starts speaking on his first sentence.
    let writing = null, frame = 0;
    const early = spoken && talking ? Speech.early(voice) : null;
    try {
      const r = await fetch("/api/kai", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages, page: here(), progress: progress(), image: img || undefined, stream: true }) });
      if (!r.ok) {
        const data = await r.json().catch(() => ({}));
        throw new Error(typeof data.detail === "string" ? data.detail : `Something went wrong (${r.status}).`);
      }
      let words = "";
      const data = await Live.read(r, (ev) => {
        words = ev.reset ? "" : words + (ev.text || "");
        if (!writing && words) S.entries.push((writing = { role: "assistant", text: "" }));
        if (writing) writing.text = words;
        if (!frame) frame = requestAnimationFrame(() => { frame = 0; draw(); });
        if (early && talking && early.add(Speech.plain(words))) speaking();
      });
      if (writing) writing.text = data.reply; else S.entries.push({ role: "assistant", text: data.reply });
      if (spoken) speak(data.reply, early);
    } catch (err) {
      if (writing) S.entries.splice(S.entries.indexOf(writing), 1);
      S.entries.push({ role: "assistant", text: `I couldn't answer just now. ${err.message || ""} Please try again in a moment.` });
      if (spoken) stopTalk();
    }
    cancelAnimationFrame(frame); writing = null;
    busy = false; ready(); draw(); save(); typeHere();
  }
  form.addEventListener("submit", (e) => { e.preventDefault(); ask(input.value); });
  // Other pages can hand Kai a question: "Ask Kai why" on a wrong answer in a lesson (web/learn/lesson.js). A code
  // peek (web/learn/code.js) adds the code as context: Kai reads it with the question, the chat shows only the question.
  // opts.quote shows words from the page over the question (web/learn/ask.js). Kai.quote(words) puts them over the box
  // instead, for a question you type yourself.
  window.Kai = {
    ask: (text, opts = {}) => { if (!S.open) show(true, false); ask(text, false, opts.context || "", opts.quote || ""); },
    quote: (words, opts = {}) => {
      quoted = { quote: words, context: opts.context || "" };
      quoting.querySelector("blockquote").textContent = words; quoting.hidden = false; ready();
      if (!S.open) show(true, false);
      input.focus();
    },
    open: () => { if (!S.open) show(true); },  // your team's Kai card on Your progress (web/you.html)
  };
  // The send arrow is grey until there's something to send (words, a quote or a screenshot), as on the store.
  function ready() { send.disabled = busy || (!input.value.trim() && !attached && !quoted); }
  const fit = () => { input.style.height = "auto"; input.style.height = Math.min(input.scrollHeight, 120) + "px"; ready(); };
  ready();
  input.addEventListener("input", fit);
  input.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); } });

  // ---- pictures: paste a screenshot (no paperclip, so the box looks like Penny's); shrunk to 1568 px on the long side, as a JPEG ----
  async function shrink(file) {
    const bmp = await createImageBitmap(file), k = Math.min(1, MAX_SIDE / Math.max(bmp.width, bmp.height));
    const c = document.createElement("canvas");
    c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
    const g = c.getContext("2d");
    g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height);  // a transparent PNG would turn black as a JPEG
    g.drawImage(bmp, 0, 0, c.width, c.height);
    let q = 0.85, url = c.toDataURL("image/jpeg", q);
    while (url.length * 0.75 > MAX_BYTES && q > 0.3) url = c.toDataURL("image/jpeg", (q -= 0.15));
    return url;
  }
  async function attach(file) {
    if (!file || !file.type.startsWith("image/")) return;
    try {
      attached = await shrink(file);
      shot.querySelector("img").src = attached; shot.hidden = false; ready(); typeHere();
    } catch { S.entries.push({ role: "assistant", text: "I couldn't read that picture. Try a PNG or JPEG screenshot." }); draw(); }
  }
  shot.querySelector("button").addEventListener("click", () => { attached = null; shot.hidden = true; ready(); typeHere(); });
  document.addEventListener("paste", (e) => {
    if (!S.open) return;
    const f = [...(e.clipboardData?.files || [])].find((x) => x.type.startsWith("image/"));
    if (f) { e.preventDefault(); attach(f); }
  });

  // ---- voice: the store's loop (web/widget.js), with web/speech.js shared with Penny's chat ----
  // Press the mic and talk: Kai answers out loud, then listens again on his own, and saying nothing ends it. While he
  // speaks the mic is a stop square; his header says what he's doing (is listening, is thinking…, is speaking).
  if (Speech.can) mic.hidden = false;
  const sub = panel.querySelector(".kai-title span"), SUB = sub.textContent, ASK = input.placeholder, MIC = mic.innerHTML,
    STOP = `<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6.5" y="6.5" width="11" height="11" rx="2" fill="currentColor"/></svg>`;
  function role(words) { sub.textContent = words || SUB; sub.classList.toggle("kai-live", !!words); }
  function micSpeaks(on) {
    mic.classList.toggle("speaking", on); mic.innerHTML = on ? STOP : MIC;
    mic.setAttribute("aria-label", on ? "Stop Kai" : talking ? "Stop talking" : "Talk to Kai");
  }
  function setTalking(on) {
    talking = on;
    micSpeaks(false);
    mic.classList.toggle("on", on); mic.setAttribute("aria-pressed", on);
    input.placeholder = on ? "Listening…" : ASK;
    if (!on) { listening?.abort(); listening = null; Speech.stop(); role(""); }
  }
  function stopTalk() { if (talking) setTalking(false); else Speech.stop(); }
  function hear() {  // listen for one thing you say, then ask it
    if (!talking) return;
    micSpeaks(false);
    input.placeholder = "Listening…"; role("is listening");
    listening = Speech.listen({
      words: (said) => { input.value = said; fit(); },
      blocked: () => { S.entries.push({ role: "assistant", text: "The browser blocked the microphone. Allow it for this site, then press the mic again." }); draw(); setTalking(false); },
      done: (said) => {
        listening = null;
        if (!talking) return;
        input.value = ""; fit();
        if (said) { input.placeholder = "Kai is answering…"; role("is thinking…"); ask(said, true); }
        else setTalking(false);  // you said nothing: the voice chat ends, press the mic to start again
      },
    });
  }
  mic.addEventListener("click", () => {
    if (talking) return setTalking(false);  // press again to stop, even mid-sentence
    if (busy) return;
    setTalking(true);
    hear();
  });
  // Kai's voice: just as good as Penny's, but never the same one, so you can tell coach and agent apart by ear.
  let voice = null;
  // Where the server has an ElevenLabs key he speaks as Mark (web/speech.js, natural), and the tooltip says so.
  Speech.voice("kai", (v) => { voice = v; if (Speech.named(v)) mic.title = `Kai speaks with: ${Speech.named(v)}`; });
  function speak(text, early) {  // Kai writes Markdown: read the words, not the stars, links and emoji; then it's your turn again
    if (!talking) return;
    const plain = Speech.plain(text);  // early: he began on his first sentence (Speech.early), and goes on from there
    if (!(early ? early.end(plain, hear) : Speech.say(plain, voice, hear))) return hear();
    speaking();
  }
  function speaking() { micSpeaks(true); input.placeholder = "Kai is speaking…"; role("is speaking"); }
})();
