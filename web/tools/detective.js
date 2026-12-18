// Trace Detective (/tools/detective, workshop/detective.py). Each case is a complaint about Penny and the trace of the
// chat behind it. Find the span that caused it, then say where the fix goes: code, the prompt or the articles.
// Scoring: opening a span is free, but the case's clock runs while you read; a wrong answer costs time. A closed case
// scores 100, plus a point a second left, plus Sharp eye if both answers were right the first time. At 0 it goes cold.
// The run is saved in localStorage (KEY), and so are your best score and each case's best medal (BEST), which Play
// again keeps. Nothing is sent anywhere.
(() => {
  "use strict";
  const D = JSON.parse(document.getElementById("td-data").textContent);
  const C = D.cases, KEY = "detective-v1", BEST = "detective-best-v1";
  const RANKS = D.ranks;  // [[points, name], ...], highest first
  const KIND = { context: "context", llm: "model call", tool: "tool", guardrail: "guardrail", error: "error" };  // the course's words (web/waterfall.js)
  const KEYS = [  // the trace key, in the words of Unit 8's lesson 1
    ["context", "The prompt, the chat so far and the tool list, put together to send to the model."],
    ["llm", "One call to the model. It either asks for a tool or writes the answer."],
    ["tool", "Your code ran a tool the model asked for, and got a result."],
    ["guardrail", "A rule in code ran: a secret removed, a hazard caught, a return checked."],
    ["error", "Something failed, such as the model not answering."]];
  const MEDAL = { sharp: ["🎯", "Sharp eye"], closed: ["✔", "Closed"], cold: ["❄", "Cold"] };
  const ORDER = { sharp: 3, closed: 2, cold: 1 };
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const phone = () => matchMedia("(max-width: 760px)").matches;
  const root = document.getElementById("td"), hud = document.getElementById("td-hud");
  root.querySelector("noscript")?.remove();
  const app = document.createElement("div");
  root.append(app);

  const blank = () => ({ open: [], wrong1: [], wrong2: [], q1: false, q2: false, el: 0, cold: false, started: false });
  const fresh = (relaxed = false) => ({ v: 1, i: 0, ...blank(), relaxed, results: [], done: false });
  const load = (k) => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } };
  const keep = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode: the game still plays */ } };
  let S = load(KEY);
  if (!S || S.v !== 1 || typeof S.i !== "number" || S.i > C.length || !Array.isArray(S.results)) S = fresh();
  let B = load(BEST);
  if (!B || typeof B.best !== "number" || typeof B.medals !== "object" || !B.medals) B = { best: 0, medals: {} };
  const save = () => keep(KEY, S);

  let flash = "", miss = "", newBest = false, keyOpen = S.i === 0 && !S.results.length;
  const num = (n) => n.toLocaleString("en-US");
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const code = (s) => esc(s).replace(/`([^`]+)`/g, "<code>$1</code>");
  const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
  const cur = () => C[S.i];
  const pen = () => (S.relaxed ? 0 : (S.wrong1.length + S.wrong2.length) * D.wrong_cost);
  const left = () => (S.relaxed ? D.clock : Math.max(0, Math.ceil(D.clock - S.el - pen())));
  const closed = () => S.q2 || S.cold;
  const live = () => S.started && !closed();  // a case under way
  const total = () => S.results.reduce((a, r) => a + r.pts, 0);
  const rank = (p) => RANKS.find(([n]) => p >= n)[1];
  const ms = (n) => (n >= 1000 ? `${(n / 1000).toFixed(n >= 10000 ? 0 : 1)} s` : `${n} ms`);

  // ---- moves -----------------------------------------------------------------------------------------------------
  function openSpan(j) {  // free: only the clock pays for reading
    if (closed() || S.open.includes(j)) return;
    S.started = true;
    S.open.push(j);
    miss = "";
    check();
  }

  function pick1(j) {
    if (closed() || S.q1 || S.wrong1.includes(j)) return;
    S.started = true;
    if (j === cur().culprit) { S.q1 = true; miss = ""; }
    else { S.wrong1.push(j); miss = `Not span ${j}.${S.relaxed ? "" : ` −${D.wrong_cost} s.`}`; }
    check();
    if (S.q1 && phone()) app.querySelector("[data-fix]")?.focus({ preventScroll: true });
  }

  function pick2(f) {
    if (closed() || !S.q1 || S.wrong2.includes(f)) return;
    if (f === cur().fix) { S.q2 = true; miss = ""; finish(false); }
    else { S.wrong2.push(f); miss = `Not ${D.fixes[f].toLowerCase()}.${S.relaxed ? "" : ` −${D.wrong_cost} s.`}`; check(); }
  }

  function check() {  // after a wrong answer: has the case gone cold?
    if (!closed() && !S.relaxed && left() <= 0) { S.cold = true; finish(true); return; }
    save();
    render();
  }

  function finish(cold) {
    const sharp = !cold && !S.wrong1.length && !S.wrong2.length, l = cold ? 0 : left();
    const pts = cold ? 0 : 100 + (S.relaxed ? 0 : l) + (sharp ? D.sharp : 0);
    const medal = cold ? "cold" : sharp ? "sharp" : "closed", id = cur().id;
    S.results.push({ id, pts, left: l, sharp, cold, medal, opens: S.open.length, wrong: S.wrong1.length + S.wrong2.length,
      spans: [...S.wrong1], fixes: [...S.wrong2], secs: Math.round(S.el), relaxed: S.relaxed });  // the picks feed the end's lessons
    if ((ORDER[medal] || 0) > (ORDER[B.medals[id]] || 0)) B.medals[id] = medal;
    keep(BEST, B);
    save();
    render();
    // On a phone the questions rode at the bottom of the screen: bring the stamp up once the closed card is drawn.
    if (phone()) requestAnimationFrame(() => {
      const v = app.querySelector(".td-closed");
      if (v) scrollTo({ top: v.getBoundingClientRect().top + scrollY - 8, behavior: reduced ? "auto" : "smooth" });
    });
  }

  function next() {
    if (!closed()) return;
    Object.assign(S, blank());
    miss = "";
    if (S.i === 0) keyOpen = false;  // the key was there for the first case; after that it's one tap away
    if (S.i + 1 >= C.length) {
      S.done = true; S.i = C.length;
      newBest = total() > B.best;
      if (newBest) { B.best = total(); keep(BEST, B); }
    } else S.i += 1;
    save();
    render();
    const top = document.getElementById("td-top");
    scrollTo({ top: top ? top.getBoundingClientRect().top + scrollY - 70 : 0, behavior: reduced ? "auto" : "smooth" });
  }

  function again() {
    S = fresh(S.relaxed); flash = ""; miss = ""; newBest = false;
    save();
    render();
  }

  // ---- views -----------------------------------------------------------------------------------------------------
  function clockText() {
    if (S.relaxed) return "off";
    return `${!S.started && !closed() ? D.clock : left()}s`;
  }

  function hudView() {
    const n = Math.min(S.i + 1, C.length), hot = live() && !S.relaxed && left() <= 20;
    hud.innerHTML = `<div class="gm-chip"><small>Case</small><b>${S.done ? C.length : n} of ${C.length}</b></div>
      ${S.done ? "" : `<div class="gm-chip${hot ? " red" : ""}"><small>Clock</small><b data-clock>⏱ ${clockText()}</b></div>`}
      <div class="gm-chip hot"><small>Points</small><b>${num(total())}</b></div>
      <div class="gm-chip"><small>Best</small><b>${B.best ? num(B.best) : "—"}</b></div>`;
  }

  function note(c) {
    const owner = c.who === "Owner";
    const stars = owner ? '<span class="st own">The owner\'s note</span>'
      : `<span class="st" aria-label="${c.stars} of 5 stars">${"★".repeat(c.stars)}${"☆".repeat(5 - c.stars)}</span>`;
    return `<div class="td-note"><div class="who"><img src="${c.art}" alt=""><div><b>${owner ? "Copper Pot's owner" : esc(c.who)}</b>${stars}</div></div>
      <p>“${code(c.note)}”</p><small>Case ${S.i + 1} · ${esc(c.title)}</small></div>
      <div class="td-asked"><small>What ${owner ? "Jordan" : esc(c.who)} asked Penny</small><p>“${code(c.ask)}”</p></div>`;
  }

  function key() {
    return `<details class="td-key"${keyOpen ? " open" : ""}><summary>Trace key: what each span is</summary><ul>
      ${KEYS.map(([k, t]) => `<li><span class="k ${k === "guardrail" ? "grd" : k}">${KIND[k]}</span>${esc(t)}</li>`).join("")}
      <li><span class="bar" aria-hidden="true"><i></i></span>Each bar shows when the step ran and how long it took.</li>
      <li><span class="x">✕ error</span>A step that failed. It isn't always the cause.</li></ul></details>`;
  }

  function board(c) {
    const T = c.total || 1, show = closed();
    const spans = c.spans.map((s, k) => {
      const j = k + 1, open = S.open.includes(j) || show, culprit = show && j === c.culprit, mine = show && S.wrong1.includes(j);
      const a = (s.start / T) * 100, w = Math.max(1.2, (s.ms / T) * 100);
      return `<li class="td-s${culprit ? " culprit" : ""}${mine ? " mine" : ""}${open ? " open" : ""}${s.ok ? "" : " bad"}" style="--r:${[-.6, .5, -.3, .7, -.5, .3, -.4][k % 7]}deg">
        ${culprit ? '<span class="tag">Culprit</span>' : mine ? `<span class="tag">Your pick${S.relaxed ? "" : `<span class="cost"> · −${D.wrong_cost} s</span>`}</span>` : ""}
        <button type="button" class="h" data-span="${j}"${open ? " disabled" : ""} aria-expanded="${open}">
          <span class="n">${j}</span><span class="k ${s.kind === "guardrail" ? "grd" : s.kind}">${KIND[s.kind]}</span>
          <span class="nm">${esc(s.name)}</span>${s.ok ? "" : '<span class="x">✕ error</span>'}<span class="ms">${ms(s.ms)}</span>
          ${open ? "" : '<span class="op">Open<span aria-hidden="true"> ▾</span></span>'}</button>
        <div class="gantt" aria-hidden="true"><i style="--a:${a}%;--w:${Math.min(w, 100 - a)}%"></i></div>
        ${open ? `<div class="out">${code(s.detail)}</div>` : ""}</li>`;
    }).join("");
    return `<div class="td-board"><h2>The trace</h2>${key()}<div class="td-time" aria-hidden="true"><span>0</span><span>${ms(c.total)}</span></div>
      <ol class="td-spans">${spans}</ol></div>`;
  }

  function verdict(c) {
    const n = c.spans.length, off = closed();
    const clock = `<span class="tclock${live() && !S.relaxed && left() <= 20 ? " red" : ""}" data-clock>⏱ ${clockText()}</span>`;
    const q1 = `<div class="q q-1"><h3><span>1 · Which span caused it?</span>${S.q1 ? "" : clock}</h3><div class="td-pick">${Array.from({ length: n }, (_, k) => k + 1).map((j) => {
      const cls = S.q1 && j === c.culprit ? " yes" : S.wrong1.includes(j) ? " dim" : "";
      return `<button type="button" class="pk${cls}" data-pick="${j}" aria-label="Span ${j}"${S.q1 || S.wrong1.includes(j) || off ? " disabled" : ""}>${j}</button>`;
    }).join("")}</div></div>`;
    const q2 = S.q1 || off ? `<div class="q q-2"><h3><span>2 · Where does the fix go?</span>${off ? "" : clock}</h3><div class="td-pick">${Object.entries(D.fixes).map(([f, label]) => {
      const cls = S.q2 && f === c.fix ? " yes" : S.wrong2.includes(f) ? " dim" : "";
      return `<button type="button" class="pk wide${cls}" data-fix="${f}"${S.q2 || S.wrong2.includes(f) || off ? " disabled" : ""}>${label}</button>`;
    }).join("")}</div></div>` : '<p class="td-wait">Then: where does the fix go? Code, the prompt or the articles.</p>';
    const m = `<p class="td-miss" role="status">${miss && !off ? esc(miss) : ""}</p>`;
    return `<div class="gm-card td-v${S.q1 ? " q1" : ""}${off ? " done" : ""}">${q1}${q2}${m}${off ? solved(c) : rules()}</div>`;
  }

  function rules(cls = "") {  // "ph": the phone's copy, under the note, since the questions ride at the bottom of the screen there
    return `<div class="td-rules${cls ? " " + cls : ""}"><b>How it scores</b><ul>
      <li>100 for a case closed${S.relaxed ? "" : ", plus a point for each second left"}.</li>
      <li>+${D.sharp} Sharp eye: both answers right the first time.</li>
      ${S.relaxed ? "<li>Clock off: no time points, and no case goes cold.</li>"
        : `<li>Opening a span is free, but the clock runs from your first tap. A wrong answer costs ${D.wrong_cost} s; at 0 the case goes cold.</li>`}</ul></div>`;
  }

  function solved(c) {
    const r = S.results[S.results.length - 1], [icon, word] = MEDAL[r.medal];
    const rows = r.cold ? "<div><span>Cold case</span><b>0</b></div>"
      : `<div><span>Case closed</span><b>100</b></div>${S.relaxed ? "" : `<div><span>Seconds left</span><b>${r.left}</b></div>`}
         ${r.sharp ? `<div><span>🎯 Sharp eye</span><b>${D.sharp}</b></div>` : ""}`;
    const last = S.i + 1 >= C.length;
    return `<div class="td-closed"><div class="td-stamps"><div class="td-stamp${r.cold ? " cold" : ""}">${r.cold ? "Cold case" : "Case closed"}</div>
      <span class="td-medal m-${r.medal}"><span aria-hidden="true">${icon}</span> ${word}</span></div>
      <p><b>Span ${c.culprit}:</b> ${esc(c.why)}</p><p><b>${D.fixes[c.fix]}:</b> ${esc(c.fix_why)}</p>
      <div class="td-pts">${rows}<div class="tot"><span>This case</span><b>${num(r.pts)}</b></div></div>
      <button type="button" class="gm-btn" data-next>${last ? "See your record →" : "Next case →"}</button></div>`;
  }

  function playView() {
    const c = cur();
    const lock = live() && !S.relaxed;  // the clock can't be stopped mid-case, or it would be a free read
    return `<div class="td-main"><div class="td-left">${note(c)}${closed() ? "" : rules("ph")}</div>${board(c)}${verdict(c)}</div>
      <div class="td-foot"><button type="button" class="gm-btn ghost sm" data-relax aria-pressed="${!S.relaxed}"${live() ? " disabled" : ""}
        title="${lock ? "You can change it before your first tap on a case" : "Play without the clock: no time points, and no case goes cold"}">⏱ Clock: ${S.relaxed ? "off" : "on"}</button>
      <span class="gm-unit">The cases are made up, but they use the course store's orders, articles and rules, and the same kinds of span as Penny's real traces.</span></div>`;
  }

  function stats() {
    const R = S.results, n = R.filter((r) => !r.cold).length, sharp = R.filter((r) => r.sharp).length;
    const avg = R.length ? Math.max(1, Math.round(R.reduce((a, r) => a + r.secs, 0) / R.length)) : 0;
    return { n, sharp, avg, pts: total() };
  }

  function ladder(pts) {  // the ranks, lowest first, with yours marked and the points to the next
    const up = [...RANKS].reverse(), at = up.findIndex(([n], k) => pts >= n && (k + 1 >= up.length || pts < up[k + 1][0]));
    const nextR = up[at + 1];
    return `<div class="gm-ladder"><ol>${up.map(([n, name], k) => `<li class="${k === at ? "at" : k < at ? "past" : ""}"><b>${name}</b><small>${n ? num(n) : "0"}+</small></li>`).join("")}</ol>
      <p>${nextR ? `<b>${num(nextR[0] - pts)}</b> more points to ${nextR[1]}.` : "The top rank: every case closed with time to spare."}</p></div>`;
  }

  // The end's three lessons come from your run: the red span you picked, the layer you put a fix in, the spans you
  // picked before the culprit. A clean run (or one saved before the picks were) gets the lesson the cases teach anyway.
  const ALSO = { code: "A prompt can be talked out of a rule; code can't.",
    prompt: "The tools and the articles had it right; what she said didn't.",
    articles: "Penny passed on what the article said, and the article was wrong." };
  const TITLE = { code: "Code decides what the tools and the loop do.", prompt: "What she says goes in the prompt.", articles: "What she knows goes in the articles." };
  const lc = (f) => D.fixes[f].replace(/^The /, "the ").replace(/^Code$/, "code");
  const andList = (xs) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`);
  const times = (n) => (n === 1 ? "once" : n === 2 ? "twice" : `${n} times`);
  function taught(R) {
    const byId = Object.fromEntries(C.map((c) => [c.id, c])), picks = [];
    R.forEach((r) => (r.spans || []).forEach((j) => { const c = byId[r.id]; if (c && c.spans[j - 1]) picks.push({ c, j, red: !c.spans[j - 1].ok }); }));
    const red = picks.filter((p) => p.red), other = picks.filter((p) => !p.red), out = [];
    const first = (t) => t.split(/(?<=\.) /)[0];
    if (red.length) {
      const { c, j } = red[0];
      out.push([`red fooled you ${times(new Set(red.map((p) => p.c.id)).size)}`, "warn", "Red isn't always the cause.",
        `In <i>${esc(c.title)}</i> you picked span ${j}, which failed. ${esc(first(c.why))}`, "/learn/errors#read", "Unit 9 · Write notes"]);
    } else out.push(["red didn't fool you", "good", "Fix what started it.",
      "In the spinning chat every round failed after the first timeout, so fix that one. In the refund case a timeout came first and Penny recovered: worth a note, not the cause.",
      "/learn/errors#read", "Unit 9 · Write notes"]);
    const pairs = {};  // the layer you picked → the one it was: the pair you got wrong most often
    R.forEach((r) => { const c = byId[r.id]; if (c) (r.fixes || []).forEach((f) => { const k = `${f}>${c.fix}`; (pairs[k] = pairs[k] || []).push(c); }); });
    const top = Object.entries(pairs).sort((a, b) => b[1].length - a[1].length)[0];
    if (top) {
      const [f, fix] = top[0].split(">"), cs = top[1];
      out.push([`${f} ✕ ${cs.length}`, "warn", TITLE[fix],
        `In ${andList(cs.map((c) => `<i>${esc(c.title)}</i>`))} you picked ${lc(f)}; ${cs.length === 1 ? "the fix went" : "each fix went"} in ${lc(fix)}. ${ALSO[fix]}`,
        "/learn/errors#fix", "Unit 9 · Fix the right layer"]);
    } else {
      const tally = { code: 0, prompt: 0, articles: 0 };
      C.forEach((c) => { tally[c.fix] += 1; });
      out.push([`code ${tally.code} · prompt ${tally.prompt} · articles ${tally.articles}`, "good", "Each fix has its place.",
        "Money, data and the loop go in code, what she says goes in the prompt, and what she knows goes in the articles.", "/learn/errors#fix", "Unit 9 · Fix the right layer"]);
    }
    const clean = R.filter((r) => !r.cold && !r.wrong).length, o = other[0];
    out.push([`${clean} of ${C.length} clean`, o || clean * 2 < C.length ? "warn" : "good", "A trace shows which step made the decision.",
      o ? `In <i>${esc(o.c.title)}</i> you picked span ${o.j}; it was span ${o.c.culprit}. Open the spans first: what each step saw says which one went wrong.`
        : "The kinds, the times and the red marks say where to look; opening a span shows what that step saw.", "/learn/trace#why", "Unit 8 · Debugging with traces"]);
    return out;
  }

  function endView() {
    const menu = window.Share && !Share.sys() ? ' aria-haspopup="menu" aria-expanded="false"' : "";  // a laptop's Share opens a menu
    const { n, sharp, avg, pts } = stats(), R = S.results, by = Object.fromEntries(R.map((r) => [r.id, r]));
    const lesson = (tag, cls, title, body, href, unit) => `<li class="gm-l"><span class="gm-pill ${cls}">${tag}</span><b>${title}</b><p>${body}</p><a href="${href}">${unit} →</a></li>`;
    const r = rank(pts);
    return `<div class="gm-endgrid"><div>
      <div class="gm-share td-share"><div class="badge">${r.split(" ").map((w) => `<span>${w}</span>`).join(" ")}</div><div class="k">Trace Detective</div>
        <div class="big">I closed <em>${n} of ${C.length}</em> cases, ${sharp} with a sharp eye.</div>
        <div class="quote">${avg} s a case · <b>${num(pts)}</b> points${newBest ? ' · <span class="nb">New best!</span>' : ""}</div>
        <div class="dare">Can you beat ${num(pts)} points?</div>
        <div class="url">agentclassroom.dev/tools/detective</div></div>
      <div class="gm-row td-acts"><button type="button" class="gm-btn" data-share${menu}>Share</button>
        <button type="button" class="gm-btn ghost" data-again>Play again</button><span class="gm-flash" role="status">${esc(flash)}</span></div>
      ${ladder(pts)}
      <div class="gm-card td-files"><h2>Case files</h2><ul class="td-cases">${C.map((c, k) => {
        const x = by[c.id] || { pts: 0, cold: true, medal: "cold", wrong: 0 }, [icon, word] = MEDAL[x.medal];
        const best = B.medals[c.id] && B.medals[c.id] !== x.medal ? ` · best ${MEDAL[B.medals[c.id]][1].toLowerCase()}` : "";
        return `<li class="${x.cold ? "miss" : ""}"><span class="md" title="${word}" aria-label="${word}">${icon}</span><span>${esc(c.title)}<small>${x.cold ? "went cold" : x.sharp ? "sharp eye" : plural(x.wrong, "wrong answer")}${best}</small></span>
          <span class="fx">${D.fixes[c.fix]}</span><b>${x.pts}</b></li>`;
      }).join("")}</ul></div></div>
      <div class="gm-card"><h2>What the cases taught you</h2><ul class="gm-learn">${taught(R).map((x) => lesson(...x)).join("")}</ul></div></div>`;
  }

  function render() {
    root.classList.toggle("end", S.done);
    hudView();
    app.innerHTML = S.done ? endView() : playView();
  }

  // Share: web/share.js (seo.TOOL_SHARE_JS) opens the blog's menu on a laptop, this line drafted for LinkedIn, X and
  // Bluesky, and the share sheet on a phone. Without it, the line and the link go on the clipboard.
  async function share(btn) {
    const { n, sharp, pts } = stats();
    const text = `I closed ${n} of ${C.length} cases in Trace Detective, ${sharp} with a sharp eye: ${num(pts)} points, ${rank(pts)}. Can you beat it?`;
    const url = location.origin + "/tools/detective";
    if (window.Share) { Share.press(btn, { url, title: "Trace Detective", text }); return; }
    try {
      if (navigator.share) { await navigator.share({ title: "Trace Detective", text, url }); return; }
      await navigator.clipboard.writeText(`${text} ${url}`);
      flash = "Copied: paste it anywhere.";
    } catch { flash = navigator.share ? "" : "Couldn't copy. Select the card's line instead."; }
    render();
  }

  app.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b || b.disabled) return;
    if (b.dataset.span) openSpan(+b.dataset.span);
    else if (b.dataset.pick) pick1(+b.dataset.pick);
    else if (b.dataset.fix) pick2(b.dataset.fix);
    else if ("next" in b.dataset) next();
    else if ("share" in b.dataset) share(b);
    else if ("again" in b.dataset) again();
    else if ("relax" in b.dataset) { if (!live()) { S.relaxed = !S.relaxed; save(); render(); } }
  });
  // The key stays as you left it when the board redraws ("toggle" doesn't bubble, so listen on the way down).
  app.addEventListener("toggle", (e) => { if (e.target.matches?.(".td-key")) keyOpen = e.target.open; }, true);

  // The clock: only while a case is under way, after your first tap, with the page in view.
  let ticks = 0;
  setInterval(() => {
    if (S.done || !live() || S.relaxed || document.hidden) return;
    S.el += 0.25;
    if (left() <= 0) { S.cold = true; finish(true); return; }
    if (++ticks % 4 === 0) save();
    const l = left();
    document.querySelectorAll("[data-clock]").forEach((el) => {
      el.textContent = `⏱ ${l}s`;
      (el.closest(".gm-chip") || el).classList.toggle("red", l <= 20);
    });
  }, 250);

  render();
})();
