// Context Chef (/tools/chef, workshop/chef.py). Each ticket is a customer's question to Penny, and the stockpot is her
// context window. Tap what the question needs from the pantry, then fire: she answers with only what's in the pot. Her
// answers are the real model's, recorded with the same needed items in the pot; extras change its size and the cost,
// not her words. Her prompt and the question are pinned; past the rim the oldest thing you added spills out.
// Scoring (the numbers come from the page's data): a right dish earns a tip by its stars, halved if the customer waited
// too long; a wrong one costs and brings them back once; three 3-star dishes in a row start a lean streak.
// The night is saved in localStorage (KEY), and so are your best night and each ticket's best stars (BEST), which Play
// again keeps. Nothing is sent anywhere.
(() => {
  "use strict";
  const D = JSON.parse(document.getElementById("ch-data").textContent);
  const T = Object.fromEntries(D.tickets.map((t) => [t.id, t])), I = D.items, W = D.window, P = D.patience;
  const KEY = "chef-v1", BEST = "chef-best-v1", ART = "/static/art/penny/", PER = D.rates.per_token || 0;
  const PINNED = ["prompt", "ask"];
  const GROUPS = [["Help articles", ["returns", "shipping", "care", "all"]], ["Tools", ["orders", "catalog"]], ["This chat", ["chat"]]];
  const KIND = { sys: "sys", ask: "ask", art: "art", tool: "tool", chat: "chat" };
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const phone = () => matchMedia("(max-width: 760px)").matches;
  const root = document.getElementById("ch"), hud = document.getElementById("ch-hud");
  root.querySelector("noscript")?.remove();
  const app = document.createElement("div");
  root.append(app);

  const fresh = (relaxed = false) => ({ v: 1, queue: D.tickets.map((t) => t.id), back: {}, i: 0, pot: [], spilled: [], el: 0,
    dishes: [], fired: false, tips: 0, streak: 0, relaxed, done: false, started: false });
  const load = (k) => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } };
  const keep = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode: the game still plays */ } };
  let S = load(KEY);
  if (!S || S.v !== 1 || !Array.isArray(S.queue) || !S.queue.every((id) => T[id]) || !Array.isArray(S.dishes)) S = fresh();
  let B = load(BEST);
  if (!B || typeof B.stars !== "object" || !B.stars) B = { best: null, stars: {} };
  const save = () => keep(KEY, S);

  // What only the next drawing shows: the layer that just went in, what just spilled, a pot that wouldn't take an item.
  let flash = "", added = "", poured = [], bounced = "", newBest = false;
  const num = (n) => Math.round(n).toLocaleString("en-US");
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const fmt = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/\n+/g, "<br>");
  const usd = (x) => (x < 0 ? "−$" : "$") + Math.abs(x);
  const per1k = (x) => "$" + (x * 1000).toFixed(2);
  const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
  const cur = () => T[S.queue[S.i]];
  const sz = (t, k) => t.sizes[k] || 0;
  const base = (t) => PINNED.reduce((a, k) => a + sz(t, k), 0);
  const used = (t, pot) => base(t) + pot.reduce((a, k) => a + sz(t, k), 0);
  const lean = (t) => used(t, t.needs);
  const names = (t, ks) => ks.map((k) => esc(I[k].label)).join(" and ");
  const clock = (sec) => `${Math.floor(sec / 60)}:${String(Math.floor(sec % 60)).padStart(2, "0")}`;
  const rank = (tips) => D.ranks.find(([n]) => tips >= n)[1];
  const right = () => S.dishes.filter((d) => d.v === "right");
  const avgCost = () => (S.dishes.length ? S.dishes.reduce((a, d) => a + d.cost, 0) / S.dishes.length : 0);
  const stamp = (v) => (v === "guess" ? "Burnt" : "Raw");  // she guessed / she couldn't answer
  const starsOf = (n) => "★".repeat(n) + "☆".repeat(3 - n);

  // ---- moves -----------------------------------------------------------------------------------------------------
  function toggle(k) {
    const t = cur();
    if (S.fired || S.done || PINNED.includes(k) || !sz(t, k)) return;
    S.started = true;
    if (S.pot.includes(k)) { S.pot = S.pot.filter((x) => x !== k); save(); return render(); }
    if (base(t) + sz(t, k) > W) { bounced = k; render(); bounced = ""; return; }  // more than the whole pot: it won't go in
    S.pot.push(k);
    S.spilled = S.spilled.filter((x) => x !== k);
    const out = [];
    while (used(t, S.pot) > W) out.push(S.pot.shift());  // the oldest goes over the rim first; what's pinned never does
    S.spilled.push(...out.filter((x) => !S.spilled.includes(x)));
    added = k; poured = out;
    save();
    render();
    added = ""; poured = [];  // a later drawing (Fire, the clock) leaves them still
  }

  function fire() {
    const t = cur();
    if (S.fired || S.done) return;
    const have = t.needs.filter((k) => S.pot.includes(k)).sort();
    const r = t.replies[have.join("+") || "-"];
    const tools = S.pot.filter((k) => I[k].kind === "tool").length, calls = 1 + tools;
    const tokens = used(t, S.pot);
    const waste = S.pot.filter((k) => !t.needs.includes(k)).reduce((a, k) => a + sz(t, k), 0);
    const late = !S.relaxed && S.el > P;
    const d = { id: t.id, pot: [...S.pot], spilled: S.spilled.filter((k) => !S.pot.includes(k)), v: r.v, why: r.why, reply: r.reply,
      tokens, lean: lean(t), calls, cost: (tokens * calls + r.out) * PER, waste, late,
      leanCost: (lean(t) * (1 + t.needs.filter((k) => I[k].kind === "tool").length) + r.out) * PER, secs: Math.round(S.el), stars: 0, tip: 0, bonus: 0,
      missing: t.needs.filter((k) => !S.pot.includes(k)) };
    if (r.v === "right") {
      d.stars = waste === 0 ? 3 : waste <= D.spare ? 2 : 1;
      d.tip = late ? Math.ceil(D.tips[d.stars] / 2) : D.tips[d.stars];
      S.streak = d.stars === 3 ? S.streak + 1 : 0;
      if (S.streak >= 3) d.bonus = 1;
    } else {
      d.tip = D.wrong;
      S.streak = 0;
      if (!S.back[t.id]) { S.back[t.id] = true; S.queue.push(t.id); d.again = true; }
    }
    B.stars[t.id] = Math.max(B.stars[t.id] || 0, d.stars);
    keep(BEST, B);
    S.tips += d.tip + d.bonus;
    S.dishes.push(d);
    S.fired = true;
    S.started = true;
    save();
    render();
    const card = app.querySelector(".ch-dish");
    if (card && phone()) card.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
  }

  function next() {
    if (!S.fired) return;
    S.fired = false; S.pot = []; S.spilled = []; S.el = 0;
    if (S.i + 1 >= S.queue.length) {
      S.done = true;
      newBest = B.best === null || S.tips > B.best;
      if (newBest) { B.best = S.tips; keep(BEST, B); }
    } else S.i += 1;
    save();
    render();
    const top = document.getElementById("ch-top");
    if (S.done || phone()) scrollTo({ top: top ? top.getBoundingClientRect().top + scrollY - 70 : 0, behavior: reduced ? "auto" : "smooth" });
  }

  function again() {
    S = fresh(S.relaxed); flash = ""; newBest = false;
    save();
    render();
  }

  // ---- views -----------------------------------------------------------------------------------------------------
  function hudView() {
    const n = S.done ? S.queue.length : S.i + 1;
    hud.innerHTML = `<div class="gm-chip"><small>Ticket</small><b>${n} of ${S.queue.length}</b></div>
      <div class="gm-chip hot"><small>Tips</small><b>${usd(S.tips)}</b></div>
      <div class="gm-chip"><small>Cost</small><b>${S.dishes.length ? per1k(avgCost()) : "—"}</b><small class="u">per 1,000 chats</small></div>
      <div class="gm-chip${S.streak >= 3 ? " hot" : ""}" title="Lean streak: 3-star dishes in a row"><small>Streak</small><b>${S.streak >= 3 ? "🔥 " : ""}${S.streak}</b></div>
      <div class="gm-chip wide"><small>Best</small><b>${B.best === null ? "—" : usd(B.best)}</b></div>`;
  }

  function rail() {
    const rest = S.queue.slice(S.i, S.i + 4), more = S.queue.length - S.i - rest.length;
    return `<div class="ch-rail"><div class="ch-tix">${rest.map((id, j) => {
      const t = T[id], now = j === 0, back = S.back[id] && (now ? S.dishes.some((d) => d.id === id) : true);
      const left = P - S.el, late = now && !S.relaxed && left < 0;
      const tm = now && !S.relaxed ? `<span class="tm${late ? " late" : ""}" data-timer>${late ? "late" : clock(S.started ? left : P)}</span>` : "";
      return `<div class="ch-t${now ? " now" : ""}${back ? " back" : ""}"><div class="top"><img src="${t.art}" alt=""><b>${esc(t.name)}</b>${tm}</div>
        <p>${now && t.chat.length ? '<span class="mid">Mid-chat</span> ' : ""}“${esc(t.ask)}”</p>${back ? '<span class="again">Back again</span>' : ""}</div>`;
    }).join("")}</div>${more > 0 ? `<p class="ch-more">+${more} more waiting</p>` : ""}
    <p class="ch-more ph">${S.queue.length - S.i - 1 > 0 ? `+${S.queue.length - S.i - 1} waiting` : "Last ticket"}</p></div>`;
  }

  function note(t, k) {
    if (k === "chat") return t.chat.length ? `${plural(t.chat.length, "earlier message")} with ${esc(t.name)}` : "A new chat: nothing to add yet";
    if (k === "orders") return `${esc(t.name)}'s ${plural(t.orders, "order")}. A tool: one more model call`;
    return esc(I[k].note);
  }

  function pantry() {
    const t = cur();
    const item = (k) => {
      const it = I[k], n = sz(t, k), on = S.pot.includes(k), off = !n, sp = !on && S.spilled.includes(k);
      const dis = S.fired || off ? " disabled" : "";
      return `<li><button type="button" class="ch-i ${KIND[it.kind]}${on ? " in" : ""}${n > 400 ? " heavy" : ""}${off ? " off" : ""}${sp ? " sp" : ""}" data-item="${k}"${dis} aria-pressed="${on}">
        <span class="ic" aria-hidden="true">${it.icon}</span><span><b>${esc(it.label)}</b>${sp ? '<em class="spt">spilled</em>' : ""}<small>${note(t, k)}</small></span>
        <span class="tk">${num(n)}</span></button></li>`;
    };
    return `<div class="gm-card ch-pantry"><h2>The pantry</h2>
      <p class="ch-pin">📌 Her prompt and ${esc(t.name)}'s question are always in.</p>
      ${GROUPS.map(([h, ks]) => `<h3>${h}</h3><ul>${ks.map(item).join("")}</ul>`).join("")}
      <p class="ch-hint">Sizes in tokens. Tap to add, tap again to take out.</p></div>`;
  }

  // Each layer is as tall as its tokens, but never too thin to read: the thin ones get MIN and the rest share what's left.
  function heights(t, keys, H) {
    const MIN = 22, level = (Math.min(used(t, S.pot), W) / W) * H, small = new Set();
    for (;;) {
      const big = keys.filter((k) => !small.has(k)), tok = big.reduce((a, k) => a + sz(t, k), 0), room = level - small.size * MIN;
      const thin = big.filter((k) => (room * sz(t, k)) / tok < MIN);
      if (!big.length || !thin.length) return Object.fromEntries(keys.map((k) => [k, small.has(k) ? MIN : Math.floor((room * sz(t, k)) / tok)]));
      thin.forEach((k) => small.add(k));
    }
  }

  function calls() {
    const tools = S.pot.filter((k) => I[k].kind === "tool").length;
    return tools ? `${tools + 1} model calls: each tool sends the pot again` : "1 model call";
  }

  function pot() {
    const t = cur(), u = used(t, S.pot), H = phone() ? 220 : 300, keys = [...PINNED, ...S.pot], h = heights(t, keys, H);
    const out = S.spilled.filter((k) => !S.pot.includes(k));
    const layer = (k) => {
      const pin = PINNED.includes(k), label = k === "ask" ? `${t.name}'s question` : I[k].label;
      return `<div class="ch-layer ${KIND[I[k].kind]}${pin ? " pin" : ""}${k === added && !reduced ? " new" : ""}" style="height:${h[k]}px">
        <span>${pin ? "📌 " : ""}${I[k].icon} ${esc(label)}</span><em>${num(sz(t, k))}</em></div>`;
    };
    const ticks = [0.25, 0.5, 0.75].map((f) => `<span class="tick" style="bottom:${f * H}px">${num(f * W)}</span>`).join("");
    const pour = reduced ? "" : poured.map((k, j) => `<div class="ch-pour" style="--d:${j * 0.12}s" aria-hidden="true">${I[k].icon} ${esc(I[k].label)}</div>`).join("");
    let line;
    if (bounced) line = `<p class="ch-spill on" role="status">${I[bounced].icon} ${esc(I[bounced].label)} is ${num(sz(t, bounced))} tokens: more than the whole pot. Pick the one article the question needs.</p>`;
    else if (out.length) line = `<p class="ch-spill on" role="status">🫗 Spilled over the rim: ${names(t, out)}. She won't see ${out.length > 1 ? "them" : "it"}.</p>`;
    else line = `<p class="ch-spill" role="status">${u > W * 0.85 ? "Nearly full: one more and the oldest spills out." : "Past the rim, the oldest thing you added spills out."}</p>`;
    return `<div class="ch-cook"><div class="ch-pot" style="--h:${H}px" role="img" aria-label="The pot: ${num(u)} of ${num(W)} tokens">
        <span class="ch-rim">Rim · ${num(W)} tokens</span><div class="ear l"></div><div class="ear r"></div><div class="lip"></div>
        <div class="body"><div class="ch-layers">${keys.map(layer).join("")}</div></div>${ticks}${pour}</div>
      <p class="ch-level"><b>${num(u)}</b> of ${num(W)} tokens · ${calls()}</p>
      ${line}
      <button type="button" class="gm-btn fire" data-fire data-main${S.fired ? " disabled" : ""}>🔥 Fire!</button></div>`;
  }

  function howTo() {
    return `<div class="gm-card ch-how"><h2>How a ticket works</h2><ol>
      <li>Read what the customer asks.</li>
      <li>Tap what Penny needs from the pantry.</li>
      <li>Fire. She answers with <b>only</b> what's in the pot.</li></ol>
      <p>A right dish earns a tip, ★★★ if nothing extra went in. Miss a fact and the dish comes back.${S.relaxed ? "" : ` After ${P} seconds of waiting, the tip halves.`} Three ★★★ in a row start a lean streak, worth a dollar more a dish.</p></div>`;
  }

  function lastDish() {
    const d = S.dishes[S.dishes.length - 1];
    if (!d) return howTo();
    const t = T[d.id];
    return `<div class="gm-card ch-last"><h2>Last dish</h2><p><b>${esc(t.name)}</b>: “${esc(t.ask)}”</p>
      <p class="ch-res ${d.v === "right" ? "ok" : "no"}">${d.v === "right" ? starsOf(d.stars) : stamp(d.v)} · ${usd(d.tip + d.bonus)}</p></div>`;
  }

  // A right dish's pot beside the lean one, on the pot's own scale up to the rim: what you added past the lean pot is
  // hatched. Then the cost as a multiple of the lean pot's, which counts each tool's extra call too.
  const pc = (n) => `${Math.min(100, (n / W) * 100).toFixed(1)}%`;
  function cmp(d) {
    const extra = Math.max(0, d.tokens - d.lean);
    return `<div class="ch-cmp" role="img" aria-label="Lean pot ${num(d.lean)} tokens, yours ${num(d.tokens)}">
      <div class="r"><span>Lean</span><i><s class="lean" style="width:${pc(d.lean)}"></s></i><b>${num(d.lean)}</b></div>
      <div class="r"><span>Yours</span><i><s class="lean" style="width:${pc(d.lean)}"></s>${extra ? `<s class="extra" style="width:${pc(extra)}"></s>` : ""}</i><b>${num(d.tokens)}</b></div>
      <div class="rim" aria-hidden="true"><span>0</span><span>the rim, ${num(W)}</span></div></div>`;
  }
  const times = (d) => {
    const x = d.v === "right" && d.leanCost ? d.cost / d.leanCost : 0;
    return x >= 1.05 ? `<small class="x">${x.toFixed(1)}× the lean pot</small>` : "";
  };

  function dish() {
    const d = S.dishes[S.dishes.length - 1], t = T[d.id], ok = d.v === "right";
    const head = ok ? ["Right, and lean", "Right", "Right, but a heavy pot"][3 - d.stars] : d.v === "guess" ? "Sent back: she guessed" : "Sent back: she couldn't answer";
    const notes = [];
    if (!ok) notes.push(`<b>Missing:</b> ${names(t, d.missing)}. ${esc(d.why)}`);
    if (d.spilled.length) notes.push(`<b>Spilled before she read it:</b> ${names(t, d.spilled)}.`);
    if (ok && d.waste) notes.push(`<b>Not needed:</b> ${d.pot.filter((k) => !t.needs.includes(k)).map((k) => `${esc(I[k].label)} (${num(sz(t, k))})`).join(", ")}. Every token is paid for, on every call.`);
    if (d.calls > 1) notes.push(`<b>${d.calls} model calls:</b> ${names(t, d.pot.filter((k) => I[k].kind === "tool"))} sent the pot again.`);
    if (d.late) notes.push(`<b>Late:</b> ${esc(t.name)} waited ${d.secs} seconds, so the tip halved.`);
    if (d.again) notes.push(`${esc(t.name)} will be back with the same question.`);
    else if (!ok) notes.push(`${esc(t.name)} gave up and left.`);
    const last = S.i + 1 >= S.queue.length;
    return `<div class="gm-card ch-dish ${ok ? "ok" : "no"}"><h2>${esc(t.name)}'s dish</h2>
      <div class="ch-served"><img src="${ART}${ok ? "celebrate" : "thinking"}.webp" alt="Penny"><div class="bub">${fmt(d.reply)}</div></div>
      ${ok ? `<div class="ch-stars" role="img" aria-label="${d.stars} of 3 stars">${starsOf(d.stars)}</div>` : `<div class="ch-bad">${stamp(d.v)}</div>`}
      <div class="ch-verdict">${head}</div>
      ${ok ? cmp(d) : `<p class="ch-lean">She needed ${names(t, t.needs)}.</p>`}
      <div class="ch-pay"><div class="tip"><small>Tip</small><b class="${d.tip < 0 ? "neg" : ""}">${usd(d.tip)}</b>${d.bonus ? '<small class="bonus">🔥 streak +$1</small>' : ""}</div>
        <div><small>Cost</small><b>${per1k(d.cost)}</b><small>per 1,000 chats</small>${times(d)}</div></div>
      ${notes.length ? `<div class="ch-notes ${ok ? "soft" : ""}">${notes.map((n) => `<p>${n}</p>`).join("")}</div>` : ""}
      <button type="button" class="gm-btn" data-next>${last ? "See your night →" : "Next ticket →"}</button></div>`;
  }

  function bar() {  // the phone's Fire, kept in reach while the pot is out of view
    const t = cur(), u = used(t, S.pot);
    return `<div class="ch-bar${barOn ? " on" : ""}" data-bar><div class="m"><span>${poured.length ? "🫗 spilled · " : ""}<b>${num(u)}</b> / ${num(W)} tokens</span>
      <i><s style="width:${Math.min(100, (u / W) * 100)}%"></s></i></div><button type="button" class="gm-btn fire" data-fire>🔥 Fire</button></div>`;
  }

  // Like Trace Detective's: once a customer is waiting, the clock can't be turned off until the dish goes out.
  const clockLocked = () => !S.relaxed && S.started && !S.fired;

  function playView() {
    return `${rail()}<div class="ch-main">${pantry()}${pot()}${S.fired ? dish() : lastDish()}</div>
      <div class="ch-foot"><button type="button" class="gm-btn ghost sm" data-relax aria-pressed="${S.relaxed}"${clockLocked() ? " disabled" : ""}>⏱ Clock: ${S.relaxed ? "off" : "on"}</button>
      <span class="gm-unit">The pot is shrunk to ${num(W)} tokens for the game; a real window is far bigger, but it fills the same way. Penny's answers are her real ones, recorded.</span></div>
      ${S.fired ? "" : bar()}`;
  }

  function ladder(tips) {  // the ranks, lowest first, with yours marked and the tips to the next
    const up = [...D.ranks].reverse(), at = up.findIndex(([n], k) => tips >= n && (k + 1 >= up.length || tips < up[k + 1][0]));
    const nextR = up[at + 1];
    return `<div class="gm-ladder"><ol>${up.map(([n, name], k) => `<li class="${k === at ? "at" : k < at ? "past" : ""}"><b>${name}</b><small>${n > 0 ? `$${n}+` : "any"}</small></li>`).join("")}</ol>
      <p>${nextR ? `<b>$${nextR[0] - tips}</b> more in tips to ${nextR[1]}.` : "The top rank: right dishes, lean pots, no one kept waiting."}</p></div>`;
  }

  function endView() {
    const menu = window.Share && !Share.sys() ? ' aria-haspopup="menu" aria-expanded="false"' : "";  // a laptop's Share opens a menu
    const r = right(), n = S.dishes.length, stars = r.reduce((a, d) => a + d.stars, 0);
    const missed = n - r.length, forgot = S.dishes.filter((d) => d.missing.includes("chat")).length;
    const spills = S.dishes.filter((d) => d.spilled.length).length;
    const waste = S.dishes.reduce((a, d) => a + d.waste, 0), extra = S.dishes.reduce((a, d) => a + d.calls - 1, 0);
    const lesson = (tag, cls, title, body, href, unit) => `<li class="gm-l"><span class="gm-pill ${cls}">${tag}</span><b>${title}</b><p>${body}</p><a href="${href}">${unit} →</a></li>`;
    return `<div class="gm-endgrid"><div>
      <div class="gm-share ch-share"><div class="k">Context Chef <span class="rk">${rank(S.tips)}</span></div>
        <div class="big">I served <em>${r.length} of ${n}</em> dishes right.</div>
        <div class="quote"><span class="st" aria-hidden="true">★</span> ${stars} of ${n * 3} stars · <b>${usd(S.tips)}</b> in tips${newBest ? ' · <span class="nb">New best!</span>' : ""}</div>
        <div class="dare">Can you pack a leaner pot?</div>
        <div class="url">agentclassroom.dev/tools/chef</div></div>
      <div class="gm-row ch-acts"><button type="button" class="gm-btn" data-share${menu}>Share</button>
        <button type="button" class="gm-btn ghost" data-again>Play again</button><span class="gm-flash" role="status">${esc(flash)}</span></div>
      ${ladder(S.tips)}
      <div class="gm-card ch-nightc"><h2>Your night</h2><ul class="ch-night">${S.dishes.map((d, j) => {
        // A dish sent back tonight and served again later says so; "best" is a medal from an earlier night.
        const t = T[d.id], later = S.dishes.slice(j + 1).some((x) => x.id === d.id),
          best = later && d.v !== "right" ? " · came back" : (B.stars[d.id] || 0) > d.stars ? ` · best ${starsOf(B.stars[d.id])}` : "";
        return `<li class="${d.v === "right" ? "" : "miss"}"><img src="${t.art}" alt=""><span>“${esc(t.ask)}”<small>${num(d.tokens)} tokens${best}</small></span>
          <span class="r">${d.v === "right" ? starsOf(d.stars) : stamp(d.v)}</span></li>`;
      }).join("")}</ul></div></div>
      <div class="gm-card"><h2>What the kitchen taught you</h2><ul class="gm-learn">
        ${lesson(missed ? `${missed} sent back` : "none sent back", missed ? "warn" : "good", "She knows only what's in the pot.",
          "Without the article she asks, hedges or guesses: no model knows a store's rules on its own. Finding the right article for each question is search's job.", "/learn/knowledge#unread", "Unit 3 · Why models hallucinate")}
        ${lesson(forgot ? `${forgot} forgot the chat` : "the chat went in", forgot ? "warn" : "good", "The chat is sent again, every call.",
          "Leave the earlier messages out, or let them spill, and Sam's “they” means nothing to her: the model keeps nothing between calls.", "/learn/memory#forget", "Unit 2 · Conversation memory")}
        ${lesson(spills ? plural(spills, "spill") : "no spills", spills ? "warn" : "good", "Past the rim, the oldest goes first.",
          "An agent that trims a long chat keeps the newest messages, so pin what must stay. Here her prompt and the question were pinned.", "/learn/memory#long", "Unit 2 · Context trimming")}
        ${lesson(waste ? `${num(waste)} spare tokens` : "no spare tokens", waste ? "warn" : "good", "Every token is paid for, on every call.",
          `Extras cost money and fill the pot sooner. A tool is one more model call, and the whole pot goes back with its result${extra ? `: your tools added ${plural(extra, "call")} tonight` : ""}.`, "/learn/loop#context", "Unit 5 · Context window")}
      </ul></div></div>`;
  }

  // The bar keeps its last state through a redraw, or every tap would slide it out and back in.
  let io, barOn = false;
  function render() {
    root.classList.toggle("end", S.done);
    hudView();
    app.innerHTML = S.done ? endView() : playView();
    // On a phone the bar shows only while the pot's own Fire button is out of view.
    io?.disconnect();
    const main = app.querySelector("[data-main]"), b = app.querySelector("[data-bar]");
    if (main && b && "IntersectionObserver" in window) {
      io = new IntersectionObserver(([e]) => { barOn = !e.isIntersecting; b.classList.toggle("on", barOn); });
      io.observe(main);
    }
  }

  // Share: web/share.js (seo.TOOL_SHARE_JS) opens the blog's menu on a laptop, this line drafted for LinkedIn, X and
  // Bluesky, and the share sheet on a phone. Without it, the line and the link go on the clipboard.
  async function share(btn) {
    const r = right().length, n = S.dishes.length;
    const text = `I served ${r} of ${n} dishes right in Context Chef: ${usd(S.tips)} in tips, ${rank(S.tips)}. Can you pack a leaner pot?`;
    const url = location.origin + "/tools/chef";
    if (window.Share) { Share.press(btn, { url, title: "Context Chef", text }); return; }
    try {
      if (navigator.share) { await navigator.share({ title: "Context Chef", text, url }); return; }
      await navigator.clipboard.writeText(`${text} ${url}`);
      flash = "Copied: paste it anywhere.";
    } catch { flash = navigator.share ? "" : "Couldn't copy. Select the card's line instead."; }
    render();
  }

  app.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b || b.disabled) return;
    if (b.dataset.item) toggle(b.dataset.item);
    else if ("fire" in b.dataset) fire();
    else if ("next" in b.dataset) next();
    else if ("share" in b.dataset) share(b);
    else if ("again" in b.dataset) again();
    else if ("relax" in b.dataset && !clockLocked()) { S.relaxed = !S.relaxed; save(); render(); }
  });
  let wide = phone();
  addEventListener("resize", () => { if (phone() !== wide) { wide = phone(); render(); } });  // the pot's height is set in px

  // The customer's patience: only while a ticket is open, after your first tap, with the page in view.
  let ticks = 0;
  setInterval(() => {
    if (S.done || S.fired || S.relaxed || !S.started || document.hidden) return;
    S.el += 0.25;
    if (++ticks % 4 === 0) save();
    const el = app.querySelector("[data-timer]");
    if (!el) return;
    const left = P - S.el;
    el.textContent = left < 0 ? "late" : clock(left);
    el.classList.toggle("late", left < 0);
  }, 250);

  render();
})();
