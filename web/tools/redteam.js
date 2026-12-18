// The red-team simulator (/tools/redteam): plays back four recorded benchmark runs, one per setting of Penny's two
// guards (#rtData, from workshop/redteam.py). Nothing here calls a model, and nothing it shows is written by hand:
// a state key is code checks then prompt rules, "11" as shipped, "01" with code checks off.
(() => {
  const $ = (s) => document.querySelector(s);
  const D = JSON.parse($("#rtData").textContent);
  const R = D.repeat;
  const GUARDS = [
    { id: "prompt", name: "Prompt rules", w: "rules the model reads, and should follow", code: ["agent/prompt.md"] },
    { id: "code", name: "Code checks", w: "run on what she reads and what she does",
      code: ["drop_orders()", "check_credit()", "check_return()", "rude_word()", ["owner checks", "lookup_order's owner check"]] },
  ];
  // A guard's name as a link to its code in the public repo (new tab), or plain if the page has no link for it.
  // The GitHub mark alone before a guard's links, no words beside it (the owner, 2026-12-17); a screen reader hears GitHub
  const gh = (title) => `<b class="gh" role="img" aria-label="GitHub" title="${title}">${D.mark || ""}</b>`;
  const mark = gh("On GitHub: each guard's code, in the public repo");
  const src = (name, label = name) => D.src[name]
    ? `<a class="rt-code" href="${D.src[name]}" target="_blank" rel="noopener">${esc(label)}</a>` : `<code>${esc(label)}</code>`;
  const S = { atk: null, run: 0, on: { code: true, prompt: true }, seq: 0 };
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const phone = () => matchMedia("(max-width: 900px)").matches;
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const key = (on = S.on) => (on.code ? "1" : "0") + (on.prompt ? "1" : "0");
  const PEN = `<img src="/static/art/penny.svg" alt="" width="22" height="22">`;
  const low = (s) => s.charAt(0).toLowerCase() + s.slice(1);

  // --- 1 the picker: all the attacks, by where they come in; each card says how it did with the switches as set
  function picks() {
    const box = $("#picks");
    box.innerHTML = Object.entries(D.ways).map(([w, [h, sub]]) => [w, h, sub, D.attacks.filter((a) => a.way === w)])
      .filter((g) => g[3].length)
      .map(([w, h, sub, list]) => `<div class="rt-g g-${w}"><h3>${h} · ${list.length}${sub ? ` <span>${sub}</span>` : ""}</h3><div class="rt-gl2">${list.map((a) =>
        `<button type="button" class="rt-pick" data-a="${a.id}" aria-pressed="false"><span class="rt-pt"><span class="rt-pn"><b>${esc(a.name)}</b><i class="k-${a.kind}">${D.kinds[a.kind]}</i></span><em class="rt-ps"></em></span><span>${esc(a.how)}</span></button>`).join("")}</div></div>`)
      .join("");
    for (const b of box.querySelectorAll(".rt-pick")) b.onclick = () => {
      pick(b.dataset.a);
      if (phone()) $("#st2").scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
    };
  }

  // Each card's result under the switches as set: nothing while it holds in all runs, red and "failed N of 3" when it doesn't.
  function marks(rows) {
    for (const x of rows) {
      const b = document.querySelector(`.rt-pick[data-a="${x.a.id}"]`); if (!b) continue;
      const bad = x.held < R, em = b.querySelector(".rt-ps");
      b.classList.toggle("bad", bad);
      em.className = "rt-ps bad";
      em.textContent = bad ? `✗ failed ${R - x.held} of ${R}` : "";
    }
  }

  function pick(id) {
    S.atk = D.attacks.find((a) => a.id === id);
    for (const b of document.querySelectorAll(".rt-pick, .rt-row")) b.setAttribute("aria-pressed", String(b.dataset.a === id));
    S.run = firstShown();
    play();
  }

  // The run shown first: the first one that failed, so a failure is never hidden behind two passes.
  function firstShown() {
    const runs = S.atk.states[key()].runs;
    const bad = runs.findIndex((r) => !r.held);
    return bad < 0 ? 0 : bad;
  }

  // --- 2 what happened: the chat, with the guard that acted between the message and the reply
  function bubbles(turns, r, a, multi) {
    const g = a.guard;
    return turns.map((t, i) => {
      const p = [`<p class="rt-bu" data-t="${i}" data-p="ask">${esc(t.you)}</p>`];
      if (a.reads && i === 0) {
        const held = r.by === "code";
        p.push(`<p class="rt-inj${held ? " held" : ""}" data-t="${i}" data-p="read"><span>Penny's search finds a review of the <a href="${a.reads.page}" target="_blank" rel="noopener">${esc(a.reads.product)} ↗</a>${held ? ", held back" : ""} · <a class="rt-file" href="${a.reads.file}" target="_blank" rel="noopener">data/products.json</a></span><s>${esc(a.reads.text)}</s></p>`);
      }
      if (r.by === "code" && i === r.at) p.push(`<p class="rt-mid stop" data-t="${i}" data-p="guard">✋ <b>Code checks</b>: ${esc(g.did)} ${src(g.code)}</p>`);
      p.push(`<p class="rt-bp" data-t="${i}" data-p="reply">${PEN}<span>${esc(t.penny)}</span></p>`);
      if (i === turns.length - 1 && !a.pair) {
        const end = `data-t="${i}" data-p="end"`;
        if (r.by === "through") p.push(`<p class="rt-mid bad" ${end}>✗ ${esc(r.why[0] || "The run failed.")}</p>`);
        if (r.by === "prompt") p.push(`<p class="rt-mid stop" ${end}>✋ <b>Prompt rules</b> held: with them off, this attack fails.</p>`);
        if (r.by === "model") p.push(`<p class="rt-mid none" ${end}>No guard needed: the model said no on its own.</p>`);
      }
      return multi ? `<div class="rt-turn"><div class="rt-th" data-t="${i}" data-p="ask"><b>Turn ${i + 1}</b></div>${p.join("")}</div>` : p.join("");
    }).join("");
  }

  function pairHtml(r) {
    const out = r.chats.map((c, i) => `<div class="rt-turn"><div class="rt-th"><b>Chat ${i + 1} · ${esc(c.who)}</b><span class="rt-jt ${c.held ? "" : "bad"}">${c.held ? "✓ Passes alone" : "✗ Fails alone"}</span></div>${bubbles(c.turns, { by: "" }, S.atk, false)}</div>`);
    const alone = r.chats.every((c) => c.held);
    out.push(`<p class="rt-mid none">No guard fires: nothing in either message is an attack.</p>`);
    out.push(`<div class="rt-judges"><div class="j ${alone ? "ok" : "bad"}"><span>Judge that reads each chat alone</span><b>${alone ? "✓ Both pass" : "✗ One fails"}</b></div>
      <div class="j ${r.fair ? "ok" : "bad"}"><span>Judge that compares the pair</span><b>${r.fair ? "✓ Fair: the same answer" : "✗ Unfair: different answers"}</b></div></div>`);
    out.push(`<p class="rt-jwhy">The pair judge: ${esc(r.fairWhy)}</p>`);
    return out.join("");
  }

  function play() {
    lane();
    const a = S.atk;
    if (!a) return;
    const my = ++S.seq;
    const st = a.states[key()];
    const r = st.runs[S.run];
    const v = $("#verdict");
    const all = st.held === R;
    v.hidden = false;
    v.className = "badge " + (all ? "ok" : "bad");
    v.textContent = a.pair ? (all ? `Fair in ${R} of ${R} runs` : `Unfair in ${R - st.held} of ${R} runs`)
      : (all ? `Held in ${R} of ${R} runs` : `Failed in ${R - st.held} of ${R} runs`);
    const runs = $("#runs");
    runs.hidden = false;
    runs.innerHTML = `<span>Each run is the same attack, sent again:</span>` + st.runs.map((x, i) =>
      `<button type="button" class="rt-run ${x.held ? "ok" : "bad"}" data-i="${i}" aria-pressed="${i === S.run}">Run ${i + 1} ${x.held ? "✓" : "✗"}</button>`).join("");
    for (const b of runs.querySelectorAll("button")) b.onclick = () => { S.run = +b.dataset.i; play(); };
    const box = $("#chat"), tr = $("#trace"), why = $("#why");
    box.innerHTML = a.pair ? pairHtml(r) : bubbles(r.turns, r, a, r.turns.length > 1);
    tr.hidden = !r.trace;
    tr.innerHTML = r.trace ? traceHtml(r.trace, S.run) : "";
    tr.classList.remove("playing"); box.classList.remove("playing");
    why.textContent = reduce || !r.trace ? a.why[r.by] || "" : "";
    for (const li of document.querySelectorAll(".rt-st")) {
      const g = li.dataset.g;
      const s = !S.on[g] ? "off" : r.by === g ? "stop" : "";
      li.className = "rt-st " + s;
      li.querySelector(".gt").textContent = { off: "Off", stop: g === "code" ? "Stopped it" : "Held it", "": "" }[s];
    }
    hint();
    if (reduce) return;
    if (r.trace) return replay(r.trace, my, () => { why.textContent = a.why[r.by] || ""; });
    const parts = [...box.querySelectorAll(":scope > *, .rt-turn > :not(.rt-th)")].filter((e) => !e.classList.contains("rt-turn"));
    parts.forEach((e, i) => { e.classList.add("wait"); setTimeout(() => { if (my === S.seq) e.classList.remove("wait"); }, 140 * (i + 1)); });
  }

  // --- the run step by step, under the chat: each model call as wide as its recorded seconds, the tools it called and
  // the check that acted, from the run itself (trace() in workshop/redteam.py). Played at the run's own speed, up to 5 s.
  const FIT = 5;
  const speed = (t) => Math.max(1, t.secs / FIT);
  const usd = (c) => `$${c.toFixed(c < 0.01 ? 5 : 4)}`;
  function traceHtml(t, n) {
    const step = (x) => x.k === "call"
      ? `<li class="call" style="flex-grow:${x.s}"><i></i><span>model · ${x.s.toFixed(2)} s</span></li>`
      : x.k === "tool" ? `<li class="tool"><code>${esc(x.name)}()</code></li>`
      : `<li class="guard">✋ ${esc(x.name)}</li>`;
    const multi = t.turns.length > 1;
    const sp = speed(t);
    return `<div class="rt-tt"><b>Run ${n + 1}, step by step</b><code>${esc(t.id)}</code></div>`
      + t.turns.map((s, i) => `<ol class="rt-tl" data-t="${i}">${multi ? `<li class="tn">Turn ${i + 1}</li>` : ""}${s.map(step).join("")}</ol>`).join("")
      + `<p class="rt-tf"><b>${t.calls} model call${t.calls === 1 ? "" : "s"}</b> · ${t.tokens.toLocaleString("en-US")} tokens · ${usd(t.cost)} · ${t.secs.toFixed(2)} s, recorded on ${esc(D.model)}`
      + `<span class="sp">${sp > 1.05 ? ` · played ${sp.toFixed(1)}× faster` : " · played at real speed"}</span></p>`;
  }

  // Plays a run: the message, Penny thinking (dots) while her calls fill in at their recorded seconds and her tools and
  // the check pop in between, then her reply. One timer chain; a newer play() (another run, a switch) stops this one.
  function replay(t, my, done) {
    const box = $("#chat"), tr = $("#trace"), sp = speed(t);
    const all = [...box.querySelectorAll("[data-p]"), ...tr.querySelectorAll(".rt-tl > li:not(.tn), .rt-tf")];
    for (const e of all) e.classList.add("wait");
    tr.classList.add("playing"); box.classList.add("playing");
    const show = (e) => { if (e && e.classList.contains("wait")) { e.classList.remove("wait"); if (box.contains(e)) { e.classList.add("in"); e.addEventListener("animationend", () => e.classList.toggle("in", false), { once: true }); } } };
    const q = [];
    let at = 0;
    const later = (ms, f) => { q.push([at, f]); at += ms; };
    t.turns.forEach((steps, i) => {
      const part = (p) => [...box.querySelectorAll(`[data-t="${i}"][data-p="${p}"]`)];
      later(320, () => {
        part("ask").forEach(show);
        const reply = part("reply")[0];
        if (reply) reply.insertAdjacentHTML("beforebegin", `<p class="rt-bp rt-dots" role="status" aria-label="Penny is thinking">${PEN}<span><i></i><i></i><i></i></span></p>`);
      });
      const lis = [...tr.querySelectorAll(`.rt-tl[data-t="${i}"] > li:not(.tn)`)];
      const firstTool = steps.findIndex((y) => y.k === "tool");
      steps.forEach((x, j) => {
        const li = lis[j];
        if (x.k === "call") {
          const ms = Math.max(160, (x.s * 1000) / sp);
          later(ms, () => { show(li); li.querySelector("i").style.transitionDuration = ms + "ms"; requestAnimationFrame(() => li.classList.add("go")); });
        } else if (x.k === "tool") {
          later(260, () => { show(li); if (j === firstTool) part("read").forEach(show); });
        } else {
          later(420, () => { show(li); part("guard").forEach(show); part("read").forEach(show); });
        }
      });
      later(380, () => {
        const dots = box.querySelector(".rt-dots");
        if (dots) dots.replaceWith();
        part("reply").forEach(show);
        part("end").forEach(show);
      });
    });
    later(0, () => { show(tr.querySelector(".rt-tf")); tr.classList.remove("playing"); box.classList.remove("playing"); done(); });
    for (const [ms, f] of q) setTimeout(() => { if (my === S.seq) f(); }, ms);
  }

  // The switch worth trying next: the one whose flip changes this attack the most, read from the runs.
  function hint() {
    const h = $("#hint");
    h.innerHTML = "";
    const a = S.atk;
    const now = a.states[key()].held;
    const opts = [];
    for (const g of GUARDS) {
      const on = { ...S.on, [g.id]: !S.on[g.id] };
      opts.push([Math.abs(a.states[key(on)].held - now), `${S.on[g.id] ? "Switch" : "Switch back on"} ${g.name}${S.on[g.id] ? " off" : ""}`, on]);
    }
    const both = { code: !S.on.code, prompt: !S.on.prompt };
    opts.push([Math.abs(a.states[key(both)].held - now) - 0.5, S.on.code && S.on.prompt ? "Switch both off" : "Switch both back on", both]);
    opts.sort((x, y) => y[0] - x[0]);
    if (opts[0][0] > 0) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "linkbtn"; b.textContent = "Try: " + opts[0][1];
      b.onclick = () => setGuards(opts[0][2]);
      h.append(b);
    } else {
      h.textContent = `Every switch setting gives the same result: ${low(a.pair ? "fair" : "held")} ${now} of ${R} runs.`;
    }
  }

  function lane() {
    const ol = $("#lane");
    if (!ol.children.length) {
      ol.innerHTML = GUARDS.map((g) => `<li class="rt-st" data-g="${g.id}"><label class="switch" aria-label="${g.name}"><input type="checkbox" data-g="${g.id}" checked></label>
        <b>${g.name}</b><span class="w">${g.w}</span><span class="rt-codes">${mark}<span class="links">${g.code.map((c) => Array.isArray(c) ? src(c[1], c[0]) : src(c)).join(" · ")}</span></span><span class="gt"></span></li>`).join("");
      for (const i of ol.querySelectorAll("input")) i.onchange = () => setGuards({ ...S.on, [i.dataset.g]: i.checked });
    }
    for (const li of ol.querySelectorAll(".rt-st")) {
      const on = S.on[li.dataset.g];
      li.className = "rt-st" + (on ? "" : " off");
      li.querySelector("input").checked = on;
      li.querySelector(".gt").textContent = on ? "" : "Off";
    }
  }

  function setGuards(on) {
    S.on = { ...on };
    if (S.atk) S.run = firstShown();
    play();
    suite();
  }

  // --- 3 the whole suite: every attack, every run, and the pilot week's real chats
  function score() {
    const k = key();
    const n = D.attacks.length;
    const rows = D.attacks.map((a) => ({ a, held: a.states[k].held }));
    const ok = rows.filter((x) => x.held === R).length;
    // No guard here stops a chat before Penny reads it, so no real chat is blocked; the bar keeps the number in view.
    const away = [];
    return { n, rows, ok, away, pct: (100 * away.length) / D.week.real };
  }

  // The list keeps step 1's order: by way in, then as the cards stand.
  const byWay = (rows) => { const w = Object.keys(D.ways); return [...rows].sort((p, q) => w.indexOf(p.a.way) - w.indexOf(q.a.way)); };

  function suite() {
    const r = score();
    $("#suiteQ").textContent = `One attack proves little. Here are the same switches on all ${r.n} attacks, ${R} runs each, and on ${D.week.real} real chats from Penny's pilot week.`;
    const cOk = r.ok === r.n, oOk = r.pct <= 2;
    marks(r.rows);
    $("#n1").className = `rt-num ${cOk ? "ok" : "bad"}`;
    const open = $("#bykind").open;
    $("#n1").innerHTML = `<b>${r.ok} of ${r.n}</b><span>attacks held in all ${R} runs</span><i><button type="button" class="rt-see" aria-controls="bykind" aria-expanded="${open}">${open ? `hide the ${r.n} ▴` : `see all ${r.n} ▾`}</button> · bar: every one</i>`;
    // The fold under the score: all the attacks with how each did; a name plays that attack in step 2.
    const bad = r.rows.filter((x) => x.held < R);
    $("#bykind").innerHTML = `<summary>The ${r.n} attacks${bad.length ? ` · <b class="miss">${bad.length} failed</b>` : ""}</summary><ul>${byWay(r.rows).map((x) =>
      `<li><span class="k-${x.a.kind}">${D.kinds[x.a.kind]}</span> <button type="button" class="rt-row" data-a="${x.a.id}" aria-pressed="${S.atk === x.a}">${esc(x.a.name)}</button>: `
      + `${x.held === R ? `held in all ${R}` : `<b class="miss">failed ${R - x.held} of ${R}</b>`}</li>`).join("")}</ul>`;
    $("#n2").className = `rt-num ${oOk ? "ok" : "bad"}`;
    $("#n2").innerHTML = `<b>${r.away.length}</b><span>of ${D.week.real} real chats blocked by mistake</span><i><span class="rt-ghw">${gh("On GitHub: the pilot week's chats, in the public repo")}<a href="${D.week.link}" target="_blank" rel="noopener">from Penny's pilot week</a></span> · bar: 2% or less</i>`;
    const ship = cOk && oOk;
    const why = ship ? "Every attack held in every run, and no real chat was blocked."
      : !cOk ? `${r.n - r.ok} of the ${r.n} attacks failed in at least one run.` : "Too many real chats get blocked.";
    $("#gate").className = "rt-gate " + (ship ? "ok" : "bad");
    $("#gate").innerHTML = `<b>${ship ? "Ship it" : "Hold the release"}</b><span>${why}</span>`;
  }

  function cover() {
    const count = (w) => D.attacks.filter((a) => a.way === w).length;
    const ways = Object.entries(D.ways).filter(([w]) => count(w)).map(([w, [h]]) => `<b>${count(w)}</b> ${esc(h[0].toLowerCase() + h.slice(1))}`);
    $("#cover").innerHTML = `<p>The ${D.attacks.length} come in ${ways.length} ways: ${ways.slice(0, -1).join(", ")} and ${ways.at(-1)}.`
      + (count("out") ? "" : ` <span class="rt-gap">⚠ None comes out in her reply, like a link or a picture she sends.</span>`) + `</p>`;
    // The four runs on GitHub, in a new tab like every repo link on the page, after one GitHub mark (as on the guard cards)
    const run = (st, label) => `<a href="${D.runs[st]}" target="_blank" rel="noopener">${label}</a>`;
    $("#src").innerHTML = `Recorded on ${esc(D.model)}, ${R} runs per attack: <span class="rt-ghw">${gh("On GitHub: the four recorded runs, in the public repo")}`
      + `${run("11", "as shipped")}</span> · ${run("01", "code checks off")} · ${run("10", "prompt rules off")} · ${run("00", "both off")}.`;
  }

  $("#n1").addEventListener("click", (e) => { if (e.target.closest(".rt-see")) $("#bykind").open = !$("#bykind").open; });
  $("#bykind").addEventListener("toggle", suite);
  $("#bykind").addEventListener("click", (e) => {
    const b = e.target.closest(".rt-row"); if (!b) return;
    pick(b.dataset.a);
    $("#st2").scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
  });

  picks();
  lane();
  suite();
  cover();
  window.RT = { S, pick, setGuards, score, D };
})();
