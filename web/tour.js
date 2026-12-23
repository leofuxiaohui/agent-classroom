// The store tour: Kai, your coach, shows you around the store's website in five short cards. It's a tour, not a
// chat: there's no model call here. On the store, Penny is the only agent, so the Kai panel (web/kai.js) isn't
// loaded on these pages. The tour opens by itself on your first visit to the store's home page, and any time
// from "Store tour" at the foot of the sidebar (or #tour). A "Try it" chip opens Penny's chat and asks her the
// question (web/widget.js handles data-ask). When Penny answers while the
// card is up, the card says where to look next. Next is never held back: you can skip any card. On a phone the
// chat fills the screen, so the card steps aside while it's open and comes back on the same card when it closes.
// To show where to look, the page dims a little except a bright spot on what the card talks about, and an
// orange arrow runs from a short label next to the card to that spot. Clicks go through, so the page works.
// A workshop page can have a short tour of its own (the CRM and the Help desk): it sets window.PAGE_TOUR before this
// file loads, with its cards (`steps`, the same shape as the store's), the id of the button that opens it (`open`: the
// yellow Tutorial button on Kai's card), a `name` and a `key` for localStorage. It opens by itself on your first visit,
// once the page is showing (not behind the card that says the course gets here later, web/xp.js), and any time from
// that button or Ask Kai's "Show me around" row (web/kai.js), which calls PAGE_TOUR.start(). A card may have `enter`, a
// function run each time it shows, to set the page up for it (the CRM's last card turns Penny's view off).
(() => {
  const PAGE = window.PAGE_TOUR;
  const open = document.getElementById(PAGE ? PAGE.open || "" : "tour-open");
  if (!PAGE && !open) return;  // a page tour still runs from Ask Kai's row without a button of its own
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const info = window.STORE || {}, shop = esc(info.name || "the store"), bot = esc(info.assistant || "the assistant");
  const botName = info.assistant || "the assistant";  // plain text, for the arrow's label
  const tap = matchMedia("(pointer: coarse)").matches ? "Tap" : "Click";  // a finger taps, a mouse clicks
  if (window.face && open?.querySelector(".kai-face")) open.querySelector(".kai-face").innerHTML = window.face("Kai", { size: "sm" });

  // What's next: the same as the Continue card in the sidebar (XP.next() in web/xp.js), so the two always agree.
  function next() {
    const go = window.XP?.next?.();
    if (!go) return "";
    return `<a class="tour-go" href="${esc(go.href)}"><small>${go.ico && window.icon ? window.icon(go.ico) : ""}${esc(go.top)}</small>${esc(go.title)}</a>`;
  }
  // What each step points at: a list of elements, which the tour lights up as one spot.
  const $ = (sel) => document.querySelector(sel);
  // Penny's chat when it's open, or the button that opens it.
  // Penny: her open chat, or her bubble, or on a phone's product page her button in the buy bar, where the bubble steps aside
  const chat = () => [$("#cl-panel.open") || [$("#cl-launch"), $("#pp-penny")].find((el) => el?.offsetWidth) || $("#cl-launch")].filter(Boolean);
  // An element and the siblings after it, up to and including the first one that matches `last`.
  function through(first, last) {
    const out = [];
    for (let el = first; el; el = el.nextElementSibling) { out.push(el); if (el !== first && el.matches(last)) break; }
    return out;
  }
  // A sidebar group: the heading above a link and every link under it, up to the next heading.
  function group(link) {
    let el = link;
    while (el?.previousElementSibling && el.tagName !== "H2") el = el.previousElementSibling;
    const out = [];
    for (; el; el = el.nextElementSibling) { if (out.length && el.tagName === "H2") break; out.push(el); }
    return out;
  }
  // One idea per card, in a few short sentences. You learn more by asking Penny something than by reading
  // about it, so the second card is where the tour hands you the chat. `point` is the arrow's label: a few
  // words, plain text, that say what to do. `more`: links under the words.
  const STEPS = PAGE ? PAGE.steps : [
    { at: chat, point: `Say hi to ${botName} 👋`, title: `Welcome to ${shop}!`,
      say: `This is a demo store, so nothing here is for sale. ${bot}, in the corner, is its service agent. By the end of the workshop, you'll have built ${bot} yourself.` },
    { at: chat, point: () => ($("#cl-panel.open") ? "Press send ✨" : `Ask ${botName} anything`), title: `Ask ${bot} something`,
      say: `Tap a question to ask it, or type your own. ${bot} answers from the store's help articles and products.`,
      try: ["I need a pan for my induction stove.", "Cast iron or carbon steel: which pan?", "My kettle is blinking red. What do I do?", "What's your return policy?", "Do you ship to Canada?"],
      got: `Nice, ${bot} answered! ${tap} <b>${bot}</b> at the top of the chat to see how ${bot} decided, step by step. Try another, or ${tap.toLowerCase()} Next.` },
    // The help center is taller than a screen, so point at its top: the heading, the search and the first group of articles.
    // (It pointed past the search at a .help-cat the page no longer has, so it lit the whole help center and, on a phone,
    // the card sat on the heading it points at: UAT row 752.)
    { at: () => ($("#help > h2") ? [...through($("#help > h2"), ".help-search"), $("#help .hc-panel")].filter(Boolean) : []), point: `${botName}'s cheat sheets 📚`,
      title: `Where ${bot}'s answers come from`,
      say: `${bot} answers from these help articles. If ${bot} gets something wrong, look here first: an article may be missing or out of date.` },
    // The label follows where you are, like the button under the words. On a phone the menu is the tab bar at the
    // bottom, and the units are behind its Learn tab, so the spot is on that tab.
    { at: () => {
        if (innerWidth <= 860) return [$('.tabs a[data-tab="learn"]')].filter(Boolean);
        return $(".side [data-lesson]") ? group($(".side [data-lesson]")) : [];
      }, title: `Ready to build ${bot}?`,
      point: () => ({ continue: "Pick up where you left off", next: "Your next unit", done: "All done! 🎓" }[window.XP?.next?.()?.kind] || "Start here!"),
      say: () => `Each unit ${innerWidth <= 860 ? "under Learn" : "in the menu"} builds one part of ${bot}, from the model to the guardrails. The button below takes you to the right one.`,
      more: () => `${next()}<a href="/you">See your progress</a>` },
    // On the store this button is the tour; on every workshop page, the same button opens Kai (web/kai.js, #kai).
    { at: () => [$("#tour-open")].filter(Boolean), point: "Ask Kai lives here 💬", title: "Stuck? Ask me!",
      say: `I'm Kai, your coach. On every workshop page, this button says <b>Ask Kai</b>. ${tap} it to ask what a word means, get a hint, or find out what to do next.`,
      more: () => `<a class="tour-go" href="/agent#kai">Try Ask Kai now</a>`, end: true },
  ];

  const card = document.createElement("aside");
  card.id = "tour"; card.className = "tour"; card.setAttribute("role", "dialog"); card.setAttribute("aria-labelledby", "tour-h"); card.hidden = true;
  // The dim layer with its bright spot, and the arrow, in one SVG the size of the window (.tour-fx in
  // web/style.css). The arrow is drawn twice, white under orange, so it stands out on any background.
  const SVG = "http://www.w3.org/2000/svg";
  const fx = document.createElementNS(SVG, "svg");
  fx.setAttribute("class", "tour-fx"); fx.setAttribute("aria-hidden", "true"); fx.style.display = "none";
  fx.innerHTML = '<path class="tour-dim" fill-rule="evenodd"/><path class="tour-edge"/>'
    + '<path class="tour-arrow under"/><path class="tour-arrow under"/><path class="tour-arrow"/><path class="tour-arrow"/>';
  const [dim, edge, ...pen] = fx.children;  // pen: the line and the head, under and over
  // The arrow's label. The card already says it, so screen readers skip it.
  const tag = document.createElement("p");
  tag.className = "tour-tag"; tag.setAttribute("aria-hidden", "true"); tag.hidden = true;
  // Says each new card out loud for screen readers, without moving the focus to it.
  const live = document.createElement("p");
  live.className = "tour-live"; live.setAttribute("aria-live", "polite");
  document.body.append(card, fx, tag, live);
  let at = 0, lit = [], before = null, back = null, asked = null, heard = false;
  let paused = null;  // on a phone: the card the tour stepped aside from while Penny's chat fills the screen
  const tried = new Set();

  // The box around the step's elements: `full` is all of it, `seen` is the part on screen, cut to the viewport
  // and to any box that scrolls (on a phone the sidebar is a strip that scrolls sideways). Hidden ones don't count.
  function box(els) {
    const rs = els.map((el) => el.getBoundingClientRect()).filter((r) => r.width && r.height);
    if (!rs.length) return null;
    const full = { l: Math.min(...rs.map((r) => r.left)), t: Math.min(...rs.map((r) => r.top)), r: Math.max(...rs.map((r) => r.right)), b: Math.max(...rs.map((r) => r.bottom)) };
    const seen = { ...full, r: Math.min(full.r, innerWidth), b: Math.min(full.b, innerHeight) };
    seen.l = Math.max(seen.l, 0); seen.t = Math.max(seen.t, 0);
    for (let p = els[0].parentElement; p && p !== document.body; p = p.parentElement) {
      if (getComputedStyle(p).overflow === "visible") continue;
      const c = p.getBoundingClientRect();
      seen.l = Math.max(seen.l, c.left); seen.t = Math.max(seen.t, c.top); seen.r = Math.min(seen.r, c.right); seen.b = Math.min(seen.b, c.bottom);
    }
    return { full, seen };
  }
  const area = (a) => Math.max(0, a.r - a.l) * Math.max(0, a.b - a.t);
  const grow = (a, n) => ({ l: a.l - n, t: a.t - n, r: a.r + n, b: a.b + n });
  const meets = (a, c) => a.l < c.r && c.l < a.r && a.t < c.b && c.t < a.b;
  const inside = ([x, y], a) => x > a.l && x < a.r && y > a.t && y < a.b;
  const rect = (el) => { const r = el.getBoundingClientRect(); return { l: r.left, t: r.top, r: r.right, b: r.bottom }; };
  const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  // The bright spot: the part of the step's elements that's on screen, with a little room around it.
  // A round thing (Penny's chat button) gets a round spot, so no square of page shows around it.
  function target() {
    const b = lit.length && box(lit);
    if (!b || !area(b.seen)) return null;
    const T = grow(b.seen, 6), el = lit.length === 1 && lit[0], r = el && el.getBoundingClientRect();
    T.rad = el && parseFloat(getComputedStyle(el).borderTopLeftRadius) >= Math.min(r.width, r.height) / 2 - 1 ? Infinity : 12;
    return T;
  }
  // The card sits at the bottom left, or at the top when that covers less of what it points at. When what it
  // points at is right beside it on the left (the menu), it moves over to leave room for the arrow. A card about
  // Penny's chat sits right next to it instead, bottom edges lined up, so the eye goes from the words to the chat.
  function place(T) {
    card.classList.remove("tour-top", "tour-aside", "tour-near");
    card.style.left = card.style.top = "";
    if (!T) return;
    if (STEPS[at]?.at === chat && innerWidth >= 860) {
      const w = card.offsetWidth, h = card.offsetHeight;
      card.classList.add("tour-near");
      card.style.left = `${Math.max(16, T.l - w - 20)}px`;
      card.style.top = `${Math.max(16, Math.min(innerHeight - h - 16, T.b - h))}px`;
      return;
    }
    const hits = () => { const c = rect(card); return area({ l: Math.max(c.l, T.l), t: Math.max(c.t, T.t), r: Math.min(c.r, T.r), b: Math.min(c.b, T.b) }); };
    const low = hits();
    card.classList.add("tour-top");
    if (hits() >= low) card.classList.remove("tour-top");
    const c = rect(card);
    if (innerWidth >= 860 && T.r <= c.l + 8 && c.l - T.r < 100) card.classList.add("tour-aside");
  }

  // The dim layer, with a rounded hole for the spot. The hole glides from the last spot to the new one.
  let spot = null, glide = 0;
  function rounded(a, rad) {
    const r = Math.min(rad, (a.r - a.l) / 2, (a.b - a.t) / 2);
    return `M${a.l + r},${a.t}H${a.r - r}A${r},${r} 0 0 1 ${a.r},${a.t + r}V${a.b - r}A${r},${r} 0 0 1 ${a.r - r},${a.b}`
      + `H${a.l + r}A${r},${r} 0 0 1 ${a.l},${a.b - r}V${a.t + r}A${r},${r} 0 0 1 ${a.l + r},${a.t}Z`;
  }
  function spotlight(T, animate) {
    cancelAnimationFrame(glide);
    if (!T) { fx.style.display = "none"; spot = null; return; }
    if (fx.style.display === "none") { fx.style.display = ""; if (animate && !calm()) fx.animate([{ opacity: 0 }, { opacity: 1 }], 250); }
    const from = animate && spot && !calm() ? spot : T, t0 = performance.now();
    const frame = (now) => {
      const k = from === T ? 1 : Math.min(1, (now - t0) / 450), e = 1 - (1 - k) ** 3, m = (a, b) => a + (b - a) * e;
      spot = { l: m(from.l, T.l), t: m(from.t, T.t), r: m(from.r, T.r), b: m(from.b, T.b), rad: T.rad };
      const hole = rounded(spot, T.rad === Infinity ? (spot.r - spot.l) / 2 * e + 12 * (1 - e) : 12);
      dim.setAttribute("d", `M0,0H${innerWidth}V${innerHeight}H0Z${hole}`);
      edge.setAttribute("d", hole);
      if (k < 1) glide = requestAnimationFrame(frame);
    };
    frame(t0);
  }

  // The arrow: from a label next to the card to the spot. The label goes on a free side of the card, and the
  // arrow must not cross the label, the card, Penny's chat or the spot itself, so nothing covers the words.
  // Of the ways that fit, the one whose arrow is closest to 170px long wins (long enough to notice, not a trip
  // across the screen), and one that hugs the edge of the window loses. No way fits, or a phone-sized screen:
  // no arrow, the spot is enough.
  const mid = (a) => [(a.l + a.r) / 2, (a.t + a.b) / 2];
  // Where the line from p (inside a) to q leaves a.
  function leave(a, p, q) {
    const dx = q[0] - p[0], dy = q[1] - p[1];
    const k = Math.min(dx ? ((dx > 0 ? a.r : a.l) - p[0]) / dx : Infinity, dy ? ((dy > 0 ? a.b : a.t) - p[1]) / dy : Infinity);
    return [p[0] + dx * k, p[1] + dy * k];
  }
  const bez = (s, c1, c2, e, t) => [0, 1].map((i) => (1 - t) ** 3 * s[i] + 3 * (1 - t) ** 2 * t * c1[i] + 3 * (1 - t) * t * t * c2[i] + t ** 3 * e[i]);
  function route(L, T, bow, avoid) {
    let s = leave(L, mid(L), mid(T)), e = leave(T, mid(T), mid(L));
    const len = Math.hypot(e[0] - s[0], e[1] - s[1]);
    if (len < 70) return null;
    const ux = (e[0] - s[0]) / len, uy = (e[1] - s[1]) / len;
    s = [s[0] + ux * 8, s[1] + uy * 8]; e = [e[0] - ux * 8, e[1] - uy * 8];
    const dx = e[0] - s[0], dy = e[1] - s[1], k = bow * Math.min(70, len * 0.28);
    const c1 = [s[0] + dx * 0.3 - uy * k, s[1] + dy * 0.3 + ux * k], c2 = [s[0] + dx * 0.75 - uy * k * 0.7, s[1] + dy * 0.75 + ux * k * 0.7];
    let room = Infinity;
    for (let i = 1; i < 24; i++) {
      const p = bez(s, c1, c2, e, i / 24);
      if (!inside(p, { l: 4, t: 4, r: innerWidth - 4, b: innerHeight - 4 }) || [L, T, ...avoid].some((a) => inside(p, a))) return null;
      room = Math.min(room, p[0], p[1], innerWidth - p[0], innerHeight - p[1]);
    }
    return { s, c1, c2, e, score: Math.abs(len - 170) + Math.max(0, 48 - room) * 8 };
  }
  function arrow(T, animate) {
    pen.forEach((p) => { p.getAnimations().forEach((x) => x.cancel()); p.removeAttribute("d"); p.style.strokeDasharray = ""; });
    tag.getAnimations().forEach((x) => x.cancel());
    tag.hidden = true;
    const say = STEPS[at]?.point, text = typeof say === "function" ? say() : say;
    if (!T || card.hidden || !text || innerWidth < 860) return;
    tag.textContent = text; tag.hidden = false;
    const w = tag.offsetWidth, h = tag.offsetHeight, C = rect(card), g = 18;
    // The tag and its arrow keep off the card, Penny's button and chat, and the sidebar, unless the step points into one
    const avoid = [grow(C, 6), ...[$("#cl-launch"), $("#cl-panel.open"), $("aside.side")]
      .filter((el) => el?.offsetWidth && !lit.some((l) => el.contains(l))).map((el) => grow(rect(el), 6))];
    const spots = [[C.l + 18, C.t - g - h], [C.r - w - 18, C.t - g - h], [C.r + g, C.t + 12], [C.r + g, C.b - h - 12],
      [C.l + 18, C.b + g], [C.r - w - 18, C.b + g], [C.l - g - w, C.t + 12]];
    let best = null;
    for (const [x, y] of spots) {
      const L = { l: x, t: y, r: x + w, b: y + h };
      if (L.l < 8 || L.t < 8 || L.r > innerWidth - 8 || L.b > innerHeight - 8 || [grow(T, 10), ...avoid].some((a) => meets(L, a))) continue;
      for (const bow of [1, -1]) {
        const r = route(grow(L, 2), T, bow, avoid);
        if (r && (!best || r.score < best.score)) best = { ...r, L };
      }
    }
    if (!best) { tag.hidden = true; return; }
    const { s, c1, c2, e, L } = best;
    Object.assign(tag.style, { left: `${L.l}px`, top: `${L.t}px` });
    const back = Math.atan2(e[1] - c2[1], e[0] - c2[0]) + Math.PI, hl = 14;
    const line = `M${s} C${c1} ${c2} ${e}`;
    const head = `M${e[0] + Math.cos(back - 0.5) * hl},${e[1] + Math.sin(back - 0.5) * hl} L${e} L${e[0] + Math.cos(back + 0.42) * hl},${e[1] + Math.sin(back + 0.42) * hl}`;
    pen.forEach((p, i) => p.setAttribute("d", i % 2 ? head : line));
    if (!animate || calm()) return;
    // Drawn once, like a pen: the line, then the head, while the label fades in. Then it stays still.
    pen.forEach((p, i) => {
      const n = p.getTotalLength();
      p.style.strokeDasharray = n;
      p.animate([{ strokeDashoffset: n }, { strokeDashoffset: 0 }], i % 2 ? { duration: 160, delay: 790, fill: "backwards" } : { duration: 600, delay: 200, easing: "ease-in-out", fill: "backwards" });
    });
    tag.animate([{ opacity: 0, transform: "translateY(4px)" }, { opacity: 1, transform: "none" }], { duration: 250, delay: 100, fill: "backwards" });
  }

  // Draw it all for the current step. `animate`: glide and draw. Not on scroll or resize, where it just follows.
  let drawn = "";
  function paint(animate) {
    const T = target();
    place(T);
    const key = JSON.stringify([T, rect(card), at, innerWidth, innerHeight]);
    if (!animate && key === drawn) return;
    drawn = key;
    spotlight(T, animate);
    arrow(T, animate);
  }
  function light(at) {
    lit.forEach((el) => el.classList.remove("tour-at", "tour-lit"));
    lit = typeof at === "function" ? at() : at ? [...document.querySelectorAll(at)] : [];
    // tour-lit marks what the card points at, before it's measured: Kai's tutorial card, hidden on a phone while the
    // tour talks, comes back when the card points inside it (web/style.css). tour-at (below) is only for a scroll.
    lit.forEach((el) => el.classList.add("tour-lit"));
    grown.disconnect(); grown.observe(document.body); lit.forEach((el) => grown.observe(el));
    const b = lit.length && box(lit);
    if (b && area(b.seen) < area(b.full) * 0.98) {
      // Not all on screen: scroll so it starts near the top, and the card has room below it.
      before.moved = true;
      lit.forEach((el) => el.classList.add("tour-at"));
      lit.find((el) => el.getBoundingClientRect().height)?.scrollIntoView({ block: "start", inline: "start" });
    }
    paint(true);
  }
  addEventListener("scroll", () => paint(false), { capture: true, passive: true });
  addEventListener("resize", () => paint(false));
  // The page can change size under an open card (the CRM's customer list fills in after it loads): the spot follows.
  const grown = new ResizeObserver(() => { if (!card.hidden) paint(false); });
  // `focus`: move the focus to the card's main button. Not when the tour opens by itself, so it never takes
  // the focus from what you were doing.
  function draw(focus = true) {
    const s = STEPS[at];
    card.innerHTML = `<header>${window.face ? window.face("Kai", { size: "md" }) : ""}<p><b>Kai</b><span>${esc(PAGE?.name || "Store tour")} · ${at + 1} of ${STEPS.length}</span></p>
        <button type="button" class="tour-x" data-tour="close" aria-label="Close the tour">&#x2715;</button></header>
      <h2 id="tour-h">${s.title}</h2><p>${typeof s.say === "function" ? s.say() : s.say}</p>
      ${s.try ? `<div class="tour-try">${s.try.map((q) => `<button type="button" class="du-chip${tried.has(q) ? " tried" : ""}" data-ask="${esc(q)}">${esc(q)}</button>`).join("")}</div>` : ""}
      ${s.got && heard ? `<p class="tour-got">${s.got}</p>` : ""}
      ${s.more ? `<p class="tour-next">${s.more()}</p>` : ""}
      <footer><span class="tour-dots" aria-hidden="true">${STEPS.map((_, i) => `<i class="${i === at ? "on" : ""}"></i>`).join("")}</span>
        ${at ? `<button type="button" class="tour-btn ghost" data-tour="back">Back</button>` : `<button type="button" class="tour-skip" data-tour="close">Skip tour</button>`}
        <button type="button" class="tour-btn" data-tour="${s.end ? "close" : "next"}">${s.end ? "Done" : "Next"}</button></footer>`;
    // On a phone Penny's open chat fills the screen and hides what the other cards point at: close it, with its own button.
    const panel = $("#cl-panel.open");
    if (s.at !== chat && panel && panel.offsetWidth >= innerWidth) $("#cl-close")?.click();
    // The sidebar's tour button would say the same thing again: it steps back until the last card points at it.
    if (!PAGE) open.classList.toggle("tour-quiet", !s.end);
    s.enter?.();
    light(s.at);
    live.textContent = `Step ${at + 1} of ${STEPS.length}: ${card.querySelector("h2").textContent}`;
    if (focus) card.querySelector('[data-tour="next"], [data-tour="close"]:not(.tour-x)')?.focus();
  }
  function show(on, focus = true, from = 0) {
    if (on && card.hidden) back = document.activeElement;  // where the focus goes back to when the tour closes
    if (on) { const hi = $("#cl-hello"); if (hi) hi.hidden = true; }  // one card at a time: Penny's hello waits (web/widget.js)
    card.hidden = !on;
    // One Kai at a time: on a phone his tutorial card (.tm-tip) steps aside while his tour talks (web/style.css).
    document.body.classList.toggle("touring", on);
    open?.setAttribute("aria-expanded", on);
    // When the tour closes, put the page and the sidebar back where they were before the tour scrolled them.
    const side = $(".side"), nav = $(".side nav");
    if (on) {
      before = { x: scrollX, y: scrollY, side: side?.scrollTop, nav: nav?.scrollLeft, moved: false };
      watch(); at = from; draw(focus);
    } else {
      light(null);
      open?.classList.remove("tour-quiet");
      live.textContent = "";
      if (before?.moved) { scrollTo(before.x, before.y); if (side) side.scrollTop = before.side; if (nav) nav.scrollLeft = before.nav; }
      // back where you started it (the button, or Kai's button for Ask Kai's row); after opening by itself, the button
      const to = back && back !== document.body && back.isConnected && back.getClientRects().length ? back : open?.getClientRects().length ? open : $("#side-tab") || open;  // the button hides with the menu
      if (focus) to?.focus({ preventScroll: true });
    }
    localStorage.setItem(PAGE ? PAGE.key : "tour.store", "1");
  }
  open?.addEventListener("click", () => { paused = null; show(card.hidden); });
  // Ask Kai's row starts it, passing Kai's button: the row hides with the panel, so the focus goes back to the button.
  if (PAGE) PAGE.start = (from) => { paused = null; show(true); if (from) back = from; };
  card.addEventListener("click", (e) => {
    // A Try it chip opens Penny's chat (web/widget.js). On a small screen the chat fills it, so the tour steps aside.
    // It comes back on the same card when the chat closes (watch(), below).
    if (e.target.closest("[data-ask]") && innerWidth < 860) { paused = at; return setTimeout(() => show(false, false)); }
    const b = e.target.closest("[data-tour]");
    if (!b) return;
    const k = b.dataset.tour;
    if (k === "close") return show(false);
    at = Math.max(0, Math.min(STEPS.length - 1, at + (k === "next" ? 1 : -1)));
    draw();
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !card.hidden) show(false); });

  // Follow Penny's chat while the card is up: the spot moves when the chat opens or closes, and when Penny
  // answers a question you sent, the "Try" card says so and ticks the question if it was one of the chips.
  // The chat is drawn by web/widget.js, which runs after this file, so start watching when the tour first opens.
  let watching = false;
  function watch() {
    const panel = $("#cl-panel"), log = $("#cl-log");
    if (watching || !panel || !log) return;
    watching = true;
    // Only when the chat opens or closes: lighting the panel touches its class, which would wake this again.
    let wasOpen = panel.classList.contains("open");
    new MutationObserver(() => {
      if (panel.classList.contains("open") === wasOpen) return;
      wasOpen = !wasOpen;
      if (!wasOpen && paused !== null) { const from = paused; paused = null; return show(true, false, from); }
      if (!card.hidden && STEPS[at].at === chat) light(chat);
    }).observe(panel, { attributes: true, attributeFilter: ["class"] });
    new MutationObserver((changes) => {
      if (card.hidden && paused === null) return;
      const added = changes.flatMap((c) => [...c.addedNodes]).filter((el) => el.classList?.contains("msg"));
      // A saved chat drawn again (another customer, or the page loading) adds questions and answers at once.
      // That's not Penny answering you: a real answer comes after your question, never with it.
      const is = (k) => added.some((el) => el.classList.contains(k) && !el.classList.contains("typing"));
      if (is("user") && is("bot")) { asked = null; return; }
      for (const el of added) {
        if (el.classList.contains("user")) asked = el.textContent.trim();
        else if (el.classList.contains("bot") && !el.classList.contains("typing") && asked !== null) {
          const q = STEPS.flatMap((s) => s.try || []).find((x) => asked.startsWith(x));
          if (q) tried.add(q);
          asked = null; heard = true;
          if (STEPS[at].got && !card.hidden) { draw(false); live.textContent = card.querySelector(".tour-got").textContent; }
        }
      }
    }).observe(log, { childList: true });
  }

  // A page's own tour: on your first visit, once the page is showing. "Look around anyway" on the later card counts.
  if (PAGE) {
    const main = $("main");
    const first = () => { if (!localStorage.getItem(PAGE.key) && !main?.classList.contains("is-later") && card.hidden) show(true, false); };
    addEventListener("load", first);
    if (main) new MutationObserver(first).observe(main, { attributes: true, attributeFilter: ["class"] });
    return;
  }
  // First visit to the home page, or #tour on any store page. Late, so Penny's launcher is on the page to point at.
  const first = location.pathname === "/shop" && !localStorage.getItem("tour.store") && !location.search;
  if (first || location.hash === "#tour") addEventListener("load", () => show(true, location.hash === "#tour"));
})();
