// The trace simulator (/tools/trace, workshop/trace_sim.py): one Penny turn's trace, replayed as it happened. A clock
// runs from 0 to the turn's end; each span's row shows when the clock reaches its start and its bar grows until its
// end, so a 3 s tool timeout takes 3 s to watch. The same spans show as a tree and as OpenTelemetry, a click on any
// opens its card, and two runs sit side by side under it with where the time and the money went.
// The samples are real runs recorded once (trace_samples.json, scripts/record_trace_samples.py); a typed message runs
// Penny live (POST /api/tools/trace/run) and comes back as the same shape, so both draw the same way.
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

  const runs = {};        // key → run: the samples, then "live1", "live2", ... for typed messages
  const seen = [];        // keys in the order shown, for Compare with
  let cur = "", other = "", fixedFrom = "", liveN = 0, busy = false, left = null;
  let t = 0, total = 1, max = 1, playing = false, speed = 1, last = 0, open = -1, view = "wf", done = false, autoplayed = false;
  let rows = [], treeEls = [], jsonEls = [], shownAs = [], lastEnded = -2;

  // ---- what each span is, in words ----------------------------------------------------------------------------
  const isErr = (s) => s.kind === "error" || (s.kind === "tool" && s.error);
  const who = (s) => (isErr(s) ? ["e", "error"] : s.kind === "llm" ? ["m", "model"] : ["c", "code"]);
  const callNo = (s) => (s.name.match(/\d+/) || [""])[0];
  const verdict = (v) => ({ approved: "approved", needs_person: "needs a person", refused: "refused" })[v] || String(v || "").replace(/_/g, " ");
  function name(s) {
    if (s.kind === "llm") return `model call ${callNo(s)}`;
    if (s.kind === "context") return "context";
    if (s.kind === "error") return "model call failed";
    return s.name;
  }
  function small(s) {
    if (s.kind === "context") return `prompt of ${num(s.system_prompt_chars)} characters, ${(s.tools_offered || []).length} tools`;
    if (s.kind === "llm") return `${num(s.input_tokens)} tokens in · ${num(s.output_tokens)} out`;
    if (s.kind === "tool") return isErr(s) ? "tool · error" : `tool${s.summary ? ` · ${s.summary}` : ""}`;
    if (s.kind === "guardrail") return `guardrail · ${s.amount != null ? `$${s.amount}: ` : ""}${verdict(s.verdict) || "checked"}`;
    return "";
  }
  function lane(s) {
    if (s.kind === "llm") return (s.tool_requests || []).length ? `asks for ${s.tool_requests.map((c) => c.name).join(", ")}` : "answers";
    if (s.kind === "tool") return isErr(s) ? `error: ${(s.summary || "no answer").split(":")[0]}` : s.summary || "";  // the card has the whole error
    if (s.kind === "guardrail") return verdict(s.verdict);
    if (s.kind === "context") return `${num(s.system_prompt_chars)}-character prompt`;
    return "";
  }
  function nowText(s, running) {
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
    const llm = r.spans.filter((s) => s.kind === "llm");
    const model = sum(llm.map((s) => s.ms)), failed = sum(r.spans.filter(isErr).map((s) => s.ms)), end = endOf(r);
    const tokens = (r.input_tokens || 0) + (r.output_tokens || 0);
    return { calls: llm.length, tools: r.spans.filter((s) => s.kind === "tool").length, errors: r.spans.filter(isErr).length,
      model, failed, code: Math.max(0, end - model - failed), end, tokens, cost: tokens * RATE, llm };
  }
  const endOf = (r) => Math.max(r.duration_ms || 0, ...r.spans.map((s) => s.start_ms + s.ms), 1);
  function label(key) {
    const s = SAMPLES[key], r = runs[key];
    if (s) return s.break ? `${s.message} · ${s.label}` : s.label;
    const m = r.message.length > 40 ? `${r.message.slice(0, 39)}…` : r.message;
    return `Your message: “${m}”`;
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
  function rowHTML(s, i, top, live) {
    const [cls, tag] = who(s), a = pct(s.start_ms, top), w = pct(s.ms, top), em = lane(s);
    const attrs = live ? ` data-i="${i}" tabindex="0" role="button" aria-label="${esc(name(s))}, ${fmt(s.ms)}: open its span"` : "";
    return `<div class="row"${attrs}><span class="nm"><span class="who ${cls}">${tag}</span>${esc(name(s))}<small>${esc(small(s))}</small></span>` +
      `<span class="lane"><i class="${cls}" style="--a:${a}%;--w:${w}%"></i>${em ? `<em class="${a > 100 - a - w ? "l" : ""}" style="--a:${a}%;--w:${w}%">${esc(em)}</em>` : ""}</span>` +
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
    for (const c of document.querySelectorAll(".chip")) c.setAttribute("aria-pressed", String(c.dataset.k === key));
    total = endOf(r);
    const ax = axisOf(total);
    max = ax.top;
    const st = stats(r);
    $("trTitle").innerHTML = `The trace <small>${fmt(st.end)} · ${st.calls} model call${st.calls === 1 ? "" : "s"} · ${st.tools} tool${st.tools === 1 ? "" : "s"}</small>`;
    const wf = $("wf");
    wf.className = "wf live";
    wf.innerHTML = axisHTML(ax) + `<div class="head" id="head" aria-hidden="true"></div>` + r.spans.map((s, i) => rowHTML(s, i, max, true)).join("");
    rows = [...wf.querySelectorAll(".row")].map((row) => ({ row, bar: row.querySelector(".lane i"), em: row.querySelector(".lane em"), ms: row.querySelector(".ms") }));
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
    let at = null, running = false;
    r.spans.forEach((s, i) => {
      const x = rows[i], started = t >= s.start_ms, on = started && t < s.start_ms + s.ms;
      const shown = Math.max(0, Math.min(s.ms, t - s.start_ms));
      x.row.classList.toggle("wait", !started);
      x.bar.style.setProperty("--w", `${pct(shown, max)}%`);
      x.bar.classList.toggle("grow", on);
      if (x.em) { x.em.style.setProperty("--w", `${pct(shown, max)}%`); x.em.hidden = on; }
      x.ms.textContent = !started ? "" : on ? fmt(shown) : fmt(s.ms);
      if (started) { at = s; running = on; }
      follow(i + 1, !started ? "wait" : on ? "run" : "end", x.ms.textContent, r.otel && r.otel[i + 1]);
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
      now.textContent = `Done in ${fmt(st.end)}: ${st.calls} model call${st.calls === 1 ? "" : "s"} and ${st.tools} tool${st.tools === 1 ? "" : "s"}` +
        `${st.errors ? `, ${st.errors} of them failed` : ""}.`;
    } else if (!at || (t === 0 && !playing)) {
      now.className = "now";
      now.textContent = `Riley asks: “${r.message}” Press ▶ to watch Penny's turn.`;
    } else {
      now.className = `now ${who(at)[0]}`;
      now.textContent = nowText(at, running);
    }
    callout(r);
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
    msgs.innerHTML = `<p class="me">${esc(r.message)}</p>` +
      (want === "a" ? `<p class="pen">${md(r.answer)}</p>` : want === "d" ? `<p class="pen typing" aria-label="Penny is typing"><i></i><i></i><i></i></p>` : "");
    // on a phone the chat sits over the trace: as Penny types, then answers, the trace you're watching stays put
    if (tr && y < innerHeight && y > -tr.offsetHeight) { const d = tr.getBoundingClientRect().top - y; if (d) scrollBy(0, d); }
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
  function openSpan(i, focus) {
    const r = runs[cur], s = r.spans[i], box = $("detail");
    open = i;
    for (const x of rows) x.row.classList.toggle("open", x.row.dataset.i === String(i));
    for (const el of document.querySelectorAll("#tree li[data-i], #json .sp[data-i]")) el.classList.toggle("open", el.dataset.i === String(i));
    const [cls] = who(s), tag = isErr(s) ? "failed in your code" : s.kind === "llm" ? "the model" : "runs in your code";
    let meta = fmt(s.ms), body = "", why = "";
    if (s.kind === "llm") {
      const cost = (s.input_tokens + s.output_tokens) * RATE;
      meta = `${fmt(s.ms)} · ${esc(s.model)} · ${money(cost)} per 1,000 runs`;
      const asks = (s.tool_requests || []).map((c) => `${c.name}\n${pretty(c.arguments)}`).join("\n\n");
      body = `<div><h4>Sent to the model</h4><pre>${num(s.input_tokens)} tokens: the prompt, the chat so far and every tool result</pre>` +
        `<h4>Sent back</h4><pre>${num(s.output_tokens)} tokens · finish: ${esc(s.finish_reason)}</pre></div>` +
        `<div><h4>${asks ? "Asks for a tool" : "What it wrote"}</h4><pre>${esc(asks || s.text || "(nothing)")}</pre></div>`;
      why = "The model can answer differently each time. Its span holds what it was sent, counted in tokens, and what it sent back. The tokens are what you pay for.";
    } else if (s.kind === "tool") {
      const mine = /^list_my_|_my_/.test(s.name) && (s.arguments === "{}" || s.arguments === "");
      meta = `tool · ${fmt(s.ms)}${s.step ? ` · asked for by model call ${s.step}` : ""}`;
      body = `<div><h4>Arguments</h4><pre>${esc(pretty(s.arguments))}</pre>${mine ? "<h4>Who for</h4><pre>Riley, who's signed in. The code knows; the model didn't type it.</pre>" : ""}</div>` +
        `<div><h4>Result, sent back to the model</h4><pre>${esc(pretty(s.result))}</pre></div>`;
      why = isErr(s)
        ? "The tool's code ran, but the system behind it didn't answer in time, so it sent the model an error. The model read it and asked again: another model call, and a longer wait for Riley."
        : "This ran in Penny's code, the same way every time. A tool span shows what the model asked for and what it got back, so you can see what it knew before it wrote a word.";
    } else if (s.kind === "guardrail") {
      meta = `guardrail · ${fmt(s.ms)}`;
      const checked = Object.entries(s).filter(([k]) => !["kind", "name", "start_ms", "ms", "verdict", "reason"].includes(k)).map(([k, v]) => `${k}: ${v}`).join("\n");
      body = `<div><h4>Checked</h4><pre>${esc(checked || "—")}</pre></div><div><h4>Verdict</h4><pre><span class="verdict">${esc(verdict(s.verdict))}</span>\n${esc(s.reason || "")}</pre></div>`;
      why = "A guardrail is code that checks an action before it runs. The model asked; the code decided, and it decides the same way every time.";
    } else if (s.kind === "context") {
      body = `<div><h4>The prompt</h4><pre>${num(s.system_prompt_chars)} characters of instructions\n${num(s.history_messages)} earlier messages</pre></div>` +
        `<div><h4>Tools offered</h4><pre>${esc((s.tools_offered || []).join("\n"))}</pre></div>`;
      why = "Before the first model call, Penny's code puts the prompt together. Every call after sends it again, with what's new, which is why each call reads more tokens.";
    } else {
      body = `<div><h4>Error</h4><pre>${esc(s.error)}</pre></div><div></div>`;
    }
    box.innerHTML = `<div class="dh"><span class="who ${cls}">${tag}</span><b>${esc(name(s))}</b><span>${meta}</span>` +
      `<button type="button" class="x" id="dClose">✕ Close</button></div><div class="db">${body}<p class="why">${why}</p></div>`;
    box.hidden = false;
    $("dClose").onclick = closeSpan;
    if (focus) box.scrollIntoView({ block: "nearest", behavior: less.matches ? "auto" : "smooth" });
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
    $("tree").innerHTML = `<li class="root"><b>${esc(o[0] ? o[0].name : "penny.turn")}</b><code>AGENT</code><span class="st"></span><span class="t"></span></li>` +
      r.spans.map((s, i) => {
        const span = o[i + 1] || { name: `${s.kind} ${s.name}`, kind: "" };
        return `<li class="l1" data-i="${i}" data-k="${who(s)[0]}" tabindex="0" role="button"><span class="br">${i === r.spans.length - 1 ? "└" : "├"}</span>${esc(span.name)}` +
          `<code>${esc(span.kind)}</code><span class="st"></span><span class="t"></span></li>`;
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

  // ---- Compare two runs, and where the time and money went ---------------------------------------------------
  function compare() {
    const sel = $("cmpWith");
    const keys = [...Object.keys(SAMPLES), ...Object.keys(runs).filter((k) => !SAMPLES[k])].filter((k) => k !== cur && runs[k]);
    sel.innerHTML = keys.map((k) => `<option value="${k}"${k === other ? " selected" : ""}>${esc(label(k))}</option>`).join("");
    if (!keys.includes(other)) other = keys[0] || "";
    if (!other) return;
    const a = runs[other], b = runs[cur], sa = stats(a), sb = stats(b);
    const ax = axisOf(Math.max(sa.end, sb.end));
    const block = (key, r, s, tag) => `<div class="run${SAMPLES[key] && SAMPLES[key].break ? " brk" : ""}"><div class="rl"><span class="tag">${tag}</span>` +
      `<b>${esc(label(key))}</b><span class="note">${fmt(s.end)} · ${s.calls} model call${s.calls === 1 ? "" : "s"}</span></div>` +
      `<div class="wf">${axisHTML(ax)}${r.spans.map((x, i) => rowHTML(x, i, ax.top, false)).join("")}</div></div>`;
    $("cmpRuns").innerHTML = block(other, a, sa, "Compared with") + block(cur, b, sb, "This run");
    const d = [];
    const ch = (what, x, y) => `${what} <s>${x}</s> → <b>${y}</b>`;
    if (sa.errors !== sb.errors) d.push(`${sb.errors > sa.errors ? "+" : "−"}${Math.abs(sb.errors - sa.errors)} error span${Math.abs(sb.errors - sa.errors) === 1 ? "" : "s"}`);
    if (sa.calls !== sb.calls) d.push(ch("model calls", sa.calls, sb.calls));
    const ta = a.spans.filter((s) => s.kind === "tool").map((s) => s.name), tb = b.spans.filter((s) => s.kind === "tool").map((s) => s.name);
    for (const n of new Set(tb)) if (!ta.includes(n)) d.push(`+ ${esc(n)}`);
    for (const n of new Set(ta)) if (!tb.includes(n)) d.push(`− ${esc(n)}`);
    const ga = a.spans.find((s) => s.kind === "guardrail"), gb = b.spans.find((s) => s.kind === "guardrail");
    if (ga && gb && ga.name === gb.name && ga.verdict !== gb.verdict) d.push(ch(esc(gb.name), esc(verdict(ga.verdict)), esc(verdict(gb.verdict))));
    d.push(ch("wait", wait(sa.end), wait(sb.end)));
    d.push(ch("tokens", num(sa.tokens), num(sb.tokens)));
    d.push(ch("per 1,000 runs", money(sa.cost), money(sb.cost)));
    $("diffs").innerHTML = d.map((x) => `<li>${x}</li>`).join("");
    split(other, a, sa, cur, b, sb);
  }
  // ---- where the time and money went: one scale for both runs, so a bar is as long as its wait (or its cost) --------
  function nice(top, steps) {
    for (const st of steps) if (top / st <= 5) return [Math.max(st, Math.ceil(top / st - 1e-9) * st), st];
    return [top, top / 4];
  }
  const scale = (top, st, lbl) => `<div class="sc" aria-hidden="true"><span></span><span class="tk">${Array.from({ length: Math.round(top / st) + 1 },
    (_, i) => `<span style="--x:${pct(i * st, top)}%">${lbl(i * st)}</span>`).join("")}</span></div>`;
  // A break sample is "the run where a tool fails"; the run it was made from, beside it, is "the run that works".
  function named(key, works) {
    const s = SAMPLES[key];
    if (s && s.break) return `the run where ${esc(s.label.charAt(0).toLowerCase() + s.label.slice(1))}`;
    if (works) return "the run that works";
    if (s) return `“${esc(s.label)}”`;
    const m = runs[key].message;
    return `your message “${esc(m.length > 40 ? `${m.slice(0, 39)}…` : m)}”`;
  }
  const cap = (t) => t.charAt(0).toUpperCase() + t.slice(1);
  const WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"];
  const say = (n) => WORDS[n] || String(n);
  const calls = (n) => `${say(n)} model call${n === 1 ? "" : "s"}`;
  // One sentence: which run made Riley wait longer, what the gap was spent on, and what it did to the cost.
  function gap(ka, a, sa, kb, b, sb) {
    const na = named(ka, SAMPLES[kb] && SAMPLES[kb].pair === ka), nb = named(kb, SAMPLES[ka] && SAMPLES[ka].pair === kb);
    const hi = Math.max(sa.cost, sb.cost), sameC = Math.abs(sa.cost - sb.cost) < Math.max(0.01, 0.08 * hi);
    if (Math.abs(sa.end - sb.end) < Math.max(300, 0.1 * Math.max(sa.end, sb.end))) {
      const how = sa.calls === sb.calls ? `both made ${calls(sa.calls)}, and those calls are nearly all of the time` : `${na} made ${calls(sa.calls)} and ${nb} ${say(sb.calls)}`;
      return `${cap(na)} and ${nb} took <b>about as long</b>, ${wait(sa.end)} and ${wait(sb.end)}, and cost ` +
        (sameC ? `<b>about the same</b>, ${money(hi)} per 1,000 runs` : `${money(sa.cost)} and ${money(sb.cost)} per 1,000 runs`) + `: ${how}.`;
    }
    const [S, F, rS, nS, nF] = sa.end > sb.end ? [sa, sb, a, na, nb] : [sb, sa, b, nb, na];
    const parts = [], dm = S.model - F.model, df = S.failed - F.failed, more = S.calls - F.calls;
    if (df > 50) {
      const bad = [...new Set(rS.spans.filter((x) => x.kind === "tool" && isErr(x)).map((x) => x.name))];
      parts.push(`${wait(df)} waiting on ${bad.length ? esc(bad.join(" and ")) : "a tool"}, which failed`);
    }
    if (dm > 50) parts.push(more > 0 ? `${wait(dm)} on ${calls(more).replace(" model", " more model")}`
      : !parts.length && more === 0 ? `the same ${calls(S.calls)} ran slower` : `${wait(dm)} more in the model's calls`);
    const line = `${cap(nS)} made Riley wait <b>${wait(S.end - F.end)} longer</b> than ${nF}${parts.length ? `: ${parts.join(df > 50 ? ", and " : " and ")}` : ""}.`;
    if (sameC) return `${line} Both cost about the same, ${money(hi)} per 1,000 runs.`;
    const up = S.cost > F.cost, dc = money(Math.abs(S.cost - F.cost));
    const why = up && more > 0 ? `, for ${more === 1 ? "that call: it reads" : `those ${say(more)} calls: each one reads`} the whole chat again`
      : `: the model read ${num(Math.abs(S.tokens - F.tokens))} ${up ? "more" : "fewer"} tokens`;
    return `${line} ${up ? "It cost" : "Yet it cost"} <b>${dc} ${up ? "more" : "less"}</b> per 1,000 runs${why}.`;
  }
  function split(ka, a, sa, kb, b, sb) {
    const [tTop, tSt] = nice(Math.max(sa.end, sb.end), [500, 1000, 2000, 2500, 5000, 10000]);
    const [cTop, cSt] = nice(Math.max(sa.cost, sb.cost, 0.01), [0.05, 0.1, 0.2, 0.25, 0.5, 1, 2]);
    const seg = (cls, flex, text, tip) => `<span class="${cls}" style="flex:${flex}" title="${esc(tip)}">${text}</span>`;
    const timeBar = (s) => `<div class="bar" style="width:${pct(s.end, tTop)}%" role="img" aria-label="${wait(s.end)} in all: the model's calls ${fmt(s.model)}` +
      `${s.failed ? `, a tool that failed ${fmt(s.failed)}` : ""}, Penny's code ${fmt(s.code)}">` +
      seg("m", s.model, `model ${fmt(s.model)}`, `the model's calls, ${fmt(s.model)}`) +
      (s.failed ? seg("e", s.failed, `failed tool ${fmt(s.failed)}`, `a tool that failed, ${fmt(s.failed)}`) : "") +
      seg("c", Math.max(s.code, s.end / 90), "", `Penny's code, ${fmt(s.code)}`) + "</div>";
    const tok = (c) => c.input_tokens + c.output_tokens;
    const costBar = (s) => `<div class="bar" style="width:${pct(s.cost, cTop)}%" role="img" aria-label="${money(s.cost)} per 1,000 runs: ` +
      `${s.llm.map((c) => `call ${callNo(c)} ${num(tok(c))} tokens`).join(", ")}">` +
      s.llm.map((c, i) => seg(i % 2 ? "m2" : "m", tok(c), `call ${callNo(c)}`,
        `call ${callNo(c)}: ${num(c.input_tokens)} tokens in, ${num(c.output_tokens)} out, ${money(tok(c) * RATE)} per 1,000 runs`)).join("") + "</div>";
    const row = (key, s, v, bar) => `<div class="bx"><p class="lb">${esc(label(key))}<b>${v}</b></p>${bar(s)}</div>`;
    $("splitSay").innerHTML = gap(ka, a, sa, kb, b, sb);
    $("splitTime").innerHTML = `<h3>Time Riley waited</h3>${scale(tTop, tSt, (v) => `${v / 1000} s`)}` +
      row(ka, sa, wait(sa.end), timeBar) + row(kb, sb, wait(sb.end), timeBar) +
      `<p class="key"><span><i class="m"></i>the model's calls</span>${sa.failed || sb.failed ? `<span><i class="e"></i>a tool that failed</span>` : ""}` +
      `<span><i class="c"></i>Penny's code, a few ms</span></p>`;
    const most = sa.calls >= sb.calls ? sa : sb, c1 = most.llm[0], cN = most.llm[most.llm.length - 1];
    $("splitCost").innerHTML = `<h3>What it costs, per 1,000 runs like this</h3>${scale(cTop, cSt, (v) => `$${v.toFixed(2)}`)}` +
      row(ka, sa, money(sa.cost), costBar) + row(kb, sb, money(sb.cost), costBar) +
      `<p class="note" id="splitWhy">A call is as wide as its tokens.${most.calls > 1 ? ` Each one reads the whole chat so far, so call ${callNo(c1)} read ` +
        `${num(c1.input_tokens)} tokens and call ${callNo(cN)} read ${num(cN.input_tokens)}.` : ""} Tools and guardrails run in Penny's code, at no cost per run.</p>`;
    $("splitNote").textContent = `Priced at gpt-6-luna's measured rate, about $${META.cost_per_1000.toFixed(2)} per 1,000 chats of about ${num(META.tokens_per_chat)} tokens.`;
    fitBars();
  }
  // A segment too narrow for its words shows none (its tooltip and the bar's label still say it), so no word is cut in half.
  function fitBars() {
    for (const el of document.querySelectorAll("#split .bar span")) {
      if (el.dataset.t === undefined) el.dataset.t = el.textContent;
      el.textContent = el.dataset.t;
      if (el.scrollWidth > el.clientWidth + 1) el.textContent = "";
    }
  }
  let fitting = 0;
  addEventListener("resize", () => { cancelAnimationFrame(fitting); fitting = requestAnimationFrame(fitBars); });

  // ---- a live run -----------------------------------------------------------------------------------------------
  function runsLine() {
    const el = $("runs");
    if (left === null) el.textContent = "The samples are recorded, so they replay at once. Your own message runs Penny live.";
    else if (left <= 0) el.textContent = "You've used today's live runs. Every sample still replays, and live runs start again at midnight UTC.";
    else el.textContent = `The samples are recorded, so they're free. Your own message runs Penny live: ${left} left today.`;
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
  for (const c of document.querySelectorAll(".chip")) c.addEventListener("click", () => { if (!runs[c.dataset.k] || busy) return; show(c.dataset.k, { play: true }); goTo(); });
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
    const io = new IntersectionObserver((es) => {
      if (es.some((x) => x.isIntersecting) && !autoplayed) { autoplayed = true; io.disconnect(); if (cur === "kettle" && t === 0) play(); }
    }, { threshold: 0.35 });
    io.observe($("trace"));
  }).catch(() => { $("now").textContent = "The sample runs didn't load. Reload the page to try again."; });
})();
