// The chat widget: a few DOM nodes and one fetch to /api/chat.
// The agent runs on the server; this file only shows its answers.
// After a hand-off it polls for replies from the person on the Help desk (/desk).
// The mic button turns it into a voice agent: the browser listens and reads the answers aloud (see "voice" below, and web/speech.js).
// The layout follows the common support-messenger pattern: header with who you're
// talking to, a menu, timestamped replies, and a way to reach a person at any time.
//
// You are the customer: the one marked "you" in data/orders.json (a store without one: its first customer).
// To try Penny as Maya, Jordan or Sam, the ··· menu has "Sign in as" (customerMenu below): the whole store follows,
// the chat, the cart and Orders, until you go back to you. On the Agent page, the builder's bench, the same list is
// "Test as" and picks who Penny serves there only.
// Your chat is kept in this browser (localStorage), so it survives
// moving between pages; the Agent page's bench keeps a chat of its own. "New chat" in the ··· menu starts over. The server keeps its own
// copy of the history (data/conversations.json), which is what Penny actually remembers.
(() => {
  const bot = STORE.assistant;
  const onAgent = location.pathname === "/agent";  // the switches live there
  // On the Agent page Penny isn't a bubble: she sits in the page, on the test bench (#bench in web/agent.html), as
  // the agent you're building, always open. On a phone the bench is a card, and its Test button opens her full screen.
  const bench = onAgent && document.getElementById("bench");
  const KEEP = 100;  // messages kept per customer
  // The Help desk's walkthrough opens the store with a message typed in: /shop?chat=...
  // It starts a fresh chat and fills in the message, but doesn't send it: the person presses Enter.
  const link = new URLSearchParams(location.search);
  const linked = { chat: link.get("chat") };
  if (linked.chat) {
    link.delete("chat");
    history.replaceState(null, "", location.pathname + (link.size ? "?" + link : "") + location.hash);
  }
  let customer = localStorage.getItem("cl.customer") || "cust_you";  // set for real once /api/customers answers
  let myName = "there";
  const GUEST = "guest";  // not signed in (tools.GUEST): Penny answers general questions only
  let chat = null;   // {conversation, seen, mode, agent, entries: [{kind, text, from, t, ...}]}
  let config = null;  // /api/config as last read: the switches and the finished agent's own
  let poll = null;

  // Escape first, then add the little formatting the agent uses (bold, lists, paragraphs).
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  function render(text) {
    const blocks = esc(text).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").split(/\n{2,}/);
    return blocks.map((b) => {
      const lines = b.split("\n");
      if (lines.every((l) => /^\d+\.\s/.test(l))) return "<ol>" + lines.map((l) => `<li>${l.replace(/^\d+\.\s/, "")}</li>`).join("") + "</ol>";
      if (lines.every((l) => /^[-*]\s/.test(l))) return "<ul>" + lines.map((l) => `<li>${l.replace(/^[-*]\s/, "")}</li>`).join("") + "</ul>";
      return `<p>${lines.join("<br>")}</p>`;
    }).join("");
  }
  const icon = {
    down: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"/></svg>`,
    mic: `<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3" fill="currentColor"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>`,
    steps: `<svg class="cl-steps-i" viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M15.5 15.5L21 21" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>`,  // a magnifier: look into how she decided
    stop: `<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6.5" y="6.5" width="11" height="11" rx="2" fill="currentColor"/></svg>`,
    send: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M6 11l6-6 6 6" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"/></svg>`,
  };

  // Penny floats at the top of the chat, over the conversation, with a pill under her that says what she's doing. Each
  // pose is a cut-out picture, web/art/penny/<pose>.webp, with a little motion (style.css). She knows only what this
  // page knows, so the pose follows what the page can see:
  //   idle, between turns: peek, then sleep. The headset check is for a live mic or a handoff.
  //   working, while /api/chat runs the loop: thinking at first (the model reads your message), then a guess from your
  //     words at what she'll look up (guess() below), meditating if it takes a while, and wonder if it goes wrong.
  //   done, for a few seconds after an answer: what the loop did, from its tools and sources: celebrate (the cart),
  //     thumbs-up (your orders), bulb-wave (the help center), star or wave (an answer of her own).
  // A pose that says what she did always means it. Where a pose means nothing in particular, she varies it (NEUTRAL):
  // plain replies in text or voice, and the guess for "anything else". No random poses while idle.
  // Every few seconds she blinks: a <pose>-blink.webp frame shows for a moment. A pose listed in LOOPS plays
  // web/art/penny/<pose>.mp4 instead, a short video that loops (web/art/penny/README.md); if it won't play, the picture stays.
  const IDLE = ["wave", "peek", "glance", "doze", "celebrate", "thumbs-up", "bulb-wave", "star"];  // resting, or just done
  const WORKING = ["thinking", "binoculars", "reading", "laptop", "meditating", "wonder"];  // while the loop runs
  const WORDS = { idle: "", working: "is working", done: "has an answer" };  // the pill under her name; idle: just her name
  const FIRST = { idle: "peek", working: "thinking", done: "star" };  // the pose for a state when none is given
  const BLINKS = ["wave", "bulb-wave"];  // peek shares the wave eyelids
  const GESTURES = ["g-tilt", "g-hop", "g-wiggle"];
  const NEUTRAL = { done: ["star", "wave"], working: ["laptop", "thinking"], rest: ["star", "glance"] };  // say nothing
  const pick = (list) => list[Math.floor(Math.random() * list.length)];
  const LOOPS = new Set([]);  // e.g. new Set(["wave"]) once web/art/penny/wave.mp4 is there
  const ART = `/static/art/${encodeURIComponent(bot.split(" ")[0].toLowerCase())}/`;  // an assistant without these keeps its face
  const eyes = ART === "/static/art/penny/" ? '<i class="penny-eyes"></i>' : "";
  const greeting = eyes ? FIRST.idle : "wave";
  const src = (name) => (name === greeting ? `src="${ART}${name}.webp"` : `data-src="${ART}${name}.webp"`);  // the rest load when the chat opens
  const owlHTML = `<span class="cl-owl" id="cl-owl" data-state="idle" data-pose="${greeting}" data-motion="idle" aria-hidden="true"><span class="cl-owl-b"><span class="penny-head">` +
    [...IDLE, ...WORKING].map((p) => `<img ${src(p)} alt="" data-pose="${p}"${p === greeting ? ' class="on"' : ""}>` +
      (LOOPS.has(p) ? `<video data-src="${ART}${p}.mp4" data-pose="${p}" muted loop playsinline preload="auto" aria-hidden="true"></video>` : "")).join("") +
    eyes + BLINKS.map((p) => `<img ${src(p + "-blink")} alt="" data-lid="${p}">`).join("") +
    '<i class="cl-owl-glow"></i></span></span></span>';

  // The button that opens the chat is Penny herself, with a green dot: she's here. Now and then she hops (style.css).
  const closedFace = (pose = greeting) => {
    const portrait = eyes ? face(bot, { size: "lg", pose }) : face(bot, { size: "lg" });
    const head = eyes ? `<span class="penny-head" aria-hidden="true">${portrait}${eyes}<img class="lid" src="${ART}wave-blink.webp" alt=""></span>` : portrait;
    return head + '<i class="cl-on" aria-hidden="true"></i>';
  };
  const launch = Object.assign(document.createElement("button"), { id: "cl-launch", title: `Chat with ${bot}`, innerHTML: closedFace() });
  const fab = bench && Object.assign(document.createElement("button"), { type: "button", id: "bench-fab", className: "bench-fab" });
  launch.dataset.pose = greeting;
  launch.setAttribute("aria-label", `Chat with ${bot}`);
  const panel = Object.assign(document.createElement("div"), { id: "cl-panel" });
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-label", `${STORE.name} chat`);
  panel.innerHTML = `
    <div class="cl-top" id="cl-top"><span class="cl-blur" aria-hidden="true"><span></span><span></span><span></span></span>
    <div class="cl-head"><button type="button" class="cl-me" id="cl-me" aria-expanded="false" aria-controls="cl-how" title="See how ${esc(bot)} decided">${owlHTML}
      <span class="cl-pill"><b>${esc(bot)}</b><span id="cl-status"></span></span></button>
      <span class="cl-tools"><button type="button" class="cl-icon" id="cl-more" aria-label="More options" aria-expanded="false">···</button>
      <button type="button" class="cl-icon" id="cl-close" aria-label="Close chat">✕</button></span>
      <div class="cl-menu" id="cl-menu" hidden>
        <button type="button" id="cl-expand">Expand window</button>
        <button type="button" id="cl-new">New chat</button>
        <button type="button" id="cl-person">Talk to a person</button>
      </div>
      <div class="cl-how" id="cl-how" role="region" aria-label="How ${esc(bot)} decided"></div></div>
    <div class="cl-who" id="cl-who" hidden></div>
    <div class="cl-switches" id="cl-switches" hidden></div></div>
    <div class="cl-log" id="cl-log" aria-live="polite"></div>
    <form class="cl-form" id="cl-form"><textarea id="cl-input" rows="1" placeholder="Ask a question…" aria-label="Message"></textarea>
      <button type="button" id="cl-mic" aria-label="Talk to ${esc(bot)}" aria-pressed="false" title="Talk to ${esc(bot)}" hidden>${icon.mic}</button>
      <button id="cl-send" aria-label="Send" disabled>${icon.send}</button></form>`;
  if (bench) {
    panel.classList.add("docked");
    panel.setAttribute("role", "region");
    panel.setAttribute("aria-label", `Test bench: ${bot}`);
    WORDS.idle = "the agent you're building";  // under her name, between turns
    bench.append(panel);
  } else document.body.append(launch, panel);

  // On a phone her button steps off the right edge while you scroll down, so it doesn't sit on the › of a row, and
  // comes back when you scroll up, stop for a moment or reach the end (the iOS Simulator walk, 2026-12-18).
  if (!bench) {
    const phone = matchMedia("(max-width: 860px)");
    let lastY = scrollY, rest = 0;
    const tuck = (on) => launch.classList.toggle("tuck", on);
    addEventListener("scroll", () => {
      const y = scrollY, end = y + innerHeight >= document.documentElement.scrollHeight - 40;
      clearTimeout(rest);
      if (!phone.matches || panel.classList.contains("open")) return tuck(false);
      if (y > lastY + 4 && y > 120 && !end) tuck(true);
      else if (y < lastY - 4 || end) tuck(false);
      lastY = y;
      rest = setTimeout(() => tuck(false), 900);
    }, { passive: true });
  }

  // The first time you open the store, Penny says hello from a bubble by her button, once per browser (cl.hello).
  // Tap it to open the chat, or ✕ to put it away; it goes by itself after a few seconds too.
  const bubble = Object.assign(document.createElement("div"), { id: "cl-hello", hidden: true });
  bubble.setAttribute("role", "status");
  bubble.innerHTML = `<button type="button" class="cl-hello-go"><b>Hi, I'm ${esc(bot)}!</b> Ask me about an order, a return or a product.</button>
    <button type="button" class="cl-hello-x" aria-label="Dismiss">✕</button>`;
  document.body.append(bubble);
  function hello(show) {
    if (!show) { bubble.hidden = true; return; }
    localStorage.setItem("cl.hello", "1");
    bubble.hidden = false;
    setTimeout(() => hello(false), 9000);
  }
  bubble.querySelector(".cl-hello-go").addEventListener("click", () => { hello(false); toggle(true); });
  bubble.querySelector(".cl-hello-x").addEventListener("click", () => hello(false));
  if (document.body.classList.contains("site") && !localStorage.getItem("cl.hello") && !localStorage.getItem("cl.open") && !linked.chat)
    // Not while a tour card is up: its first card already says hi from her button, and two cards would stack there
    setTimeout(() => { if (!panel.classList.contains("open") && !document.querySelector("#tour:not([hidden])")) hello(true); }, 1500);
  const $ = (id) => panel.querySelector("#" + id);
  const log = $("cl-log"), input = $("cl-input"), who = $("cl-who"), menu = $("cl-menu"), send = $("cl-send");

  // The top (Penny, Test as on the Agent page, the switches strip) floats over the conversation, which scrolls up under
  // it into a soft blur (style.css .cl-blur). The log starts below it: --cl-top is its height.
  // Penny is full size at the top of the chat. Scroll down into it (an answer does that) and she shrinks to one row
  // beside her pill, so the answers get the room; back at the top she's full size again. The log keeps the full
  // header's padding the whole time, so nothing in it moves when she changes size (and it can't flip back and forth).
  const topbar = $("cl-top");
  let small = false;
  new ResizeObserver(() => { if (!small) panel.style.setProperty("--cl-top", `${topbar.offsetHeight}px`); }).observe(topbar);
  log.addEventListener("scroll", () => {
    const s = log.scrollTop > (small ? 4 : 24);
    if (s !== small) topbar.classList.toggle("small", small = s);
  }, { passive: true });
  // When the log gets shorter (a phone's keyboard opens, or the box grows a line), its bottom stays where it was: on an
  // iPhone the keyboard left the starter questions under the box (the iOS Simulator pass, 2026-12-18).
  let logH = 0;
  new ResizeObserver(() => {
    const h = log.clientHeight;
    if (h && h < logH) log.scrollTop += logH - h;
    logH = h;
  }).observe(log);

  // ---- Penny's avatar --------------------------------------------------------------
  let owl = $("cl-owl"), owlTimer = null;
  const status = $("cl-status"), me = $("cl-me");
  owl.querySelector("img.on").addEventListener("error", () => { owl.outerHTML = face(bot); owl = null; });
  owl.querySelectorAll("video").forEach((v) => v.addEventListener("error", () => {  // the loop won't play: the picture stays
    LOOPS.delete(v.dataset.pose);
    v.remove();
    if (owl) owl.classList.toggle("video", LOOPS.has(owl.dataset.pose));
  }));
  const wake = () => owl?.querySelectorAll("[data-src]").forEach((el) => { el.src = el.dataset.src; el.removeAttribute("data-src"); });
  let working = [];  // the timed poses while the loop runs
  function show(state, { pose = FIRST[state], words = WORDS[state], motion = state, hold = 0, keep = false } = {}) {  // hold: ms before she rests again
    status.textContent = words;
    me.setAttribute("aria-label", `${bot}${words ? " " + words : ""}. See how ${bot} decided`);
    if (!keep) { working.forEach(clearTimeout); working = []; }
    if (!owl) return;
    clearTimeout(owlTimer);
    wake();
    owl.classList.remove("blink");
    owl.dataset.state = state;
    owl.dataset.pose = pose;
    owl.dataset.motion = motion;
    owl.classList.toggle("video", LOOPS.has(pose));
    if (!pennyFront(owl) || motion !== "idle") owl.classList.remove(...GESTURES);
    if (panel.classList.contains("open")) idle.wait(canIdle());
    owl.querySelectorAll("[data-pose]").forEach((el) => {
      el.classList.toggle("on", el.dataset.pose === pose);
      if (el.tagName === "VIDEO") el.dataset.pose === pose ? el.play().catch(() => {}) : el.pause();
    });
    if (hold) owlTimer = setTimeout(rest, hold);
  }
  function rest() {  // between turns; with a person on the chat the pill says so
    const person = chat?.agent && chat.agent !== "Support" ? chat.agent : "a person";
    if (chat?.mode === "human") return show("idle", { words: `passed you to ${person} from Support`, motion: "wait" });
    if (chat?.mode === "waiting") return show("idle", { pose: "glance", words: "is getting you a person", motion: "wait" });
    if (owl && input.value.trim()) return show("idle", { pose: "reading", motion: "read" });  // you're still typing: she reads along
    show("idle", { pose: eyes ? idle.pose() : greeting });
  }
  const resting = () => owl && owl.dataset.state === "idle" && !["listen", "talk"].includes(owl.dataset.motion);
  // While the loop runs the server says each tool she picks, as she picks it (ask() below, web/stream.js). Until the
  // first one, after a moment of thinking she takes a guess from your words; the real step replaces it.
  function guess(message) {
    const m = message.toLowerCase();
    if (/\b(order|track|ship|deliver|arriv|return|refund|exchange|package|parcel)/.test(m)) return "binoculars";
    if (/\b(how|why|care|clean|season|wash|warrant|polic|guarantee|safe)/.test(m)) return "reading";
    return pick(NEUTRAL.working);  // the catalog, the cart, anything else
  }
  function busy(message) {
    show("working", { words: "is thinking", motion: "ponder" });
    const next = guess(message);
    working = [
      setTimeout(() => show("working", { pose: next, motion: { laptop: "working", thinking: "ponder" }[next] || "wait", keep: true }), 1200),
      setTimeout(() => show("working", { pose: "meditating", words: "is still working", motion: "wait", keep: true }), 9000),
    ];
  }
  const CART_TOOLS = ["add_to_cart", "remove_from_cart", "set_cart_quantity"];  // the tools that change the cart
  function react(data) {  // what the loop did, from the answer: the cart, then orders, then articles
    if (data.handed_off || data.mode !== "bot") return rest();
    const used = data.tools_called || [];
    // A cart tool that was refused (12 kettles, a sold-out color) changed nothing: only a change opens /cart.
    const changed = data.opens === "/cart";
    const [pose, words] = changed && used.includes("add_to_cart") ? ["celebrate", "added it to your cart"]
      : changed && used.some((t) => CART_TOOLS.includes(t)) ? ["celebrate", "updated your cart"]
      : used.some((t) => /order|return/.test(t)) ? ["thumbs-up", "checked your orders"]
      : data.sources?.length ? ["bulb-wave", "found it in the help center"] : [fidget(), WORDS.done];
    show("done", { pose, words, hold: 6000 });
  }
  function fidget() {  // Keep the headset and star for spoken replies.
    return talking ? pick(NEUTRAL.rest) : pick(NEUTRAL.done);
  }
  (function blink() {  // now and then, not on a beat; not with less motion
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    setTimeout(() => {
      const target = panel.classList.contains("open") ? owl : launch;
      if (!document.hidden && target && (target === launch ? eyes && pennyFront(launch) : pennyFront(owl) || BLINKS.includes(owl.dataset.pose))) {
        target.classList.add("blink");
        setTimeout(() => target.classList.remove("blink"), 140);
      }
      blink();
    }, 2200 + Math.random() * 3800);
  })();
  if (eyes) pennyGaze(() => {
    if (!panel.classList.contains("open")) return pennyFront(launch) && launch;
    return canIdle() && pennyFront(owl) && owl;
  });
  const canIdle = () => !!eyes && owl && owl.dataset.state === "idle" && owl.dataset.motion === "idle"
    && !owl.classList.contains("video") && status.textContent === WORDS.idle && !input.value.trim();
  function setButtonPose(button, pose) {
    const portrait = button.querySelector(".face img");
    if (!portrait || !eyes) return;
    button.classList.remove("blink");
    button.dataset.pose = pose;
    pennyPortrait(portrait, `${ART}${pose}.webp`,
      !document.hidden && !matchMedia("(prefers-reduced-motion: reduce)").matches);
  }
  const idle = pennyIdle(() => {
    if (!panel.classList.contains("open")) setButtonPose(fab || launch, "doze");
    else if (canIdle()) rest();
  });
  idle.wait(!!eyes && !bench);
  // Tap her while she sleeps, on her button or at the top of the chat, and she wakes with a hop: a fresh 20 seconds.
  const asleep = (el) => !!eyes && el?.dataset.pose === "doze";
  const hop = () => {
    if (!owl || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    owl.classList.remove(...GESTURES); void owl.offsetWidth; owl.classList.add("g-hop");
  };
  // Only the awake, idle portrait takes a small gesture.
  owl?.addEventListener("animationend", () => owl?.classList.remove(...GESTURES));
  (function gesture() {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    setTimeout(() => {
      if (resting() && pennyFront(owl) && owl.dataset.motion === "idle" && !status.textContent && !document.hidden
        && panel.classList.contains("open") && !owl.classList.contains("video") && !GESTURES.some((g) => owl.classList.contains(g)))
        owl.classList.add(pick(GESTURES));
      gesture();
    }, 8000 + Math.random() * 4000);
  })();

  // ---- the saved chat ----------------------------------------------------------
  // One chat per customer, and the bench keeps its own: a test there starts clean, not mid-way through a store chat,
  // and New chat on one page leaves the other alone. Both start "cl.chat." so the demo reset (cart.js) clears both.
  const key = (c) => (onAgent ? "cl.chat.bench." : "cl.chat.") + c;
  const save = () => { chat.entries = chat.entries.slice(-KEEP); localStorage.setItem(key(customer), JSON.stringify(chat)); benchSync(); };
  // The Agent page walks the bench's runs step by step (web/agent.html, section 2): tell it whenever this chat changes.
  const benchSync = () => { if (bench) { copyChip(); window.dispatchEvent(new CustomEvent("bench-chat", { detail: { customer, name: myName, entries: chat.entries } })); } };
  // The bench header says when this chat's copy of the store was made (copy_store in server.py): at its first
  // message, and again at New chat. Nothing goes back to the store.
  const copyChip = () => {
    const el = document.getElementById("bench-copy");
    if (!el) return;
    el.textContent = chat.copied ? `🧺 Copied from the store at ${when(chat.copied)}`
      : chat.conversation ? "🧺 New chat copies the store as it is now" : "🧺 Your first message copies the store";
    el.title = chat.copied ? "New chat copies it again" : "";
  };
  const fresh = () => ({ conversation: null, ticket: null, seen: 0, mode: "bot", agent: null, entries: [] });

  // The local time of each reply on a 24-hour clock, like "20:07"; from another day, "Nov 23, 20:07".
  const when = (t) => {
    const d = new Date(t), time = d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
    return d.toDateString() === new Date().toDateString() ? time : `${d.toLocaleDateString([], { month: "short", day: "numeric" })}, ${time}`;
  };

  const money = (n) => `$${Number(n).toFixed(Number.isInteger(n) ? 0 : 2)}`;
  const card = (p) => `<article class="cl-prod${p.in_stock ? "" : " out"}">
      <a class="cl-prod-pic" href="${esc(p.url)}" tabindex="-1" aria-hidden="true">${p.image ? `<img src="${esc(p.image)}" alt="" loading="lazy">` : ""}</a>
      <div class="cl-prod-body"><a class="cl-prod-name" href="${esc(p.url)}">${esc(p.title)}</a>
        <p><b>${money(p.price)}</b> · <span>${esc(p.stock)}</span></p>
        <div class="cl-prod-btns"><a class="cl-prod-view" href="${esc(p.url)}">View</a>${!p.in_stock ? ""
          : p.pick ? `<a class="cl-prod-add" href="${esc(p.url)}">Pick a ${esc(p.pick)}</a>`
          : `<button type="button" class="cl-prod-add" data-add="${esc(p.title)}">Add to cart</button>`}</div>
        <small class="cl-prod-said" role="status"></small></div></article>`;

  // One entry -> its bubble. Entries are data (not HTML), so a saved chat is re-rendered the same way.
  function draw(e) {
    const el = document.createElement("div");
    if (e.kind === "note") { el.className = "msg note"; el.textContent = e.text; }
    else {
      el.className = { user: "msg user", bot: "msg bot", human: "msg bot human" }[e.kind];
      let extra = "";
      if (e.handed_off) extra += `<div class="badge">Passed to Support · ticket ${esc(e.handed_off)}</div>`;
      if (e.sources?.length) extra += `<div class="cl-src"><small>Sources</small>${e.sources.map((s) => s.url ? `<a href="${esc(s.url)}">${esc(s.title)}</a>`
        : `<span title="Members only: it has no page on the help center">🔒 ${esc(s.title)}</span>`).join("")}</div>`;
      // The products her answer names, each as a small card: picture, name, price, stock, View and Add to cart
      // (the same /api/cart/add as the product page). One that needs a color or size first opens its page to pick.
      const prods = (e.products || []).filter((p) => /^\/shop\//.test(p.url || "") && p.price !== undefined);
      if (prods.length) extra += `<div class="cl-prods">${prods.map(card).join("")}</div>`;
      // Pages Penny offered with show_page. The server built each address from the catalog; only this site's own pages.
      const links = (e.links || []).filter((l) => /^\/(?!\/)/.test(l.url) && !prods.some((p) => p.url === l.url));
      if (links.length) extra += `<div class="cl-links">${links.map((l) => `<a class="cl-link" href="${esc(l.url)}">Open ${esc(l.title)} →</a>`).join("")}</div>`;
      if (e.limit) extra += `<div class="cl-limit" data-limit="${Number(e.limit)}" tabindex="-1" hidden></div>`;  // limitNotes() fills it
      if (e.opened) extra += `<div class="cl-opened">↗ Opened ${esc(e.opened)}</div>`;  // the chat went there itself
      el.innerHTML = render(e.text) + extra;
    }
    if (e.trace_id) el.dataset.trace = e.trace_id;
    log.append(el);
    if (e.limit) limitNotes();
    if (e.from) {  // a name and a time under each reply, centred, like "Penny · 20:07"; a person on the team has their face too
      const stamp = Object.assign(document.createElement("div"), { className: "cl-stamp" });
      const pic = e.kind === "human" ? face(e.from, { size: "xs", art: TEAM_ART }) : "";  // Penny's is at the top already
      const at = e.t ? ` · <time datetime="${new Date(e.t).toISOString()}">${when(e.t)}</time>` : "";
      // Under a reply she can explain, her name and time are a button: it opens how she decided that reply
      stamp.innerHTML = e.trace_id ? `<button type="button" class="cl-stamp-how" data-trace="${esc(e.trace_id)}" aria-pressed="false" title="See how ${esc(bot)} decided" aria-label="See how ${esc(bot)} decided this reply">${esc(e.from)}${at}${icon.steps}</button>`
        : `${pic}${esc(e.from)}${at}`;
      if (bench && e.trace_id) stamp.insertAdjacentHTML("beforeend", `<a class="cl-stamp-trace" href="/traces?source=bench#${esc(e.trace_id)}">Open trace</a>`);
      log.append(stamp);
    }
    if (e.trace_id) me.classList.add("has-how");
    log.scrollTop = log.scrollHeight;
    return el;
  }
  // A reply Max steps cut short, after a student turned it down (Unit 5's Loop limit lesson does) and left it: the
  // reply says so and puts it back in one press. A learner missed the strip and asked again and again (2026-12-31).
  function limitNotes() {
    if (!config) return;
    const now = config.switches.max_steps, own = config.defaults.max_steps;
    log.querySelectorAll(".cl-limit").forEach((n) => {
      n.hidden = false;
      n.innerHTML = now < own ? `You set <b>Max steps</b> to ${now}, so the code stopped ${esc(bot)} before she could answer. <button type="button" class="cl-limit-back">Set it back to ${own}</button>`
        : `<b>Max steps</b> is back to ${own}. Ask again.`;
    });
  }
  // The limit that stopped this turn, or 0 when it's the finished agent's own. It may have changed in another tab, so ask.
  const loweredLimit = async () => {
    await checkSwitches();
    return config && config.switches.max_steps < config.defaults.max_steps ? config.switches.max_steps : 0;
  };
  function push(e) {
    e.t = Date.now(); chat.entries.push(e); const el = draw(e); save();
    // A new reply taller than the chat opens at its first line, under the header, not at its last: on a phone a long
    // answer ran past its start, so you scrolled back up to read it (the mobile UAT, UAT row 752).
    const pad = parseFloat(getComputedStyle(log).scrollPaddingTop) || 0;
    if (e.kind !== "user" && el.offsetHeight > log.clientHeight - pad - 16)
      log.scrollTop += el.getBoundingClientRect().top - log.getBoundingClientRect().top - pad - 8;
  }

  function setStatus(mode, agent) {
    chat.mode = mode;
    chat.agent = agent || null;
    if (resting()) rest();
  }
  // While a person has the chat, or a credit waits for one: every 2.5 s. Back with the bot: every 10 s, in case someone reopens it.
  function stopPolling() { clearTimeout(poll); poll = null; }
  function startPolling() {
    if (poll) return;
    const mine = chat;
    const tick = async () => {
      const data = await fetch(`/api/chat/${mine.conversation}/updates?customer_id=${encodeURIComponent(customer)}&since=${mine.seen}`)
        .then((r) => (r.ok ? r.json() : null)).catch(() => null);
      if (mine !== chat) return;  // switched customer or started over meanwhile: this loop ends
      if (data && mine.ticket === undefined) mine.ticket = data.ticket;  // a chat saved before tickets were tracked
      if (data && data.ticket !== mine.ticket) { mine.ticket = data.ticket; mine.seen = 0; }  // a new hand-off: read it from the start
      else if (data) {
        mine.seen = data.next;
        for (const m of data.messages) {
          if (m.from === "agent") push({ kind: "human", text: m.text, from: data.agent || "Support" });
          else if (m.from === "system") push({ kind: "note", text: m.text });
        }
        // A store credit over the limit waited for a person on the Help desk: say what they decided, once.
        mine.credits = mine.credits || [];
        for (const c of data.credits || []) {
          if (c.status === "waiting" || mine.credits.includes(c.id)) continue;
          mine.credits.push(c.id);
          const amount = `$${c.amount.toFixed(2)}`, by = c.by && c.by !== "Support" ? c.by : "A person";  // as the pill says it
          push({ kind: "note", text: c.status === "approved" ? `✓ ${by} from Support approved your ${amount} store credit on ${c.order_id}. It's on your account for your next order.`
            : `${by} from Support declined the ${amount} store credit on ${c.order_id}.` });
        }
        mine.creditWaiting = !!data.credits_waiting;
        setStatus(data.mode, data.agent);
        save();
      }
      if (mine.mode === "bot" && !mine.ticket && !mine.creditWaiting) { poll = null; return; }  // nothing left to wait for
      poll = setTimeout(tick, mine.mode === "bot" && !mine.creditWaiting ? 10000 : 2500);
    };
    poll = setTimeout(tick, 2500);
  }

  function greet() {
    going = "";  // a new chat: the page the last one was about to open is off
    stopPolling();
    chat = fresh();
    closeHow();
    log.innerHTML = "";
    me.classList.remove("has-how");
    setStatus("bot");
    rest();  // a fresh chat: whatever she was doing for the old one stops
    if (customer === GUEST) push({ kind: "bot", from: bot, text: `Hi! I'm ${bot}, the ${STORE.name} AI assistant. Ask me what we sell and what it costs, about shipping and returns, or how to care for something. For your own orders, sign in first: the ··· menu, under **Sign in as**. You can ask for a person at any time.` });
    else push({ kind: "bot", from: bot, text: `Hi ${myName.split(" ")[0]}! I'm ${bot}, the ${STORE.name} AI assistant. Ask me what we sell and what it costs, about an order, a return or shipping, or how to care for something you bought. You can ask for a person at any time.` });
    starters();
  }

  // Under the greeting, a few questions to start with, picked by the page you're on. Tap one and it's sent, just as
  // if you'd typed it. They're only a nudge, worked out here without asking the model: they go once you ask
  // anything (or start typing), and they aren't saved with the chat. On a product page "it" is that product: the
  // page goes with every message (page: in ask()), so Penny knows which one you mean.
  const STARTERS = {
    product: ["What colors does it come in?", "Add it to my cart", "How do I care for it?", "Is it covered by a warranty?"],
    category: ["Which one would you pick?", "What's the difference between them?", "Where's my order?", "How much is shipping?"],
    orders: ["Where's my order?", "I want to return something", "When will it arrive?", "Talk to a person"],
    article: ["How do returns work?", "How much is shipping?", "How do I care for cast iron?", "Talk to a person"],  // no page note for a guide
    shop: ["What do you sell?", "Where's my order?", "I want to return something", "Help me pick a skillet"],
  };
  function whereAmI(path = location.pathname) {
    if (/^\/shop\/[^/]+\/[^/]+/.test(path)) return "product";
    if (/^\/shop\/[^/]+/.test(path)) return "category";
    if (/^\/(orders|cart|checkout)\b/.test(path)) return "orders";
    if (/^\/articles\//.test(path)) return "article";
    return "shop";
  }
  function starters() {
    log.querySelector(".cl-starters")?.remove();
    if (chat.mode !== "bot" || chat.entries.some((e) => e.kind === "user")) return;
    const row = Object.assign(document.createElement("div"), { className: "cl-starters" });
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", "Questions to start with");
    row.innerHTML = STARTERS[whereAmI()].map((q) => `<button type="button" class="cl-starter">${esc(q)}</button>`).join("");
    row.addEventListener("click", (e) => {
      const b = e.target.closest(".cl-starter");
      if (!b) return;
      row.remove();
      input.value = ""; fit();
      send.disabled = true;
      ask(b.textContent);
    });
    log.append(row);
    log.scrollTop = log.scrollHeight;
  }
  // Show this customer's saved chat, or greet them if there isn't one.
  function restore() {
    going = "";
    if (talking) setTalking(false);  // another customer: stop listening
    stopPolling();
    try { chat = JSON.parse(localStorage.getItem(key(customer))); } catch { chat = null; }
    if (!chat?.entries?.length) return greet();
    closeHow();
    log.innerHTML = "";
    me.classList.remove("has-how");
    chat.entries.forEach(draw);
    if (chat.entries.at(-1).kind === "user") push({ kind: "note", text: `You left the page before ${bot} answered. Ask again if you still need it.` });
    starters();  // a chat you haven't asked anything in yet still offers them, for the page you're on now
    setStatus(chat.mode, chat.agent);
    benchSync();
    rest();
    if (chat.mode !== "bot" || chat.ticket || chat.creditWaiting) startPolling();  // with Support, or was, or a credit waits: pick up the person's answer
  }

  // Checkout and Orders show a guest a Sign in button. A press before the customers arrive waits for them.
  let early = false, signInAsYou = () => { early = true; };
  document.addEventListener("click", (e) => { if (e.target.closest("[data-sign-in]")) signInAsYou(); });

  fetch("/api/customers").then((r) => r.json()).then((list) => {
    const me = list.find((c) => c.you) || list[0];
    // The store is yours, unless you signed in as someone else (cl.as). The Agent page keeps that as it is: its Test as
    // (cl.testAs) picks who Penny serves on the bench only.
    const as = list.find((c) => c.id === localStorage.getItem("cl.as")) || me;
    if (customer !== as.id) window.dispatchEvent(new Event("cart-changed"));  // the cart and Orders follow
    customer = as.id; myName = as.name; localStorage.setItem("cl.customer", customer);
    if (onAgent) {
      const pick = list.find((c) => c.id === localStorage.getItem("cl.testAs")) || me;
      customer = pick.id; myName = pick.name;
    }
    customerMenu(list, me);
    if (linked.chat) {  // from the Help desk's walkthrough: a fresh chat, the message typed in, not sent
      greet();
      toggle(true);
      input.value = linked.chat; fit();
      send.disabled = false;
      log.querySelector(".cl-starters")?.remove();  // the walkthrough has its own message
    } else restore();
    if (early) signInAsYou();
    talkOn();
  });

  // Sign in as: the bottom of the ··· menu lists every customer in the records, you first, then Guest, with a check on who you
  // are. Pick one and the store is theirs: cl.customer (the cart and Orders read it), and their own saved chat, where
  // Penny greets them. While it isn't you, a chip at the top says so (the way back is this menu; a guest's chip has Sign in). As you, the store says nothing
  // about who you are (ask Penny "who am I?").
  // On the Agent page, the builder's bench, the same list is Test as: it picks who Penny serves there (cl.testAs) and
  // the store stays as it is. Every test answer depends on who you're testing as, so there the chip always shows.
  function customerMenu(list, me) {
    const count = (c) => (c.guest ? "not signed in" : c.orders.length ? `${c.orders.length} ${c.orders.length === 1 ? "order" : "orders"}` : "no orders");
    menu.insertAdjacentHTML("beforeend", `<div class="cl-as" role="group" aria-labelledby="cl-as-h"><p id="cl-as-h">${onAgent ? "Test as" : "Sign in as"}</p>${
      list.map((c) => `<button type="button" data-as="${esc(c.id)}" aria-pressed="false"><span>${esc(c.name)}${c.you ? " (you)" : ""}</span><small>${count(c)}</small></button>`).join("")}</div>`);
    const mark = () => {
      menu.querySelectorAll("[data-as]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.as === customer));
      const c = list.find((x) => x.id === customer);
      who.hidden = !onAgent && c.id === me.id;
      who.innerHTML = who.hidden ? "" : onAgent ? `Testing as <b>${esc(c.name)}${c.you ? " (you)" : ""}</b>` : c.guest ? `Browsing as a <b>guest</b> · <button type="button" class="cl-who-in">Sign in as ${esc(me.name.split(" ")[0])}</button>` : `Signed in as <b>${esc(c.name)}</b>`;
    };
    const signIn = (id) => {
      showMenu(false);
      const c = list.find((x) => x.id === id);
      if (!c || c.id === customer) return;
      const wasGuest = customer === GUEST;
      customer = c.id; myName = c.name;
      if (onAgent) localStorage.setItem("cl.testAs", c.id);  // the bench only: the store, the cart and Orders stay as they are
      else {
        localStorage.setItem("cl.customer", c.id);
        if (c.id === me.id) localStorage.removeItem("cl.as"); else localStorage.setItem("cl.as", c.id);
      }
      mark();
      restore();
      if (onAgent) return;
      const redraw = () => window.dispatchEvent(new Event("cart-changed"));  // the cart badge, Cart and Orders redraw for them
      if (!wasGuest) return redraw();
      // A guest signs in: their cart comes along.
      fetch("/api/cart/claim", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ customer_id: c.id }) }).then(redraw, redraw);
    };
    menu.addEventListener("click", (e) => { const b = e.target.closest("[data-as]"); if (b) signIn(b.dataset.as); });
    who.addEventListener("click", (e) => { if (e.target.closest(".cl-who-in")) signIn(me.id); });
    signInAsYou = () => signIn(me.id);
    mark();
  }

  // ---- open, close, menu ------------------------------------------------------
  // On a phone the chat fills the screen (web/sheet.js): Back closes it, it fits above the keyboard, and it doesn't
  // put the cursor in the box when it opens, since that would pop the keyboard up over the conversation.
  const FULL = "(max-width: 520px)";
  function toggle(open, focus = true) {
    if (bench && !Sheet.covers(FULL)) open = true;  // on the bench she's always there; only a phone opens and closes her
    if (!open && talking) setTalking(false);
    panel.classList.toggle("open", open);
    idle.wait(!!eyes && (!open || canIdle()));
    launch.dataset.pose = eyes ? idle.pose() : greeting;
    launch.innerHTML = open ? icon.down : closedFace(launch.dataset.pose);
    launch.classList.toggle("is-open", open);
    if (!open && fab) setButtonPose(fab, idle.pose());
    if (open && canIdle()) rest();
    if (open) { hello(false); wake(); fit(); }
    launch.setAttribute("aria-label", open ? "Close chat" : `Chat with ${bot}`);
    if (!bench) localStorage.setItem("cl.open", open ? "1" : "");  // the bench doesn't open the store's bubble
    if (open) Sheet.open({ name: "penny", el: panel, close: () => toggle(false), media: FULL });
    else Sheet.shut("penny");
    if (open && focus && !Sheet.covers(FULL)) input.focus();
    window.dispatchEvent(new CustomEvent("chat-toggle", { detail: { open } }));  // the Help desk's You / Support switch follows it
  }
  function showMenu(open) { menu.hidden = !open; $("cl-more").setAttribute("aria-expanded", open); }
  launch.addEventListener("click", () => {
    const open = !panel.classList.contains("open"), woke = open && asleep(launch);
    if (woke) idle.wake();
    toggle(open);
    if (woke) hop();
  });
  $("cl-close").addEventListener("click", () => toggle(false));
  $("cl-more").addEventListener("click", (e) => { e.stopPropagation(); showMenu(menu.hidden); });
  document.addEventListener("click", (e) => { if (!menu.contains(e.target)) showMenu(false); });
  $("cl-expand").addEventListener("click", (e) => {
    const big = panel.classList.toggle("expanded");
    e.target.textContent = big ? "Collapse window" : "Expand window";
    showMenu(false);
  });
  $("cl-new").addEventListener("click", () => { showMenu(false); greet(); });
  window.addEventListener("demo-reset", greet);  // the Orders page's reset cleared every saved chat: start fresh
  // A person is one click away. This sends a normal message, so the agent runs its usual
  // hand-off steps (ask for the order and what happened, then hand off) and it shows in the trace.
  $("cl-person").addEventListener("click", () => { showMenu(false); ask("I'd like to talk to a person, please."); });

  // ---- how Penny decided --------------------------------------------------------
  // Tap Penny (or her face by a reply) and a card drops from her pill: each step her loop took for that answer, from
  // its trace (/api/traces/<id>): what she read, what the model asked for, the tools that ran and the code checks.
  // The whole trace, with every argument and result, is one tap further on the Traces page.
  const how = $("cl-how");
  let howOpen = null;  // the trace on the card, or "" for the empty card
  const latest = () => chat?.entries?.findLast((e) => e.trace_id)?.trace_id || "";
  const secs = (ms) => (ms >= 1000 ? `${(ms / 1000).toFixed(1)} s` : `${Math.round(ms || 0)} ms`);
  const code = (s) => `<code>${esc(s)}</code>`;
  function stepsOf(t) {
    return t.spans.map((s) => {
      if (s.kind === "context") {
        const n = (s.tools_offered || []).length;
        return { k: "read", what: `Read your message${s.history_messages ? " and the chat so far" : ""}${s.page ? ", and the page you're on" : ""}`,
          note: n ? `${n} tools to pick from` : "" };
      }
      if (s.kind === "llm") {
        const asks = (s.tool_requests || []).map((r) => r.name);
        return { k: "think", what: asks.length ? `Decided to use ${asks.map(code).join(", ")}` : "Wrote the answer", note: secs(s.latency_ms ?? s.ms) };
      }
      if (s.kind === "tool") return { k: "tool", what: `Ran ${code(s.name)}`, note: s.ms != null ? secs(s.ms) : "" };
      if (s.kind === "guardrail") {
        const stepped = s.allowed === false || s.valid === false || s.found?.length || s.held_back?.length || s.action;
        return { k: stepped ? "no" : "check", what: `Code check ${code(s.name)}: ${stepped ? "stepped in" : "OK"}`, note: stepped ? esc(s.action || s.reason || "") : "" };
      }
      if (s.kind === "error") return { k: "error", what: "Hit an error", note: "" };
      return null;
    }).filter(Boolean);
  }
  function mark(id) {  // the reply on the card gets a ring, and its face stays pressed
    log.querySelectorAll(".msg.how-on").forEach((el) => el.classList.remove("how-on"));
    log.querySelectorAll(".cl-stamp-how").forEach((b) => b.setAttribute("aria-pressed", b.dataset.trace === id));
    if (id) log.querySelector(`.msg[data-trace="${CSS.escape(id)}"]`)?.classList.add("how-on");
  }
  const top = `<div class="cl-how-top"><b>How ${esc(bot)} decided</b><button type="button" class="cl-how-x" aria-label="Close">✕</button></div>`;
  async function openHow(id = latest()) {
    howOpen = id;
    me.setAttribute("aria-expanded", "true");
    how.classList.add("open");
    mark(id);
    if (!id) { how.innerHTML = `${top}<p>Ask me something, then tap me to see each step I took to answer.</p>`; return; }
    how.innerHTML = `${top}<p>Looking it up…</p>`;
    const t = await fetch(`/api/traces/${encodeURIComponent(id)}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    if (howOpen !== id) return;  // closed, or another reply opened, meanwhile
    if (!t) { how.innerHTML = `${top}<p>This answer's trace isn't here any more.</p>`; return; }
    const steps = stepsOf(t).map((s, i) => `<li data-k="${s.k}" style="--i:${i}">${s.what}${s.note ? `<small>${s.note}</small>` : ""}</li>`).join("");
    const calls = t.llm_calls ?? 0, tokens = (t.input_tokens || 0) + (t.output_tokens || 0);
    how.innerHTML = `${top}<q>${esc(t.input || "")}</q><ol class="cl-steps">${steps}</ol>
      <div class="cl-how-foot"><span>${calls} model ${calls === 1 ? "call" : "calls"} · ${tokens.toLocaleString()} tokens · ${secs(t.duration_ms)}</span>
        <a href="/traces#${esc(id)}">Open the whole trace →</a></div>`;
  }
  function closeHow(focus = false) {
    if (howOpen === null) return;
    howOpen = null;
    how.classList.remove("open");
    me.setAttribute("aria-expanded", "false");
    mark("");
    if (focus) me.focus();
  }
  me.addEventListener("click", (e) => {  // open on her latest answer; open on an older one: switch to the latest
    e.stopPropagation();
    if (asleep(owl)) { idle.wake(); rest(); hop(); }
    if (howOpen !== null && howOpen === latest()) closeHow(); else openHow();
  });
  // Add to cart on a product card: the product page's own button, for the customer you're signed in as.
  log.addEventListener("click", async (e) => {
    const b = e.target.closest("button[data-add]");
    if (!b) return;
    const said = b.closest(".cl-prod").querySelector(".cl-prod-said");
    b.disabled = true;
    try {
      const r = await (await fetch("/api/cart/add", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ customer_id: customer, product: b.dataset.add, option: "", quantity: 1 }) })).json();
      if (r.added) {
        b.textContent = "✓ Added";
        said.innerHTML = `In your cart. <a href="/cart">View cart</a>`;
        window.dispatchEvent(new Event("cart-changed"));
        setTimeout(() => { b.textContent = "Add to cart"; b.disabled = false; }, 1800);
      } else { said.textContent = r.reason.replace(/^\w+: /, ""); b.disabled = false; }
    } catch { said.textContent = "Couldn't add it. Try the product page."; b.disabled = false; }
  });
  log.addEventListener("click", (e) => {
    const b = e.target.closest(".cl-stamp-how");
    if (!b) return;
    e.stopPropagation();
    howOpen === b.dataset.trace ? closeHow() : openHow(b.dataset.trace);
  });
  how.addEventListener("click", (e) => { e.stopPropagation(); if (e.target.closest(".cl-how-x")) closeHow(true); });
  document.addEventListener("click", () => closeHow());
  panel.addEventListener("keydown", (e) => { if (e.key === "Escape" && howOpen !== null) { e.stopPropagation(); closeHow(true); } });

  // The box grows with what's in it, up to its max-height in style.css, then scrolls inside (UAT row 356). Anything that
  // sets input.value calls fit() after, since that fires no input event.
  function fit() {
    input.style.height = "";
    if (input.scrollHeight) input.style.height = `${input.scrollHeight}px`;  // 0 while the panel is shut: keep the CSS height
  }
  addEventListener("resize", fit);  // a narrower box wraps onto more lines
  input.addEventListener("input", () => {
    fit();
    send.disabled = !input.value.trim();
    if (input.value.trim()) log.querySelector(".cl-starters")?.remove();  // you're asking your own
    // While you type she reads along, and when the box is empty again she waves. Not while she talks, listens or has a person on.
    const reading = owl?.dataset.motion === "read";
    if (input.value.trim() && !reading && resting() && status.textContent === WORDS.idle) { owl.classList.remove(...GESTURES); show("idle", { pose: "reading", motion: "read" }); }
    if (!input.value.trim() && reading) rest();
  });
  input.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("cl-form").requestSubmit(); } });
  $("cl-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const message = input.value.trim();
    if (!message) return;
    input.value = ""; fit();
    send.disabled = true;
    ask(message);
  });

  async function ask(message, channel = "text") {
    const mine = chat;
    closeHow();
    log.querySelector(".cl-starters")?.remove();  // asked, by voice or a tile too: the starters have done their job
    push({ kind: "user", text: message });
    busy(message);
    const typing = Object.assign(document.createElement("div"), { className: "msg bot typing", innerHTML: "<span></span><span></span><span></span>" });
    typing.setAttribute("aria-label", `${bot} is typing`);
    log.append(typing);
    log.scrollTop = log.scrollHeight;
    try {
      const r = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, customer_id: customer, conversation_id: chat.conversation, channel, page: location.pathname, bench: !!bench, stream: true }) });
      const limited = (text) => {  // the rate limit (agent/guardrails.py): say so plainly, nothing went wrong
        typing.remove();
        push({ kind: "note", text });
        rest();
        if (channel === "voice") setTalking(false);
      };
      if (r.status === 429) return limited((await r.json()).detail);
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      // While she works the server says each tool she picks (web/stream.js), so her pill and the dots say what she's
      // really doing in place of a guess. Her words come once the code has checked them.
      const data = await Live.read(r, ({ step }) => {
        if (!step || mine !== chat) return;
        const [words, pose] = Live.step(step);
        show("working", { pose, words, motion: { binoculars: "wait", reading: "read", glance: "wait" }[pose] || "working" });
        const doing = words.replace(/^is /, "");
        typing.querySelector("em")?.remove();
        typing.append(Object.assign(document.createElement("em"), { textContent: `${doing[0].toUpperCase()}${doing.slice(1)}…` }));
        typing.setAttribute("aria-label", `${bot} ${words}`);
      }).catch((err) => { if (err.status === 429) return limited(err.message); throw err; });
      if (!data) return;
      typing.remove();
      if (mine !== chat) return;  // switched customer or started over while waiting
      chat.conversation = data.conversation_id;
      if (bench) chat.copied = data.store_copied_at || null;  // when the bench copied the store (the header's chip)
      setStatus(data.mode, data.agent);
      if ((data.tools_called || []).includes("request_credit")) chat.creditWaiting = true;  // the next poll says whether it really waits
      if (data.mode !== "bot" || chat.creditWaiting) startPolling();
      if (data.answer === null) {  // a person owns the chat: no bot answer, the message went to the Help desk
        push({ kind: "note", text: data.mode === "waiting" ? "Sent to Support. A person will reply here." : "Sent." });
        rest();
        if (channel === "voice") speak("Sent to Support. A person will reply in this chat.", false);
        return;
      }
      // You asked Penny to open one page (show_page with open): the chat goes there (below), so that page's button would
      // only repeat it. The reply keeps a quiet "Opened …" line instead. Only this site's own pages.
      const opening = /^\/(?!\/)/.test(data.opens || "") && data.opens !== location.pathname ? data.opens : "";
      const opened = opening ? (data.links || []).find((l) => l.url === opening) : null;
      const limit = data.outcome === "max_steps" ? await loweredLimit() : 0;
      if (mine !== chat) return;
      push({ kind: "bot", from: bot, text: data.answer, limit, sources: data.sources, products: data.products, links: (data.links || []).filter((l) => l !== opened),
        opened: opened?.title, handed_off: data.handed_off, trace_id: data.trace_id, ms: data.duration_ms });
      // The bench is test mode (a sandbox, server.py): its ticket stays here, so nobody on the Help desk will answer it.
      if (bench && data.handed_off) push({ kind: "note", text: `Test mode: ticket ${data.handed_off} stays on the bench, so the Help desk won't see it. To try a real hand-off, ask ${bot} on the store.` });
      react(data);
      if ((data.tools_called || []).some((t) => CART_TOOLS.includes(t))) window.dispatchEvent(new Event("cart-changed"));  // the /cart page redraws
      // The page you asked her to open: by voice she finishes her sentence first (leaving the page would cut her off); typed,
      // go there after a moment to read her reply. The chat is saved, so it's still here.
      if (channel === "voice") { going = opening; speak(data.speech || data.answer, !data.handed_off); }  // handed off: a person takes it from here
      else if (opening) setTimeout(() => location.assign(opening), 1200);
    } catch (err) {
      typing.remove();
      if (mine === chat) push({ kind: "bot", text: `Something went wrong (${err.message}). Please try again.` });
      show("working", { pose: "wonder", words: "hit a snag", motion: "shake", hold: 2500 });
      if (channel === "voice") setTalking(false);
    }
  }

  // ---- voice: talk to Penny out loud (agent/voice.py, VOICE.md) -----------------
  // The browser listens and speaks (web/speech.js, shared with Kai's panel). In between it's the same /api/chat
  // call, with channel "voice", so the prompt gets a short voice note and the guardrails, tools and traces are the
  // same as typing.
  const mic = $("cl-mic");
  let talking = false, hearing = null;  // talking: a voice conversation is on; hearing: the recogniser listening now
  let going = "";  // the page she opens once she has finished speaking
  const TALK_ON = "cl.talkOn";  // set as she opens a page mid-conversation, so the next page listens (talkOn)
  if (Speech.can) mic.hidden = false;
  function micSpeaks(on) {  // while she reads her answer the mic is a stop square (Stop Penny); otherwise the mic
    mic.classList.toggle("speaking", on); mic.innerHTML = on ? icon.stop : icon.mic;
    mic.setAttribute("aria-label", on ? `Stop ${bot}` : talking ? "Stop talking" : `Talk to ${bot}`);
  }
  function setTalking(on) {
    talking = on;
    micSpeaks(false);
    mic.classList.toggle("on", on);
    mic.setAttribute("aria-pressed", on);
    mic.setAttribute("aria-label", on ? "Stop talking" : `Talk to ${bot}`);
    input.placeholder = on ? "Listening…" : "Ask a question…";
    if (!on) {
      hearing?.abort(); hearing = null; Speech.stop();
      if (owl && ["listen", "talk"].includes(owl.dataset.motion)) rest();
      if (going) leave(false);  // you stopped her, or closed the chat, before she was done: the page still opens
    }
  }
  function leave(listen) {  // open the page she said she's opening; listen: the voice conversation carries on there
    const to = going;
    going = "";
    try { if (listen && !bench) sessionStorage.setItem(TALK_ON, String(Date.now())); } catch { /* it opens all the same */ }
    // Closed on a phone, the sheet is taking its step off the history (web/sheet.js), and that Back would cancel the page: wait for it.
    const go = () => location.assign(to);
    setTimeout(() => (history.state?.sheet === "penny" && !panel.classList.contains("open") ? addEventListener("popstate", go, { once: true }) : go()));
  }
  // Arriving on that page with the chat open (a laptop; a phone shows the page itself): it's your turn to speak. Only
  // right after she opened it, so a reload or a later visit never turns the mic on.
  function talkOn() {
    let at = 0;
    try { at = +sessionStorage.getItem(TALK_ON); sessionStorage.removeItem(TALK_ON); } catch { return; }
    if (!Speech.can || bench || Date.now() - at > 15000 || !panel.classList.contains("open") || chat.mode !== "bot") return;
    setTalking(true);
    hear(false);
  }
  function hear(pressed = true) {  // listen for one thing you say, then send it; pressed: you pressed the mic on this page
    if (!talking) return;
    micSpeaks(false);
    input.placeholder = "Listening…";
    show("idle", { pose: "glance", words: "is listening", motion: "listen" });
    hearing = Speech.listen({
      words: (said) => { input.value = said; fit(); },
      blocked: () => {
        if (pressed) push({ kind: "note", text: "The browser blocked the microphone. Allow it for this site, then press the mic again." });
        setTalking(false);
      },
      done: (said) => {
        hearing = null;
        if (!talking) return;
        input.value = ""; fit();
        if (said) { input.placeholder = `${bot} is answering…`; ask(said, "voice"); }
        else setTalking(false);  // you said nothing: the voice conversation ends, press the mic to start again
      },
    });
  }
  // The best voice the browser has (Speech.quality), and never the one Kai uses. Hover over the mic to see it.
  let voice = null;
  // Where the server has an ElevenLabs key she speaks as Elise (web/speech.js, natural), and the tooltip says so.
  Speech.voice("penny", (v) => { voice = v; if (Speech.named(v)) mic.title = `${bot} speaks with: ${Speech.named(v)}`; });

  function speak(text, thenListen = true) {  // read the answer, then it's your turn again
    if (!talking) { if (going) leave(false); return; }  // you stopped her while she was working
    const next = () => (going ? leave(thenListen) : thenListen ? hear() : setTalking(false));
    if (!Speech.say(text, voice, next)) return next();
    show(owl?.dataset.state || "idle", { pose: owl?.dataset.pose, words: "is speaking", motion: "talk" });  // she bobs as she talks
    micSpeaks(true);
    input.placeholder = `${bot} is speaking…`;  // short enough to fit: the mic is the stop button
  }
  mic.addEventListener("click", () => {
    if (talking) return setTalking(false);  // press again to stop, even mid-sentence
    setTalking(true);
    hear();
  });

  // A button on the page with data-ask (Return and Track on /orders, Ask Penny on a product, a tour's Try it chip)
  // opens the chat and asks that question, as a starter does: one tap, like Ask Kai. Typed in instead, to send
  // yourself, when there's nothing to ask (data-ask=""), she's still answering, or a person has the chat.
  document.addEventListener("click", (e) => {
    const asker = e.target.closest("[data-ask]");
    if (!asker) return;
    toggle(true);
    const q = asker.dataset.ask.trim();
    if (q && chat.mode === "bot" && !log.querySelector(".typing")) {
      input.value = ""; fit();
      send.disabled = true;
      return ask(q);
    }
    input.value = q; fit();
    send.disabled = !q;
    input.setSelectionRange(q.length, q.length);
  });

  // The Help desk's You / Support switch (on a phone) opens the chat from its own button, with the practice
  // message typed in if the box is empty. It isn't sent: practice is typing it yourself.
  window.StoreChat = {
    open(text = "") {
      toggle(true);
      if (text && !input.value.trim()) { input.value = text; fit(); send.disabled = false; }
    },
  };

  // A strip in the chat while the switches (on the Agent page) are changed, so a test chat doesn't surprise you. On the
  // bench, Reset them resets them there and then, like the switches' own Reset to finished agent; in the store it links
  // to the Agent page. (A link to #switches did nothing when the page was already there.)
  const strip = $("cl-switches");
  function switchStrip(cfg) {
    config = cfg; limitNotes();
    strip.hidden = !cfg.changed.length;
    // named as the Agent page names them: instructions and prompt share its Prompt row
    const names = [...new Set(cfg.changed.map((k) => ({ instructions: "prompt", page_context: "page", max_steps: "max steps" }[k] || k)))];
    strip.innerHTML = `Switches changed (${names.map(esc).join(", ")}). ` +
      (onAgent ? `<button type="button" class="cl-sw-reset">Reset them</button>` : `<a href="/agent#switches">Reset them on the Agent page</a>`);
  }
  strip.addEventListener("click", (e) => { if (e.target.closest(".cl-sw-reset")) window.Switches?.reset(); });
  window.addEventListener("switches-changed", (e) => switchStrip(e.detail));
  log.addEventListener("click", (e) => {
    const b = e.target.closest(".cl-limit-back"); if (!b) return;
    const note = b.closest(".cl-limit"); b.disabled = true;
    window.Switches.set({ max_steps: config.defaults.max_steps }).then(() => note.focus({ preventScroll: true })).catch(() => { b.disabled = false; });
  });
  const checkSwitches = () => fetch("/api/config").then((r) => r.json()).then(switchStrip).catch(() => {});
  launch.addEventListener("click", checkSwitches);
  checkSwitches();
  // Stay open across pages if you left it open. Not on a phone: there it would cover the page you just opened
  // (from an "Open Knives →" button, say).
  // Nor on the Help desk, where the chat opens only from the You / Support switch.
  if (bench) {  // open on the bench, except on a phone, where the bench's button opens her full screen
    const go = document.getElementById("bench-go");
    go?.addEventListener("click", () => { checkSwitches(); toggle(true); });
    // On a phone the bench card sits below the lesson, so a pill with her face floats above the tabs and opens her
    // from anywhere on the page. It steps aside while the card's own Test button is in view.
    fab.innerHTML = `${face(bot, { size: "xs", pose: greeting })}<span>Test ${esc(bot)}</span>`;
    fab.addEventListener("click", () => {
      const woke = asleep(fab);
      if (woke) idle.wake();
      checkSwitches(); toggle(true);
      if (woke) hop();
    });
    document.body.append(fab);
    if (go) new IntersectionObserver(([e]) => fab.classList.toggle("near", e.isIntersecting)).observe(go);
    matchMedia(FULL).addEventListener("change", () => toggle(!Sheet.covers(FULL), false));
    toggle(!Sheet.covers(FULL), false);
  } else if (localStorage.getItem("cl.open") && !Sheet.covers(FULL) && location.pathname !== "/desk") toggle(true, false);
})();
