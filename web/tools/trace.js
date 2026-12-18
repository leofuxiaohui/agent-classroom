// The trace simulator (/tools/trace, workshop/trace_sim.py): one Penny turn's trace, replayed as it happened. A clock
// runs from 0 to the turn's end; each span's row shows when the clock reaches its start and its bar grows until its
// end, so a 3 s tool timeout takes 3 s to watch. The same spans show as a tree and as OpenTelemetry, a click on any
// opens its card, and under it one card compares two runs: how much longer and dearer, where the time went, and why.
// The samples are real runs recorded once (trace_samples.json, scripts/record_trace_samples.py); a typed message runs
// Penny live (POST /api/tools/trace/run) and comes back as the same shape, so both draw the same way. A trace someone
// pastes is read in the browser by trace_paste.js into that shape too (run.pasted), and nothing of it leaves the page.
// Its spans can nest (depth) and leave time no span covers: that gap is drawn, timed and named, never hidden.
(() => {
  const $ = (id) => document.getElementById(id);
  const main = $("ts");
  if (!main) return;
  const META = JSON.parse(main.dataset.meta);
  const SAMPLES = META.samples;
  const RATE = META.cost_per_1000 / META.tokens_per_chat;  // dollars per token, for 1,000 runs
  const less = matchMedia("(prefers-reduced-motion: reduce)");
  const narrow = matchMedia("(max-width: 900px)");
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const num = (n) => Number(n || 0).toLocaleString("en-US");
  const sum = (xs) => xs.reduce((a, b) => a + b, 0);
  const fmt = (ms) => (ms < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(2)} s`);
  const wait = (ms) => `${(ms / 1000).toFixed(1)} s`;
  const money = (x) => (x < 0.005 ? "under $0.01" : `$${x.toFixed(2)}`);
  const pct = (ms, max) => Math.max(0, Math.min(100, (ms / max) * 100)).toFixed(2);

  const runs = {};        // key → run: the samples, then "live1", "live2", ... for typed messages, "paste1", ... for pasted traces
  const seen = [];        // keys in the order shown, for Compare with
  let cur = "", other = "", fixedFrom = "", liveN = 0, pasteN = 0, pasted = { text: "", key: "" }, busy = false, left = null;
  let t = 0, total = 1, max = 1, playing = false, speed = 1, last = 0, open = -1, tab = "sum", view = "wf", done = false, autoplayed = false;
  let rows = [], bands = [], bandGaps = [], treeEls = [], jsonEls = [], shownAs = [], lastEnded = -2;
  const PENNY_HEAD = $("chHead").innerHTML, PENNY_HINT = $("otelHint").textContent;
  const OWN_HINT = "Your spans as this page read them: times in ms from the turn's start, each with its parent. Copy as JSON and paste it back, and it draws the same.";

  // ---- what each span is, in words ----------------------------------------------------------------------------
  const isErr = (s) => s.kind === "error" || ((s.kind === "tool" || s.kind === "step") && s.error === true);
  const who = (s) => (isErr(s) ? ["e", "error"] : s.kind === "llm" ? ["m", "model"] : ["c", s.kind === "step" ? "step" : "code"]);
  const callNo = (s) => (s.call != null ? String(s.call) : (s.name.match(/\d+/) || [""])[0]);
  const own = (s) => s.depth != null;  // a span of someone else's agent, pasted: no Penny words for it
  const verdict = (v) => ({ approved: "approved", needs_person: "needs a person", refused: "refused" })[v] || String(v || "").replace(/_/g, " ");
  function name(s) {
    if (s.kind === "llm") return `model call ${callNo(s)}`;
    if (s.kind === "context") return "context";
    if (s.kind === "error") return "model call failed";
    return s.name;
  }
  function small(s) {
    if (s.kind === "context") return `prompt of ${num(s.system_prompt_chars)} characters, ${(s.tools_offered || []).length} tools`;
    if (s.kind === "llm") return own(s) && !s.input_tokens && !s.output_tokens ? s.model || s.label || "model" : `${num(s.input_tokens)} tokens in · ${num(s.output_tokens)} out`;
    if (s.kind === "tool") return isErr(s) ? "tool · error" : `tool${s.summary ? ` · ${s.summary}` : ""}`;
    if (s.kind === "guardrail") return `guardrail · ${s.amount != null ? `$${s.amount}: ` : ""}${verdict(s.verdict) || "checked"}`;
    if (s.kind === "step") return `${s.span_kind || "span"}${isErr(s) ? " · error" : ""}`;
    return "";
  }
  function lane(s) {
    if (s.kind === "llm") return own(s) ? (s.finish_reason ? `finish: ${s.finish_reason}` : "") : (s.tool_requests || []).length ? `asks for ${s.tool_requests.map((c) => c.name).join(", ")}` : "answers";
    if (s.kind === "tool" || s.kind === "step") return isErr(s) ? `error: ${(s.summary || "no answer").split(":")[0]}` : s.summary || "";  // the card has the whole error
    if (s.kind === "guardrail") return verdict(s.verdict);
    if (s.kind === "context") return `${num(s.system_prompt_chars)}-character prompt`;
    return "";
  }
  function nowOwn(s, running) {  // the same moments for a pasted span, in words that fit any agent
    if (s.kind === "llm") {
      const tk = s.input_tokens || s.output_tokens ? `: it reads ${num(s.input_tokens)} tokens and writes ${num(s.output_tokens)}` : "";
      return `Model call ${callNo(s)}${s.model ? ` to ${s.model}` : ""}${tk}.`;
    }
    if (isErr(s) && s.kind !== "error") return running ? `${s.name} is running…` : `${s.name} failed: ${s.summary || "an error"}.`;
    if (s.kind === "tool") return `The tool ${s.name} runs in your agent's code.`;
    if (s.kind === "step") return `${s.name} runs${s.span_kind ? ` (${s.span_kind})` : ""}.`;
    if (s.kind === "guardrail") return `The ${s.name} guardrail checks it: ${verdict(s.verdict)}.`;
    if (s.kind === "context") return "The code builds the prompt.";
    return `The model call failed${s.error && s.error !== "the model call failed" ? `: ${s.error}` : ""}.`;
  }
  // Time inside a pasted run that no span covers, past a few ms: [from, to] pairs, each one a wait the trace doesn't name.
  function gapsOf(r) {
    if (!r.pasted) return [];
    if (r.gaps) return r.gaps;
    const iv = r.spans.map((s) => [s.start_ms, s.start_ms + s.ms]).sort((x, y) => x[0] - y[0]), out = [], end = endOf(r);
    let at = 0;
    for (const [a, b] of iv) { if (a - at > Math.max(30, end * 0.01)) out.push([at, a]); at = Math.max(at, b); }
    if (end - at > Math.max(30, end * 0.01)) out.push([at, end]);
    return (r.gaps = out);
  }
  function nowText(s, running) {
    if (own(s)) return nowOwn(s, running);
    if (s.kind === "context") return "Penny's code builds the prompt: her instructions, the chat so far and the tools she may ask for.";
    if (s.kind === "llm") {
      const asks = (s.tool_requests || []).map((c) => c.name).join(" and ");
      return `Model call ${callNo(s)}: the model reads ${num(s.input_tokens)} tokens and ${asks ? `asks for ${asks}` : "writes the answer"}.`;
    }
    if (s.kind === "tool" && isErr(s)) return running ? `${s.name} is waiting on the system behind it…` : `${s.name} gave up and sent the model an error.`;
    if (s.kind === "tool") return `${s.name} runs in Penny's code${s.summary ? `: ${s.summary}` : ""}.`;
    if (s.kind === "guardrail") return `The ${s.name} guardrail checks it in code: ${verdict(s.verdict)}.`;
    return "The model call failed.";
  }
  function stats(r) {
    const llm = r.spans.filter((s) => s.kind === "llm"), end = endOf(r);
    let model = sum(llm.map((s) => s.ms)), failed = sum(r.spans.filter(isErr).map((s) => s.ms)), code = Math.max(0, end - model - failed), gap = 0;
    if (r.pasted) {
      // A pasted run's spans can overlap (a parent and its children), so each moment counts once, as the most telling span
      // over it: a failure, then a model call, then any other span, then nothing at all (a gap).
      const cuts = [...new Set([0, end, ...r.spans.flatMap((s) => [s.start_ms, s.start_ms + s.ms])])].filter((x) => x <= end).sort((x, y) => x - y);
      model = failed = code = 0;
      for (let i = 0; i < cuts.length - 1; i++) {
        const a = cuts[i], b = cuts[i + 1], m = (a + b) / 2, over = r.spans.filter((s) => s.start_ms <= m && m < s.start_ms + s.ms);
        if (over.some(isErr)) failed += b - a; else if (over.some((s) => s.kind === "llm")) model += b - a; else if (over.length) code += b - a; else gap += b - a;
      }
    }
    const tokens = (r.input_tokens || 0) + (r.output_tokens || 0);
    return { calls: llm.length, tools: r.spans.filter((s) => s.kind === "tool").length, steps: r.spans.filter((s) => s.kind === "step").length,
      errors: r.spans.filter(isErr).length, model, failed, code, gap, end, tokens, cost: tokens * RATE, llm };
  }
  const endOf = (r) => Math.max(r.duration_ms || 0, ...r.spans.map((s) => s.start_ms + s.ms), 1);
  const short = (m) => (m.length > 40 ? `${m.slice(0, 39)}…` : m);
  function label(key) {
    const s = SAMPLES[key], r = runs[key];
    if (s) return s.break ? `${s.message} · ${s.label}` : s.label;
    if (r.pasted) { const n = key.slice(5); return `Your trace${n !== "1" ? ` ${n}` : ""}${r.message ? `: “${short(r.message)}”` : ""}`; }
    return `Your message: “${short(r.message)}”`;
  }

  // ---- the axis and a row per span --------------------------------------------------------------------------
  function axisOf(ms) {
    const step = ms <= 2500 ? 500 : ms <= 6000 ? 1000 : 2000;
    const top = Math.max(step, Math.ceil(ms / step) * step), ticks = [];
    for (let v = 0; v <= top; v += step) ticks.push(v);
    return { top, ticks, lbl: (v) => (v === 0 ? "0 s" : step < 1000 ? (v / 1000).toFixed(1) : String(v / 1000)) };
  }
  const axisHTML = (ax) => `<div class="axis" aria-hidden="true"><span></span><span class="ticks">${ax.ticks.map((v) =>
    `<span style="--x:${pct(v, ax.top)}%">${ax.lbl(v)}</span>`).join("")}</span><span></span></div>`;
  // A break marks the span where its issue shows (SAMPLES' look: the span's name, and error for only the failed ones)
  const issue = (s) => { const k = SAMPLES[cur] && SAMPLES[cur].look; return Boolean(k) && s.name === k.span && (!k.error || isErr(s)); };
  const LOOK = `<span class="look">Look here</span>`;
  function rowHTML(s, i, top, under = "") {
    const [cls, tag] = who(s), a = pct(s.start_ms, top), w = pct(s.ms, top), em = lane(s), bad = issue(s);
    const attrs = ` data-i="${i}" tabindex="0" role="button" aria-label="${esc(name(s))}, ${fmt(s.ms)}${bad ? ", look here" : ""}: open its span"`;
    return `<div class="row${bad ? " issue" : ""}"${attrs}><span class="nm"><span class="who ${cls}">${tag}</span>${esc(name(s))}${bad ? LOOK : ""}<small>${esc(small(s))}</small></span>` +
      `<span class="lane">${under}<i class="${cls}" style="--a:${a}%;--w:${w}%"></i>${em ? `<em class="${a > 100 - a - w ? "l" : ""}" style="--a:${a}%;--w:${w}%">${esc(em)}</em>` : ""}</span>` +
      `<span class="ms">${fmt(s.ms)}</span></div>`;
  }

  // ---- show a run ---------------------------------------------------------------------------------------------
  function show(key, opts = {}) {
    stop();
    cur = key;
    const r = runs[key];
    if (!opts.fix) fixedFrom = "";
    if (seen.includes(key)) seen.splice(seen.indexOf(key), 1);
    seen.push(key);
    for (const c of document.querySelectorAll(".chip[data-k]")) c.setAttribute("aria-pressed", String(c.dataset.k === key));
    total = endOf(r);
    const ax = axisOf(total);
    max = ax.top;
    const st = stats(r);
    $("trTitle").innerHTML = `${r.pasted ? "Your trace" : "The trace"} <small>${fmt(st.end)} · ${st.calls} model call${st.calls === 1 ? "" : "s"} · ` +
      `${st.tools} tool${st.tools === 1 ? "" : "s"}${st.steps ? ` · ${st.steps} other span${st.steps === 1 ? "" : "s"}` : ""}</small>`;
    const hd = $("chHead");
    if (hd.dataset.k !== String(Boolean(r.pasted))) {
      hd.dataset.k = String(Boolean(r.pasted));
      hd.innerHTML = r.pasted ? `<span class="own-ic" aria-hidden="true">{ }</span><div><b>Your trace</b><small>pasted here and drawn in your browser; nothing is sent anywhere</small></div>` : PENNY_HEAD;
    }
    $("otelHint").textContent = r.pasted ? OWN_HINT : PENNY_HINT;
    const wf = $("wf");
    // a gap is one band down the lanes on a laptop, and a piece in each lane on a phone (where names sit over the lanes);
    // both read their width from the waterfall's --gw<k>, so draw() sets one number per gap. The 8 widest are drawn.
    bandGaps = gapsOf(r).slice().sort((x, y) => (y[1] - y[0]) - (x[1] - x[0])).slice(0, 8).sort((x, y) => x[0] - y[0]);
    bandGaps.forEach((g, k) => wf.style.setProperty(`--gw${k}`, "0"));
    const pieces = bandGaps.map(([a], k) => `<b class="gp" aria-hidden="true" style="--g0:${(a / max).toFixed(4)};--gw:var(--gw${k})"></b>`).join("");
    $("gapHint").hidden = !bandGaps.length;
    wf.className = "wf live";
    wf.innerHTML = axisHTML(ax) + `<div class="head" id="head" aria-hidden="true"></div>` +
      bandGaps.map(([a], k) => `<div class="gapband" aria-hidden="true" style="--g0:${(a / max).toFixed(4)};--gw:var(--gw${k})"><span>nothing traced</span></div>`).join("") +
      r.spans.map((s, i) => rowHTML(s, i, max, pieces)).join("");
    rows = [...wf.querySelectorAll(".row")].map((row) => ({ row, bar: row.querySelector(".lane i"), em: row.querySelector(".lane em"), ms: row.querySelector(".ms") }));
    bands = [...wf.querySelectorAll(".gapband")];
    buildTree(r);
    buildJson(r);
    open = -1;
    $("detail").hidden = true;
    other = pickOther(key);
    compare();
    done = false;
    t = less.matches ? total : 0;  // less motion: every run opens already drawn; ▶ replays it on request
    if (t >= total) done = true;
    draw();
    if (opts.play && !less.matches) play();
  }
  function pickOther(key) {
    const s = SAMPLES[key];
    if (s && s.pair) return s.pair;
    if (fixedFrom && SAMPLES[fixedFrom] && SAMPLES[fixedFrom].pair === key) return fixedFrom;  // after Fix it: the run it fixed
    const brk = Object.keys(SAMPLES).find((b) => SAMPLES[b].pair === key);
    if (brk) return brk;
    const prev = seen.filter((k) => k !== key).pop();
    return prev || (key === "kettle" ? "fail" : "kettle");
  }

  // ---- the clock ----------------------------------------------------------------------------------------------
  function play() {
    if (t >= total) { t = 0; done = false; }
    playing = true;
    last = performance.now();
    setPlay();
    requestAnimationFrame(tick);
  }
  function stop() { playing = false; setPlay(); }
  function tick(now) {
    if (!playing) return;
    t = Math.min(total, t + (now - last) * speed);
    last = now;
    draw();  // the last frame still counts as playing, so the views can mark the turn's end as it happens
    if (t >= total) { playing = false; done = true; setPlay(); }
    if (playing) requestAnimationFrame(tick);
  }
  function setPlay() {
    const b = $("tPlay");
    const end = t >= total;
    b.textContent = playing ? "❚❚" : end ? "↻" : "▶";
    b.setAttribute("aria-label", playing ? "Pause" : end ? "Play it again" : "Play");
  }
  function seek(ms) { stop(); t = Math.max(0, Math.min(total, ms)); if (t >= total) done = true; draw(); }

  function draw() {
    const r = runs[cur];
    if (!r) return;
    const wf = $("wf"), head = $("head");
    wf.style.setProperty("--p", (t / max).toFixed(4));
    if (head) { head.style.setProperty("--p", (t / max).toFixed(4)); head.dataset.t = fmt(t); }
    let at = null, running = false, deep = 0;
    r.spans.forEach((s, i) => {
      const x = rows[i], started = t >= s.start_ms, on = started && t < s.start_ms + s.ms;
      const shown = Math.max(0, Math.min(s.ms, t - s.start_ms));
      x.row.classList.toggle("wait", !started);
      x.bar.style.setProperty("--w", `${pct(shown, max)}%`);
      x.bar.classList.toggle("grow", on);
      if (x.em) { x.em.style.setProperty("--w", `${pct(shown, max)}%`); x.em.hidden = on; }
      x.ms.textContent = !started ? "" : on ? fmt(shown) : fmt(s.ms);
      // the words follow the span that's running (the deepest, when they nest), else the one that started last
      if (on && (s.depth || 1) >= deep) { at = s; running = true; deep = s.depth || 1; } else if (started && !running) at = s;
      follow(i + 1, !started ? "wait" : on ? "run" : "end", x.ms.textContent, r.otel && r.otel[i + 1]);
    });
    const gaps = gapsOf(r), inGap = !running && gaps.find(([a, b]) => t > a && t < b);
    bandGaps.forEach(([a, b], k) => {
      wf.style.setProperty(`--gw${k}`, (Math.max(0, Math.min(t, b) - a) / max).toFixed(4));
      if (bands[k]) bands[k].classList.toggle("full", t >= b);
    });
    const begun = t > 0 || playing;
    follow(0, !begun ? "wait" : t < total ? "run" : "end", begun ? fmt(t) : "", r.otel && r.otel[0]);
    if (view === "otel" && (playing || t >= total)) scrollJson(r);
    $("clock").innerHTML = `${(t / 1000).toFixed(2)} s <small>/ ${(total / 1000).toFixed(2)} s</small>`;
    $("scrub").value = String(Math.round((t / total) * 1000));
    const end = t >= total;
    if (end) done = true;
    chat(r, end);
    const now = $("now"), st = stats(r);
    if (end) {
      now.className = st.errors ? "now e" : "now c";
      // the header already counts the time, the calls and the tools, so the end line says what failed and what it costs
      now.textContent = `Done${st.errors ? `, and ${st.errors} step${st.errors === 1 ? "" : "s"} failed` : ""}.` +
        (!r.pasted && st.tokens ? ` 1,000 runs like this cost ${money(st.cost)}.` : "");
    } else if (!at || (t === 0 && !playing)) {
      now.className = "now";
      now.textContent = r.pasted ? `Your trace${r.message ? `: “${r.message}”` : ""}. Press ▶ to watch it play as it happened.` : `Riley asks: “${r.message}” Press ▶ to watch Penny's turn.`;
    } else if (inGap) {
      now.className = "now g";
      now.textContent = `Nothing in your trace is running here: ${fmt(inGap[1] - inGap[0])} with no span. Your agent was waiting on something it doesn't trace, such as a retry's back-off.`;
    } else {
      now.className = `now ${who(at)[0]}`;
      now.textContent = nowText(at, running);
    }
    callout(r);
    if (open >= 0 && $("dNext")) { $("dNext").disabled = stepFrom(open, 1) < 0; $("dPrev").disabled = stepFrom(open, -1) < 0; }  // › wakes as the clock reaches the next span
    setPlay();
  }

  // The tree and the OpenTelemetry view follow the clock too. A tree row shows when its span starts, its time counts
  // while it runs, and its status (OK or ERROR) comes when it ends. An OpenTelemetry span is one line until it ends,
  // since its record holds its end time and status; then the whole record drops in. j is 0 for the root (the turn).
  function follow(j, state, time, span) {
    const li = treeEls[j], sp = jsonEls[j];
    if (li) li.querySelector(".t").textContent = time;
    if (shownAs[j] === state) return;
    const was = shownAs[j];
    shownAs[j] = state;
    const bad = span && span.status === "ERROR";
    for (const el of [li, sp]) if (el) for (const c of ["wait", "run", "end"]) el.classList.toggle(c, c === state);
    if (li) {
      const st = li.querySelector(".st");
      st.className = `st${state === "run" ? " run" : state === "end" ? (bad ? " bad" : " ok") : ""}`;
      st.textContent = state === "run" ? "running" : state === "end" ? (bad ? "ERROR" : "OK") : "";
    }
    if (sp) {
      sp.querySelector(".badge").textContent = state === "wait" ? "waiting" : j === 0 ? "open until the turn ends" : "running · written when it ends";
      sp.classList.toggle("fresh", state === "end" && was === "run" && view === "otel" && playing && !less.matches);
    }
  }
  function scrollJson(r) {  // keep the span that ended last in view; never scrolls the page itself
    const ended = r.spans.reduce((k, s, i) => (t >= s.start_ms + s.ms ? i : k), -1), j = t >= total ? 0 : ended + 1;
    if (j === lastEnded) return;
    lastEnded = j;
    const box = $("json").parentElement, el = jsonEls[j];
    if (el) box.scrollTop = j === 0 ? 0 : Math.max(0, el.offsetTop - 8);  // the root sits under the opening bracket
  }

  // ---- the chat and the break's callout ---------------------------------------------------------------------
  const md = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/\n/g, "<br>");
  function chat(r, end) {
    const msgs = $("msgs");
    const want = end ? "a" : t > 0 || playing ? "d" : "q";
    if (msgs.dataset.k === cur + want) return;
    msgs.dataset.k = cur + want;
    const tr = narrow.matches && $("trace"), y = tr && tr.getBoundingClientRect().top;
    const none = (what) => `<span class="none">No ${what} in this trace</span>`;
    msgs.innerHTML = `<p class="me">${r.message ? esc(r.message) : none("user message")}</p>` +
      (want === "a" ? `<div class="pen">${r.answer ? md(r.answer) : none("answer")}${extras(r.reply)}</div>` : want === "d" ?
        `<p class="pen typing" aria-label="${r.pasted ? "Your agent is working" : "Penny is typing"}"><i></i><i></i><i></i></p>` : "");
    // on a phone the chat sits over the trace: as Penny types, then answers, the trace you're watching stays put
    if (tr && y < innerHeight && y > -tr.offsetHeight) { const d = tr.getBoundingClientRect().top - y; if (d) scrollBy(0, d); }
  }
  // What the store's chat draws under her answer, as the server rebuilt it from the trace (trace_sim.reply): the
  // sources, product cards and buttons, so "I've put a button here" has one. Only this site's own pages, in a new tab,
  // so the run you're watching stays. A page the store's chat opens by itself is a button here, with a note.
  const site = (u) => typeof u === "string" && /^\/(?!\/)/.test(u);
  const go = (u) => `href="${esc(u)}" target="_blank" rel="noopener"`;
  function extras(x) {
    if (!x) return "";
    const prods = (x.products || []).filter((p) => site(p.url));
    const links = (x.links || []).filter((l) => site(l.url) && !prods.some((p) => p.url === l.url));
    const srcs = (x.sources || []).filter((s) => site(s.url));
    let out = "";
    if (srcs.length) out += `<div class="x-src"><small>Sources</small>${srcs.map((s) => `<a ${go(s.url)}>${esc(s.title)}</a>`).join("")}</div>`;
    if (prods.length) out += `<div class="x-prods">${prods.map((p) => `<a class="x-prod" ${go(p.url)}>` +
      `${p.image ? `<img src="${esc(p.image)}" alt="" width="56" height="56" loading="lazy">` : "<i></i>"}` +
      `<span><b>${esc(p.title)}</b><small><em>$${Number(p.price).toFixed(2)}</em> · ${esc(p.stock || "")}</small></span></a>`).join("")}</div>`;
    if (links.length) out += `<div class="x-links">${links.map((l) => `<a class="x-link" ${go(l.url)}>Open ${esc(l.title)} →</a>`).join("")}</div>`;
    if (x.opens && links.some((l) => l.url === x.opens)) out += `<small class="x-opens">In the store, the chat opens this page by itself.</small>`;
    return out;
  }
  function fill(text, r, p) {
    const a = stats(r), b = p ? stats(p) : a;
    return text.replace(/\{ms\}/g, wait(a.end)).replace(/\{calls\}/g, a.calls).replace(/\{tokens\}/g, num(a.tokens))
      .replace(/\{pair_ms\}/g, wait(b.end)).replace(/\{pair_calls\}/g, b.calls).replace(/\{pair_tokens\}/g, num(b.tokens));
  }
  function callout(r) {
    const box = $("callout"), s = SAMPLES[cur], k = `${cur}|${fixedFrom}|${done}`;
    if (box.dataset.k === k) return;
    box.dataset.k = k;
    if (s && s.break && done) {
      box.className = "callout";
      box.innerHTML = `<b class="ct"><span class="brk-tag">Broken on purpose</span> ${esc(s.title)}</b><p>${esc(fill(s.why, r, runs[s.pair]))}</p>` +
        `<button class="btn small" type="button" id="fixIt">${esc(s.fix)}</button>`;
      box.hidden = false;
      $("fixIt").onclick = () => { fixedFrom = cur; show(s.pair, { play: true, fix: true }); };
    } else if (fixedFrom && done) {
      const f = SAMPLES[fixedFrom];
      box.className = "callout fixed";
      box.innerHTML = `<b class="ct">${esc(f.fixed_title)}</b><p>${esc(fill(f.fixed, r, runs[fixedFrom]))}</p>`;
      box.hidden = false;
    } else box.hidden = true;
  }
  const placeCallout = () => (narrow.matches ? $("now") : $("msgs")).after($("callout"));

  // ---- a span's card ------------------------------------------------------------------------------------------
  function pretty(text) {
    try { return JSON.stringify(JSON.parse(text), null, 2); } catch { return text; }
  }
  function openSpan(i, focus, again) {
    const r = runs[cur], s = r.spans[i], box = $("detail");
    open = i;
    for (const x of rows) x.row.classList.toggle("open", x.row.dataset.i === String(i));
    for (const el of document.querySelectorAll("#tree li[data-i], #json .sp[data-i]")) el.classList.toggle("open", el.dataset.i === String(i));
    const mineRun = !r.pasted, o = own(s);
    const [cls] = who(s), tag = isErr(s) ? (o ? "failed" : "failed in your code") : s.kind === "llm" ? "the model" : s.kind === "step" ? "a span of its own" : "runs in your code";
    // three ways to read one span: what it means, what the model was sent (a model call of Penny's), and the record itself
    const sent = typeof sentTo === "function" ? sentTo(r, i) : null, otel = r.otel && r.otel[i + 1];
    const tabs = [["sum", "Summary"], ...(sent ? [["sent", `Messages sent · ${sent.messages}`]] : []), ...(otel ? [["raw", "Raw span"]] : [])];
    if (!tabs.some(([k]) => k === tab)) tab = "sum";
    let meta = fmt(s.ms), body = "", why = "", more = "";
    if (tab === "sent") {
      body = `<div class="wide">${sentHTML(sent)}</div>`;
      why = sent.prev ? "The model remembers nothing between calls. Penny's code sends the whole chat every time, which is why each call reads more tokens."
        : "The model knows only what it's sent. Every call after this one gets all of it again, plus what's new.";
    } else if (tab === "raw") {
      body = `<div class="wide"><h4>This span, as OpenTelemetry writes it</h4><div class="json raw"><pre>${hl(JSON.stringify(otel, null, 2))}</pre></div>` +
        `<div class="more"><button type="button" class="btn small ghost" id="dCopySpan">Copy span</button><span class="note" aria-live="polite"></span></div></div>`;
    } else if (s.kind === "llm") {
      const tk = s.input_tokens + s.output_tokens, cost = tk * RATE;
      meta = `${fmt(s.ms)}${s.model ? ` · ${esc(s.model)}` : ""}${!o ? ` · ${money(cost)} per 1,000 runs` : tk ? ` · ${money(cost)} per 1,000 runs at gpt-6-luna's price` : ""}`;
      const asks = (s.tool_requests || []).map((c) => `${c.name}\n${/^\s*(\{\s*\})?\s*$/.test(c.arguments || "") ? "(no arguments)" : pretty(c.arguments)}`).join("\n\n");
      const wrote = (text) => (text ? `<div class="reply">${md(text)}</div>` : `<pre>(${o ? "not in this trace" : "nothing"})</pre>`);
      body = o
        ? `<div><h4>Sent to the model</h4><pre>${tk ? `${num(s.input_tokens)} tokens` : "No token count in this trace"}</pre>` +
          `<h4>Sent back</h4><pre>${tk ? `${num(s.output_tokens)} tokens` : "—"}${s.finish_reason ? ` · finish: ${esc(s.finish_reason)}` : ""}</pre></div>` +
          `<div><h4>What it wrote</h4>${wrote(s.text)}</div>`
        : `<div><h4>Sent to the model</h4><pre>${num(s.input_tokens)} tokens: the prompt, the chat so far and every tool result</pre>` +
          (sent ? `<button type="button" class="go" data-tab="sent">See the ${sent.messages} messages ›</button>` : "") +
          `<h4>Sent back</h4><pre>${num(s.output_tokens)} tokens · finish: ${esc(s.finish_reason)}</pre></div>` +
          `<div><h4>${asks ? "Asks for a tool" : "What it wrote"}</h4>${asks ? `<pre>${esc(asks)}</pre>` : wrote(s.text)}</div>`;
      why = o ? "A model call's span holds what it was sent and what it sent back, counted in tokens. The tokens are what you pay for, and the calls are often most of the wait."
        : "Its span holds what the model was sent and what it sent back, counted in tokens. The tokens are what you pay for.";
    } else if (s.kind === "tool") {
      const mine = mineRun && /^list_my_|_my_/.test(s.name) && (s.arguments === "{}" || s.arguments === "");
      meta = `tool · ${fmt(s.ms)}${s.step ? ` · asked for by model call ${s.step}` : ""}`;
      // the whole result is kept: its top shows, and one press shows the rest
      const res = pretty(s.result), lines = res ? res.split("\n").length : 0, long = lines > CUT;
      body = `<div><h4>Arguments</h4><pre>${esc(pretty(s.arguments) || "(not in this trace)")}</pre>${mine ? "<h4>Who for</h4><pre>Riley, who's signed in. The code knows; the model didn't type it.</pre>" : ""}</div>` +
        `<div>${o && isErr(s) ? `<h4>Error</h4><pre>${esc(s.summary)}</pre>` : ""}<h4>Result, sent back to the model</h4><pre id="dRes"${long ? ' class="cut"' : ""}>${esc(res || "(not in this trace)")}</pre>` +
        (res ? `<div class="more">${long ? `<button type="button" class="btn small ghost" id="dAll" aria-expanded="false" aria-controls="dRes">Show all ${lines} lines ▾</button>` : ""}` +
          `<button type="button" class="btn small ghost" id="dCopy">Copy</button><span class="note" aria-live="polite"></span></div>` : "") + "</div>";
      why = o ? (isErr(s) ? "The tool failed, and its span says why. Look at what came after it: a retry, another model call, or a gap where your agent waited and wrote no span."
        : "A tool span shows what the model asked for and what came back, so you can see what it knew before it wrote a word.")
        : isErr(s) ? `The tool's code ran, but the system behind it didn't answer in time, so it sent the model an error. The model read it and asked again: another model call, and a longer wait for ${mineRun ? "Riley" : "the customer"}.`
        : "This ran in Penny's code, the same way every time. A tool span shows what the model asked for and what it got back, so you can see what it knew before it wrote a word.";
    } else if (s.kind === "step") {
      meta = `${esc(s.span_kind || "span")} · ${fmt(s.ms)}`;
      body = `<div><h4>Attributes</h4><pre>${esc((s.attrs || []).map(([k, v]) => `${k}: ${v}`).join("\n") || "(none)")}</pre></div>` +
        `<div><h4>Status</h4><pre>${isErr(s) ? `<span class="verdict">ERROR</span>\n${esc(s.summary)}` : "OK"}</pre></div>`;
      why = "A span your agent wrote for a step of its own, around other spans or beside them. It holds whatever your code put on it.";
    } else if (s.kind === "guardrail") {
      meta = `guardrail · ${fmt(s.ms)}`;
      const checked = Object.entries(s).filter(([k]) => !["kind", "name", "start_ms", "ms", "verdict", "reason", "depth", "parent_i", "span_kind", "error"].includes(k)).map(([k, v]) => `${k}: ${v}`).join("\n");
      body = `<div><h4>Checked</h4><pre>${esc(checked || "—")}</pre></div><div><h4>Verdict</h4><pre><span class="verdict">${esc(verdict(s.verdict))}</span>\n${esc(s.reason || "")}</pre></div>`;
      why = "A guardrail is code that checks an action before it runs. The model asked; the code decided, and it decides the same way every time.";
    } else if (s.kind === "context") {
      body = `<div><h4>The prompt</h4><pre>${num(s.system_prompt_chars)} characters of instructions\n${num(s.history_messages)} earlier messages</pre></div>` +
        `<div><h4>Tools offered</h4><pre>${esc((s.tools_offered || []).join("\n"))}</pre></div>`;
      why = "Before the first model call, Penny's code puts the prompt together. Every call after sends it again, with what's new, which is why each call reads more tokens.";
    } else {
      body = `<div><h4>Error</h4><pre>${esc(s.error)}</pre></div><div></div>`;
    }
    // where it came from: the code that wrote this span on GitHub, or for a sample's raw record, the file it's kept in
    const code = META.code || {}, from = mineRun ? codeFor(s, code) : [];
    if (tab === "raw" && SAMPLES[cur] && code.samples) more = `<p class="src">${ghMark(code)}<span class="links">${codeLink(code, [code.samples, null, "all six sample traces"])}</span></p>`;
    else if (from.length) more = `<p class="src">${ghMark(code)}<span class="links">${from.map((x) => codeLink(code, x)).join("")}</span></p>`;
    const n = r.spans.length, back = stepFrom(i, -1), on = stepFrom(i, 1);
    box.innerHTML = `<div class="dh"><span class="who ${cls}">${tag}</span><b>${esc(name(s))}</b><span>${meta}</span>` +
      `<span class="step"><button type="button" id="dPrev" aria-label="The span before"${back < 0 ? " disabled" : ""}>‹</button>` +
      `<span>${i + 1} of ${n}</span><button type="button" id="dNext" aria-label="The span after"${on < 0 ? " disabled" : ""}>›</button></span>` +
      `<button type="button" class="x" id="dClose">✕ Close</button></div>` +
      `<div class="dtabs" role="tablist" aria-label="This span">${tabs.map(([k, label]) =>
        `<button type="button" role="tab" id="dt-${k}" data-tab="${k}" aria-selected="${k === tab}" aria-controls="dBody" tabindex="${k === tab ? 0 : -1}">${label}</button>`).join("")}</div>` +
      `<div class="db" id="dBody" role="tabpanel" aria-labelledby="dt-${tab}">${body}${why ? `<p class="why">${why}</p>` : ""}${more}</div>`;
    box.hidden = false;
    $("dClose").onclick = closeSpan;
    $("dPrev").onclick = () => stepSpan(-1);
    $("dNext").onclick = () => stepSpan(1);
    for (const b of box.querySelectorAll("[data-tab]")) b.onclick = () => { tab = b.dataset.tab; openSpan(open, false, `dt-${tab}`); };
    for (const b of box.querySelectorAll("[data-go]")) b.onclick = () => { tab = "sum"; openSpan(Number(b.dataset.go), false, "dClose"); };
    const tl = box.querySelector(".dtabs");
    tl.onkeydown = (e) => {
      const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (!d) return;
      e.preventDefault();
      const ks = tabs.map(([k]) => k);
      tab = ks[(ks.indexOf(tab) + d + ks.length) % ks.length];
      openSpan(open, false, `dt-${tab}`);
    };
    const all = $("dAll");
    if (all) all.onclick = () => {
      const pre = $("dRes"), was = pre.classList.toggle("cut");
      all.setAttribute("aria-expanded", String(!was));
      all.textContent = was ? all.dataset.more : "Show less ▴";
    };
    if (all) all.dataset.more = all.textContent;
    copyBtn($("dCopy"), () => pretty(s.result));
    copyBtn($("dCopySpan"), () => JSON.stringify(otel, null, 2));
    if (again) { const el = $(again); (el && !el.disabled ? el : $("dClose")).focus(); }
    if (focus) box.scrollIntoView({ block: "nearest", behavior: less.matches ? "auto" : "smooth" });
  }
  const CUT = 10;  // a tool's result past this many lines shows its top, then Show all
  function copyBtn(b, text) {
    if (!b) return;
    const say = b.parentElement.querySelector(".note");
    b.onclick = async () => {
      try { await navigator.clipboard.writeText(text()); say.textContent = "Copied."; }
      catch { say.textContent = "Your browser didn't allow it; select the text instead."; }
    };
  }
  // ‹ and › walk the spans in order, past none the clock hasn't reached yet (they aren't drawn)
  function stepFrom(i, d) {
    const r = runs[cur];
    for (let k = i + d; k >= 0 && k < r.spans.length; k += d) if (t >= r.spans[k].start_ms) return k;
    return -1;
  }
  function stepSpan(d) {
    const k = stepFrom(open, d);
    if (k >= 0) openSpan(k, false, d < 0 ? "dPrev" : "dNext");
  }
  function codeFor(s, code) {
    if (s.kind === "llm") return code.llm || [];
    if (s.kind === "error") return code.error || [];
    if (s.kind === "context") return code.context || [];
    if (s.kind === "tool") return [(code.tools || {})[s.name], code.run_tool].filter(Boolean);
    if (s.kind === "guardrail") return (code.guardrails || {})[s.name] || [];
    return [];
  }
  // The GitHub mark alone, no words beside it (the owner, 2026-12-17); a screen reader hears GitHub
  const ghMark = (code) => `<b class="gh" role="img" aria-label="GitHub" title="On GitHub: the agent's code, in the public repo">${code.mark || ""}</b>`;
  const codeLink = (code, [path, line, words]) => `<a href="${esc(code.blob + path + (line ? `#L${line}` : ""))}" target="_blank" rel="noopener">` +
    `<code>${esc(path)}${line ? `:${line}` : ""}</code>${words ? ` · ${esc(words)}` : ""} ↗</a>`;
  // What a model call was sent, message by message (sentTo in trace_sent.js), with what's new since the call before
  function sentHTML(m) {
    const code = META.code || {}, first = !m.prev;
    const chip = (x) => (first ? "" : x.isNew ? `<span class="t">new</span>` : `<span class="t">sent again</span>`);
    const nums = (x) => (x.count > 1 ? `${x.n}–${x.n + x.count - 1}` : String(x.n));
    const short = (text, k = 90) => { let c = text; try { c = JSON.stringify(JSON.parse(text)); } catch {} return c.length > k ? `${c.slice(0, k)}…` : c; };
    const li = (x) => {
      let role = x.role, what = "";
      if (x.role === "system") {
        what = `Penny's prompt, ${num(x.chars)} characters, sent with the ${x.tools} tools she may ask for` +
          (x.added ? `. Longer by ${num(x.added)} since the call before: ${x.skills.length ? `the ${esc(x.skills.join(", "))} skill` : "a skill"}` : "") +
          (code.prompt ? ` · ${codeLink(code, [code.prompt[0], null, ""])}` : "");
      } else if (x.role === "history") {
        role = "earlier";
        what = `${x.count} earlier message${x.count === 1 ? "" : "s"} of this chat`;
      } else if (x.role === "user") {
        what = `<span class="q">“${esc(x.text)}”</span>`;
      } else if (x.role === "assistant") {
        const asks = x.asks.map((a) => `<code>${esc(a.name)} ${esc(short(a.arguments, 60))}</code>`).join(" ");
        what = x.by === "guardrail" ? `The orders guardrail asks for ${asks}, not the model` : `Call ${x.call} asks for ${asks}`;
      } else {
        what = `<code>${esc(short(x.result))}</code> <button type="button" class="go" data-go="${x.span}">${esc(x.name)} span ›</button>`;
      }
      return `<li${!first && x.isNew ? ' class="nw"' : ""}><span class="n">${nums(x)}</span><span class="r">${role}</span><span class="w">${what}</span>${chip(x)}</li>`;
    };
    const fresh = m.rows.filter((x) => x.isNew && x.role !== "system").map(nums), grew = m.rows[0].added;
    const list = (xs) => (xs.length > 1 ? `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}` : xs[0]);
    const all = m.messages === 2 ? "messages 1 and 2" : `messages 1 to ${m.messages}`;
    const sum = first ? `Call ${m.call} read <b>${num(m.input_tokens)}</b> tokens: ${all}, and the tools.`
      : `Call ${m.prev.call} read <b>${num(m.prev.input_tokens)}</b> tokens. Call ${m.call} read <b>${num(m.input_tokens)}</b>: the same messages` +
        `${grew ? " with a longer prompt" : ""}${fresh.length ? ` plus ${list(fresh)}` : ""}, <b>${m.input_tokens >= m.prev.input_tokens ? "+" : "−"}${num(Math.abs(m.input_tokens - m.prev.input_tokens))}</b>.`;
    return `<ol class="sent">${m.rows.map(li).join("")}</ol><p class="sum">${sum}</p>`;
  }
  function closeSpan() {
    const i = open;
    open = -1;
    $("detail").hidden = true;
    for (const el of document.querySelectorAll(".open")) el.classList.remove("open");
    const back = view === "wf" ? rows[i] && rows[i].row : document.querySelector(`#${view === "tree" ? "tree li" : "json .sp"}[data-i="${i}"]`);
    if (back && back.focus) back.focus();
  }

  // ---- the other two views ------------------------------------------------------------------------------------
  function buildTree(r) {
    const o = r.otel || [];
    // a pasted run's spans nest: each sits under its parent, and └ marks the last child of its parent
    const lastKid = (s, i) => (own(s) ? !r.spans.slice(i + 1).some((x) => x.parent_i === s.parent_i) : i === r.spans.length - 1);
    $("tree").innerHTML = `<li class="root"><b>${esc(o[0] ? o[0].name : "penny.turn")}</b><code>${esc(o[0] && o[0].kind ? o[0].kind : "AGENT")}</code><span class="st"></span><span class="t"></span></li>` +
      r.spans.map((s, i) => {
        const span = o[i + 1] || { name: `${s.kind} ${s.name}`, kind: "" };
        return `<li class="l1${issue(s) ? " issue" : ""}" data-i="${i}" data-k="${who(s)[0]}"${own(s) && s.depth > 1 ? ` style="--d:${Math.min(s.depth, 6)}"` : ""} tabindex="0" role="button">` +
          `<span class="br">${lastKid(s, i) ? "└" : "├"}</span>${esc(span.name)}<code>${esc(span.kind)}</code>${issue(s) ? LOOK : ""}<span class="st"></span><span class="t"></span></li>`;
      }).join("");
    treeEls = [...$("tree").children];
  }
  function hl(src) {  // JSON with its keys, strings and numbers marked
    let out = "", i = 0;
    for (const m of src.matchAll(/"(?:\\.|[^"\\])*"(\s*:)?|-?\d+(?:\.\d+)?|\btrue\b|\bfalse\b|\bnull\b/g)) {
      out += esc(src.slice(i, m.index));
      const tok = m[0];
      if (tok[0] === '"') out += m[1] ? `<span class="k">${esc(tok.slice(0, tok.length - m[1].length))}</span>${esc(m[1])}` : `<span class="s${tok === '"ERROR"' ? " bad" : ""}">${esc(tok)}</span>`;
      else out += `<span class="n">${tok}</span>`;
      i = m.index + tok.length;
    }
    return out + esc(src.slice(i));
  }
  function buildJson(r) {
    const o = r.otel || [];
    const block = (span, i, lastOne) => {
      const comma = lastOne ? "" : ",", text = JSON.stringify(span, null, 2).replace(/^/gm, "  ") + comma;
      const line = `  { "name": ${JSON.stringify(span.name)}, … }${comma}`;
      return `<span class="sp"${i >= 0 ? ` data-i="${i}"` : ""}><span class="ph">${hl(line)} <span class="badge"></span></span><span class="full">${hl(text)}</span></span>`;
    };
    $("json").innerHTML = `[\n${o.map((span, i) => block(span, i - 1, i === o.length - 1)).join("")}]`;
    jsonEls = [...$("json").querySelectorAll(".sp")];
    shownAs = [];
    lastEnded = -2;
    $("json").parentElement.scrollTop = 0;
  }
  function setView(v, focus) {
    view = v;
    for (const [id, key, panel] of [["vWf", "wf", "pWf"], ["vTree", "tree", "pTree"], ["vOtel", "otel", "pOtel"]]) {
      const on = key === v;
      $(id).setAttribute("aria-selected", String(on));
      $(id).tabIndex = on ? 0 : -1;
      $(panel).hidden = !on;
      if (on && focus) $(id).focus();
    }
    lastEnded = -2;
    if (runs[cur]) draw();
  }

  // ---- Compare two runs: the answer first (how much longer Riley waited, how much more it cost), then where the time
  // went on one scale, then one line on why. How the cost is counted folds away. -----------------------------------
  const nameOf = (key) => (SAMPLES[key] ? SAMPLES[key].label : label(key));
  const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
  function compare() {
    const sel = $("cmpWith");
    const keys = [...Object.keys(SAMPLES), ...Object.keys(runs).filter((k) => !SAMPLES[k])].filter((k) => k !== cur && runs[k]);
    sel.innerHTML = keys.map((k) => `<option value="${k}"${k === other ? " selected" : ""}>${esc(label(k))}</option>`).join("");
    if (!keys.includes(other)) other = keys[0] || "";
    if (!other) return;
    // b is the run on the page, a the run picked: each tile says how b compares with a, b's number first
    const a = runs[other], b = runs[cur], sa = stats(a), sb = stats(b), anyOwn = a.pasted || b.pasted;
    const sameT = Math.abs(sa.end - sb.end) < Math.max(300, 0.1 * Math.max(sa.end, sb.end));
    const noTok = !sa.tokens || !sb.tokens, sameC = Math.abs(sa.cost - sb.cost) < Math.max(0.01, 0.08 * Math.max(sa.cost, sb.cost));
    const dt = sb.end - sa.end, dc = sb.cost - sa.cost;
    const tile = (lbl, big, cls, sub) => `<div class="stat${cls ? ` ${cls}` : ""}"><small>${lbl}</small><b>${big}</b><span>${sub}</span></div>`;
    $("splitStats").innerHTML =
      tile(anyOwn ? "Time taken" : "Riley waited", sameT ? "about the same" : `${wait(Math.abs(dt))} ${dt > 0 ? "longer" : "less"}`,
        sameT ? "" : dt > 0 ? "up" : "down", `${wait(sb.end)} vs ${wait(sa.end)}`) +
      (noTok ? tile("Cost per 1,000 runs", "—", "", "no token counts to price")
        : tile("Cost per 1,000 runs", sameC ? "about the same" : `${money(Math.abs(dc))} ${dc > 0 ? "more" : "less"}`,
          sameC ? "" : dc > 0 ? "up" : "down", `${money(sb.cost)} vs ${money(sa.cost)}</span><span>${num(sb.tokens)} vs ${num(sa.tokens)} tokens`));
    $("splitWhy").innerHTML = why(a, sa, b, sb, sameT && (noTok || sameC));
    const [mk, ms] = sa.calls >= sb.calls ? [other, sa] : [cur, sb], c1 = ms.llm[0], cN = ms.llm[ms.llm.length - 1];
    const many = ms.calls > 1 && c1.input_tokens && cN.input_tokens;
    $("splitNote").textContent = `Each model call reads the whole chat so far, so a run with more calls costs more` +
      (many ? `: in “${nameOf(mk)}”, call ${callNo(c1)} read ${num(c1.input_tokens)} tokens and call ${callNo(cN)} read ${num(cN.input_tokens)}. ` : ". ") +
      `${anyOwn ? "Tools and other spans run in code" : "Tools and guardrails run in Penny's code"}, at no cost per run. ` +
      `Priced at gpt-6-luna's measured rate, about $${META.cost_per_1000.toFixed(2)} per 1,000 chats of about ${num(META.tokens_per_chat)} tokens.` +
      `${anyOwn ? " A pasted trace is priced at the same rate, whatever model it ran on, so the two compare." : ""}`;
    split(cur, b, sb, other, a, sa);
  }
  // One line from the steps: a tool that failed, what a tool sent back, a tool much slower, the model calls, a tool
  // called again and again, the tools called, a guardrail's verdict, a wait no span covers.
  function why(a, sa, b, sb, same) {
    const who = a.pasted || b.pasted ? "the agent" : "Penny";
    let told = false;
    const subj = () => (told ? (who === "Penny" ? "she" : "it") : ((told = true), who));
    const bad = (r) => new Set(r.spans.filter((s) => (s.kind === "tool" || s.kind === "step") && isErr(s)).map((s) => s.name));
    const tools = (r) => new Set(r.spans.filter((s) => s.kind === "tool").map((s) => s.name));
    const only = (x, y) => [...x].filter((n) => !y.has(n));
    const out = [], ba = bad(a), bb = bad(b), ta = tools(a), tb = tools(b), dk = sb.calls - sa.calls;
    if (only(bb, ba).length) out.push(`${esc(only(bb, ba).join(" and "))} failed`);
    if (only(ba, bb).length) out.push(`${esc(only(ba, bb).join(" and "))} didn't fail`);
    const per = (r) => {  // each tool's calls, time and what it sent back
      const m = new Map();
      for (const s of r.spans.filter((x) => x.kind === "tool")) {
        const x = m.get(s.name) || { n: 0, ms: 0, said: new Set() };
        x.n++; x.ms += s.ms || 0;
        if (s.summary) x.said.add(s.summary);
        m.set(s.name, x);
      }
      return m;
    };
    const pa = per(a), pb = per(b), both = [...pb.keys()].filter((n) => pa.has(n) && !ba.has(n) && !bb.has(n));
    const one = (x) => (x.said.size === 1 ? [...x.said][0] : "");
    const ga = a.spans.find((s) => s.kind === "guardrail"), gb = b.spans.find((s) => s.kind === "guardrail");
    const ruled = ga && gb && ga.name === gb.name && ga.verdict !== gb.verdict;  // then what a tool sent back follows from it
    for (const n of ruled ? [] : both) {
      const x = pa.get(n), y = pb.get(n);
      if (one(x) && one(y) && one(x) !== one(y)) out.push(`${esc(n)} sent back “${esc(one(y))}”, not “${esc(one(x))}”`);
    }
    for (const n of both) {
      const x = pa.get(n), y = pb.get(n);
      if (Math.abs(y.ms - x.ms) > 1000 && Math.max(x.ms, y.ms) > 2 * Math.min(x.ms, y.ms)) out.push(`${esc(n)} took ${fmt(y.ms)}, not ${fmt(x.ms)}`);
    }
    if (dk) out.push(`${subj()} made ${plural(Math.abs(dk), `${dk > 0 ? "more" : "fewer"} model call`)}`);
    const times = (k) => (k === 1 ? "once" : k === 2 ? "twice" : `${k} times`);
    for (const n of both) {
      const x = pa.get(n), y = pb.get(n);
      if (Math.abs(y.n - x.n) >= 2) out.push(`${subj()} called ${esc(n)} ${times(y.n)}, not ${times(x.n)}`);
    }
    if (only(tb, ta).length) out.push(`${subj()} called ${esc(only(tb, ta).join(" and "))}`);
    if (only(ta, tb).length) out.push(`${subj()} didn't call ${esc(only(ta, tb).join(" or "))}`);
    if (ruled)
      out.push(`the ${esc(gb.name)} guardrail said “${esc(verdict(gb.verdict))}”, not “${esc(verdict(ga.verdict))}”`);
    const dg = sb.gap - sa.gap;
    if (Math.abs(dg) > 300) out.push(`${wait(Math.abs(dg))} ${dg > 0 ? "more" : "less"} with nothing traced`);
    if (!out.length) return same ? "<b>What changed:</b> nothing, the same steps ran." :
      "<b>Why:</b> the same steps ran, so the gap is the model's own speed, which changes from run to run.";
    const line = out.length > 2 ? `${out.slice(0, -1).join(", ")}, and ${out[out.length - 1]}` : out.join(", and ");
    return `<b>${same ? "What changed" : "Why"}:</b> ${line}.`;
  }
  // Where the time went: one scale for both runs, so a bar is as long as its wait, and each model call its own slice, so
  // "2 more model calls" can be counted. Each label carries the run's number for every colour, for the key to show.
  let tipRuns = [];
  function split(ka, a, sa, kb, b, sb) {
    tipRuns = [[a, sa], [b, sb]];
    const top = Math.max(sa.end, sb.end, 1), anyOwn = a.pasted || b.pasted, code = anyOwn ? "tools and other spans" : "Penny's code";
    const seg = (k, flex, text, inner = "") => `<span class="${k}" data-k="${k}" style="flex:${flex}"><em>${text}</em>${inner}</span>`;
    const cuts = (r, s) => {
      if (r.pasted || s.llm.length < 2 || !s.model) return "";
      let at = 0;
      return s.llm.slice(0, -1).map((x) => `<i class="cut" style="left:${((at += x.ms) / s.model * 100).toFixed(2)}%"></i>`).join("");
    };
    const calls = (r, s) => (r.pasted ? fmt(s.model) : `${plural(s.calls, "call")}, ${fmt(s.model)}`);
    const timeBar = (r, s, i) => `<div class="bar" data-r="${i}" style="width:${pct(s.end, top)}%" role="img" aria-label="${wait(s.end)} in all: the model's calls ${calls(r, s)}` +
      `${s.failed ? `, a ${anyOwn ? "span" : "tool"} that failed ${fmt(s.failed)}` : ""}, ${code} ${fmt(s.code)}${s.gap ? `, nothing traced ${fmt(s.gap)}` : ""}">` +
      seg("m", s.model, `model ${fmt(s.model)}`, cuts(r, s)) +
      (s.failed ? seg("e", s.failed, `${anyOwn ? "failed" : "failed tool"} ${fmt(s.failed)}`) : "") +
      seg("c", Math.max(s.code, s.end / 90), s.code > 0.15 * s.end ? `${anyOwn ? code.split(" ")[0] : "code"} ${fmt(s.code)}` : "") +
      (s.gap ? seg("g", s.gap, `nothing traced ${fmt(s.gap)}`) : "") + "</div>";
    const nums = (r, s) => ({ all: wait(s.end), m: calls(r, s), e: s.failed ? fmt(s.failed) : "none failed", c: fmt(s.code), g: s.gap ? fmt(s.gap) : "none" });
    const row = (key, r, s, i) => `<div class="bx"><p class="lb"><span>${i ? "" : '<i class="me">this run</i> '}${esc(nameOf(key))}</span>` +
      `<b ${Object.entries(nums(r, s)).map(([k, v]) => `data-${k}="${esc(v)}"`).join(" ")}>${wait(s.end)}</b></p>${timeBar(r, s, i)}</div>`;
    const key = (k, text) => `<button type="button" class="kk" data-k="${k}" aria-pressed="false"><i class="${k}"></i>${text}</button>`;
    pin = "";
    $("splitTime").innerHTML = row(ka, a, sa, 0) + row(kb, b, sb, 1) +
      `<p class="key" aria-label="Key: press a colour to find it in both bars">${key("m", "the model's calls")}` +
      `${sa.failed || sb.failed ? key("e", `a ${anyOwn ? "span" : "tool"} that failed`) : ""}${key("c", code)}` +
      `${sa.gap || sb.gap ? key("g", "nothing traced: a wait no span covers") : ""}</p><div class="tip" id="splitTip" aria-hidden="true" hidden></div>`;
    delete $("splitTime").dataset.hl;
    fitBars();
  }
  // The key and the bars point at each other: hover or focus a colour (or a slice) and its slices stand out in both bars,
  // each run's label saying its own number for it; a tap keeps it lit, a second tap lets go.
  let pin = "";
  function hilite(k) {
    const box = $("splitTime");
    if (k) box.dataset.hl = k; else delete box.dataset.hl;
    for (const x of box.querySelectorAll(".kk")) x.setAttribute("aria-pressed", String(x.dataset.k === pin));
    for (const x of box.querySelectorAll(".lb b")) x.textContent = (k && x.dataset[k]) || x.dataset.all;
  }
  const keyOf = (e) => (e.target.closest ? e.target.closest("#splitTime [data-k]") : null);
  $("splitTime").addEventListener("mouseover", (e) => { const t = keyOf(e); hilite(t ? t.dataset.k : pin); });
  $("splitTime").addEventListener("mouseleave", () => hilite(pin));
  $("splitTime").addEventListener("focusin", (e) => { const t = keyOf(e); if (t) hilite(t.dataset.k); });
  $("splitTime").addEventListener("focusout", () => hilite(pin));
  $("splitTime").addEventListener("click", (e) => {
    const t = keyOf(e);
    if (!t) return;
    // A slice lights only while its tip shows (a tap on a phone, mouseover on a laptop); a key button pins.
    if (t.closest(".bar")) { hilite(t.dataset.k); return; }
    pin = pin === t.dataset.k ? "" : t.dataset.k;
    hilite(pin);
  });
  // Point at a slice (or tap it) and a tip says what's in it: which model call, how long, its tokens and what it asked
  // for; which tool failed and why; which tools ran in code. The piece it's about is outlined in the bar.
  function tipFor(span, x) {
    const [r, s] = tipRuns[+span.parentElement.dataset.r] || [], k = span.dataset.k;
    if (!r) return null;
    const line = (t) => `<span>${t}</span>`, pasted = r.pasted;
    if (k === "m" && !pasted && s.llm.length) {
      const f = Math.max(0, Math.min(1, x)) * s.model;
      let at = 0, i = 0;
      while (i < s.llm.length - 1 && at + s.llm[i].ms < f) at += s.llm[i++].ms;
      const c = s.llm[i], asks = (c.tool_requests || []).map((q) => q.name).join(" and ");
      return { from: at / s.model, w: c.ms / s.model, html: `<b>Model call ${callNo(c)} of ${s.calls}</b>` + line(fmt(c.ms)) +
        line(`${num(c.input_tokens)} tokens in, ${num(c.output_tokens)} out`) + line(asks ? `asks for ${esc(asks)}` : "writes the answer") };
    }
    const some = (list, each) => list.slice(0, 4).map(each).join("") + (list.length > 4 ? line(`and ${list.length - 4} more`) : "");
    if (k === "m") return { html: `<b>The model's calls: ${s.calls}</b>` + line(`${fmt(s.model)} in all`) +
      some(s.llm, (c) => line(`call ${callNo(c)}: ${fmt(c.ms)}${c.input_tokens ? `, ${num(c.input_tokens)} tokens in` : ""}`)) };
    if (k === "e") {
      const bad = r.spans.filter(isErr);
      return { html: (bad.length === 1 ? `<b>${esc(name(bad[0]))} failed</b>` : `<b>${bad.length} spans failed</b>`) +
        some(bad, (b) => line(`${bad.length > 1 ? `${esc(name(b))}: ` : ""}${fmt(b.ms)}${b.summary ? `, ${esc(b.summary)}` : ""}`)) };
    }
    if (k === "c") {
      const ran = r.spans.filter((x) => !isErr(x) && (x.kind === "tool" || x.kind === "guardrail" || x.kind === "step"));
      return { html: `<b>${pasted ? "Tools and other spans" : "Penny's code"}: ${fmt(s.code)}</b>` +
        (ran.length ? some(ran, (x) => line(`${esc(name(x))}: ${fmt(x.ms)}`)) : line("builds the prompt and passes results along")) +
        (pasted ? "" : line("no tokens, no cost per run")) };
    }
    if (k === "g") return { html: `<b>Nothing traced: ${fmt(s.gap)}</b>` + line("a wait no span covers") };
    return null;
  }
  function showTip(e) {
    const box = $("splitTime"), tip = $("splitTip"), span = e.target.closest && e.target.closest("#splitTime .bar > span");
    for (const x of box.querySelectorAll(".bar .pick, .bar .picked")) x.classList.contains("pick") ? x.remove() : x.classList.remove("picked");
    if (!span || !tip) { if (tip) tip.hidden = true; return; }
    const sr = span.getBoundingClientRect(), t = tipFor(span, (e.clientX - sr.left) / sr.width);
    if (!t) { tip.hidden = true; return; }
    if (t.w != null) span.insertAdjacentHTML("beforeend", `<i class="pick" style="left:${(t.from * 100).toFixed(2)}%;width:${(t.w * 100).toFixed(2)}%"></i>`);
    else span.classList.add("picked");
    tip.innerHTML = t.html; tip.hidden = false;
    const br = box.getBoundingClientRect(), bar = span.parentElement.getBoundingClientRect();
    tip.style.left = `${Math.max(0, Math.min(br.width - tip.offsetWidth, e.clientX - br.left - tip.offsetWidth / 2))}px`;
    tip.style.top = `${bar.bottom - br.top + 6}px`;
  }
  $("splitTime").addEventListener("pointermove", showTip);
  $("splitTime").addEventListener("pointerdown", showTip);
  $("splitTime").addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") showTip({ target: document.body }); });
  document.addEventListener("pointerdown", (e) => {
    if (e.target.closest && e.target.closest("#splitTime .bar")) return;
    showTip({ target: document.body });
    if (!(e.target.closest && e.target.closest("#splitTime [data-k]"))) hilite(pin);
  });
  // A slice too narrow for its words shows none (its tooltip and the bar's label still say it), so no word is cut in half.
  function fitBars() {
    for (const el of document.querySelectorAll("#split .bar span")) {
      const em = el.querySelector("em");
      if (!em) continue;
      if (em.dataset.t === undefined) em.dataset.t = em.textContent;
      em.textContent = em.dataset.t;
      if (el.scrollWidth > el.clientWidth + 1) em.textContent = "";
    }
  }
  let fitting = 0;
  addEventListener("resize", () => { cancelAnimationFrame(fitting); fitting = requestAnimationFrame(fitBars); });

  // ---- a live run -----------------------------------------------------------------------------------------------
  function runsLine() {
    const el = $("runs");
    if (left === null) el.textContent = "";
    else if (left <= 0) el.textContent = "You've used today's live runs. Every sample still replays, and live runs start again at midnight UTC.";
    else el.textContent = `${left} live run${left === 1 ? "" : "s"} left today.`;
    el.hidden = !el.textContent;
    $("send").disabled = busy || (left !== null && left <= 0);
  }
  async function live(message) {
    busy = true;
    stop();
    runsLine();
    $("send").textContent = "Running…";
    const msgs = $("msgs");
    msgs.dataset.k = "";
    msgs.innerHTML = `<p class="me">${esc(message)}</p><p class="pen typing" aria-label="Penny is typing"><i></i><i></i><i></i></p>`;
    $("callout").hidden = true;
    $("now").className = "now";
    $("now").textContent = "Penny is running live on the server. Her trace comes back when her turn ends, and replays as it happened.";
    try {
      const res = await fetch("/api/tools/trace/run", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ message }) });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Penny didn't answer. Try again in a moment.");
      const key = `live${++liveN}`;
      runs[key] = body;
      if (body.left !== undefined) left = body.left;
      $("msg").value = "";
      show(key, { play: true });
    } catch (e) {
      msgs.dataset.k = "";
      msgs.innerHTML = `<p class="me">${esc(message)}</p><p class="pen err">${esc(e.message)}</p>`;
      $("now").textContent = "No trace this time. The samples still replay.";
    } finally {
      busy = false;
      $("send").textContent = "Send";
      runsLine();
    }
  }

  // ---- wiring -----------------------------------------------------------------------------------------------------
  function goTo() {
    const top = $("trace").getBoundingClientRect().top;
    if (top > innerHeight * 0.6 || top < -40) (narrow.matches ? document.querySelector(".chat") : $("trace")).scrollIntoView({ behavior: less.matches ? "auto" : "smooth", block: "start" });
  }
  for (const c of document.querySelectorAll(".chip[data-k]")) c.addEventListener("click", () => { if (!runs[c.dataset.k] || busy) return; show(c.dataset.k, { play: true }); goTo(); });
  // Paste a trace: read here by trace_paste.js, never sent or kept. The same text pressed again shows the same run.
  $("pasteOpen").onclick = () => {
    const p = $("paste"), opening = p.hidden;
    p.hidden = !opening;
    $("pasteOpen").setAttribute("aria-expanded", String(opening));
    if (opening) $("pasteText").focus();
  };
  function drawPaste() {
    const text = $("pasteText").value, said = $("pasteSay");
    let got;
    try {
      if (typeof globalThis.readTrace !== "function") throw new Error("The reader didn't load. Reload the page to try again.");
      got = globalThis.readTrace(text);
    } catch (e) {
      said.className = "said bad";
      said.textContent = e.message;
      return;
    }
    const key = text === pasted.text && runs[pasted.key] ? pasted.key : `paste${++pasteN}`;
    runs[key] = got.run;
    pasted = { text, key };
    said.className = "said ok";
    said.textContent = `✓ ${got.read}`;
    show(key, { play: true });
    goTo();
  }
  $("pasteDraw").onclick = drawPaste;
  $("pasteEx").onclick = () => {
    const box = $("pasteText");
    box.value = globalThis.readTrace ? globalThis.readTrace.example : "";
    box.scrollTop = 0;
    drawPaste();
  };
  $("tPlay").onclick = () => (playing ? stop() : play());
  $("tStart").onclick = () => { seek(0); done = false; draw(); };
  $("tNext").onclick = () => {
    const r = runs[cur];
    const next = r.spans.map((s) => s.start_ms + s.ms).concat(r.spans.map((s) => s.start_ms)).filter((x) => x > t + 0.5).sort((x, y) => x - y)[0];
    seek(next === undefined ? total : next);
  };
  $("scrub").addEventListener("input", (e) => seek((Number(e.target.value) / 1000) * total));
  for (const b of document.querySelectorAll("#speed button")) b.onclick = () => {
    speed = Number(b.dataset.v);
    for (const x of document.querySelectorAll("#speed button")) x.setAttribute("aria-pressed", String(x === b));
  };
  const pick = (e) => {
    const el = e.target.closest("[data-i]");
    if (!el || el.classList.contains("wait")) return;
    if (e.type === "keydown" && e.key !== "Enter" && e.key !== " ") return;
    e.preventDefault();
    const i = Number(el.dataset.i);
    if (i === open && e.type === "click") closeSpan();
    else openSpan(i, true);
  };
  for (const id of ["wf", "tree", "json"]) { $(id).addEventListener("click", pick); $(id).addEventListener("keydown", pick); }
  $("json").addEventListener("animationend", (e) => { const sp = e.target.closest(".sp"); if (sp) sp.classList.remove("fresh"); });  // flash once, not again on a tab switch
  const tabs = ["wf", "tree", "otel"];
  for (const [id, key] of [["vWf", "wf"], ["vTree", "tree"], ["vOtel", "otel"]]) {
    $(id).onclick = () => setView(key);
    $(id).onkeydown = (e) => {
      const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (d) { e.preventDefault(); setView(tabs[(tabs.indexOf(view) + d + 3) % 3], true); }
    };
  }
  $("copyJson").onclick = async () => {
    try { await navigator.clipboard.writeText(JSON.stringify(runs[cur].otel, null, 2)); $("copied").textContent = "Copied."; }
    catch { $("copied").textContent = "Your browser didn't allow it; select the text instead."; }
  };
  $("cmpWith").onchange = (e) => { other = e.target.value; compare(); };
  $("ask").addEventListener("submit", (e) => {
    e.preventDefault();
    const m = $("msg").value.trim();
    if (m && !busy) live(m);
  });
  narrow.addEventListener("change", placeCallout);
  placeCallout();

  fetch("/api/tools/trace").then((r) => r.json()).then((j) => { left = j.left; runsLine(); }).catch(() => runsLine());
  runsLine();
  fetch(main.dataset.runs).then((r) => r.json()).then((data) => {
    Object.assign(runs, data.runs);
    show("kettle");
    if (less.matches) return;
    // The first replay starts once the trace is on screen, so a phone that opens on the hero still sees it draw.
    // The owner keeps this over an empty page like RAG's and red team's (2026-12-18: tried in f0c0426a, reverted).
    const io = new IntersectionObserver((es) => {
      if (es.some((x) => x.isIntersecting) && !autoplayed) { autoplayed = true; io.disconnect(); if (cur === "kettle" && t === 0) play(); }
    }, { threshold: 0.35 });
    io.observe($("trace"));
  }).catch(() => { $("now").textContent = "The sample runs didn't load. Reload the page to try again."; });
})();
