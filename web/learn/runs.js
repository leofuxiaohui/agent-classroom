// The Run buttons and the article editor on the Advanced lessons (Penny's code, Tests and CI). The course is
// hosted and for people who don't code, so a lesson that said "run this in the terminal" or "edit this file" does it
// here. The server side is workshop/runs.py: a run is a preset (never a command), one runs at a time, and its file
// lands in evals/results/ like a terminal run, so the lesson's Your work check reads it. Your copy of an article is
// kept beside the shipped one and read in its place.
//
//   SiteRuns.article(el, { slug, at: "## Where does" or end: true, onSave })   an article in a box, with Save and Put back
//     add: { label, line }   and a button that puts line under the at heading and saves, so the lesson's edit is one press
//   SiteRuns.run(el, { preset, focus: "case-id" })    a Run button for one preset, and its result when it's done
//     line: "both"          the return case with the prompt line taken out and in, in one press: two cards, side by side
//     label: (p) => text    what the line over Run names (the preset's label if left out; "" for none)
//     recorded: [{ case, name, passed, runs, head }]   our run of these cases, in a grid your run fills in (the gate)
//     compare: { caption, rows: [{ model, name, passed, runs, cost }], note }   our runs, with yours put in under its model
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const api = async (url, opts) => {
    const r = await fetch(url, opts);
    const body = await r.json().catch(() => ({}));
    const said = typeof body.detail === "string";  // a 4xx's words are for people: oops() shows them as they are
    if (!r.ok) throw Object.assign(new Error(said ? body.detail : `The site said ${r.status}.`), { status: r.status, words: said && r.status < 500 });
    return body;
  };
  const oops = (e, inline) => window.Lesson ? Lesson.oops(e, undefined, inline) : `<span class="ls-err">${esc(e.message)}</span>`;
  const json = (method, body) => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  // After a save or a run, the Your work box in the same Try it checks again (lesson.js checkWork).
  const recheck = (el) => el.closest(".du-try")?.querySelector("[data-recheck]")?.click();

  // How far down the box `text` reaches, wrapped lines and all: a hidden copy of the box, as wide, set in the same type.
  const above = (box, text) => {
    const cs = getComputedStyle(box), m = document.createElement("div");
    for (const k of ["font", "letterSpacing", "lineHeight", "padding", "tabSize"]) m.style[k] = cs[k];
    Object.assign(m.style, { position: "absolute", visibility: "hidden", whiteSpace: "pre-wrap", overflowWrap: "break-word", boxSizing: "border-box", width: `${box.clientWidth}px` });
    m.textContent = text;
    document.body.append(m);
    const h = m.scrollHeight;
    m.remove();
    return h;
  };

  // ---- your copy of a help article ------------------------------------------------------------------------------
  async function article(el, { slug, at = "", end = false, onSave, add = null } = {}) {
    el.classList.add("sr-art");
    el.innerHTML = `<p class="ls-wait">Opening the article…</p>`;
    let a;
    try { a = await api(`/api/learn/article/${slug}`); } catch (e) { el.innerHTML = oops(e); return; }
    const id = `sr-art-${slug}`;
    el.innerHTML = `${add ? `<div class="ls-row sr-acts"><button type="button" data-add></button></div>` : ""}<label class="ls-lab" for="${id}">${esc(a.title)} <i data-whose></i></label>
      <textarea id="${id}" class="ls-input sr-text" rows="12" spellcheck="true"></textarea>
      <div class="ls-row sr-acts"><button type="button" data-save>Save</button><button type="button" class="ls-sec" data-reset>Put back the original</button></div>
      <p class="ls-note" data-said aria-live="polite"></p>`;
    const box = el.querySelector("textarea"), said = el.querySelector("[data-said]"), save = el.querySelector("[data-save]"), reset = el.querySelector("[data-reset]");
    const addBtn = el.querySelector("[data-add]");
    const show = (x, msg) => {
      a = x;
      const y = box.scrollTop;  // keep your place in the box: a Save puts back the same text
      box.value = x.text;
      box.scrollTop = y;
      el.querySelector("[data-whose]").textContent = x.mine ? "· your copy" : "· as it ships";
      reset.disabled = !x.mine;
      if (addBtn) { const had = x.text.includes(add.line); addBtn.disabled = had; addBtn.textContent = had ? "✓ Added" : add.label; }
      save.disabled = true;
      said.textContent = msg || (x.mine ? "Search and Penny read your copy. The original is kept: Put back the original brings it back." : "Lines that start ## are sections: search ranks each one on its own.");
    };
    show(a);
    // Open the box where the lesson's change goes (a heading, or the end), so a phone doesn't scroll the whole article.
    // Placed when the box first shows: a phone's focus mode hides the Try it at first, and a hidden box can't scroll.
    const place = () => {
      const i = at ? a.text.indexOf(at) : -1;
      if (end) box.scrollTop = box.scrollHeight;
      else if (i >= 0) box.scrollTop = Math.max(0, above(box, a.text.slice(0, i)) - 2 * (parseFloat(getComputedStyle(box).lineHeight) || 20));
    };
    if ("IntersectionObserver" in window) {
      const seen = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) { place(); seen.disconnect(); } });
      seen.observe(box);
    } else requestAnimationFrame(place);
    box.addEventListener("input", () => { save.disabled = box.value === a.text; said.textContent = save.disabled ? "" : "Not saved yet."; });
    const put = async (text, btn) => {
      btn.disabled = true;
      said.textContent = "Saving…";
      try { show(await api(`/api/learn/article/${slug}`, json("POST", { text })), "✓ Saved. Search reads your copy from now on."); onSave?.(); recheck(el); }
      catch (e) { btn.disabled = false; said.innerHTML = oops(e, true); }
    };
    save.addEventListener("click", () => put(box.value, save));
    // The lesson's line goes on the line under the heading, in what's in the box now (your own unsaved typing too).
    addBtn?.addEventListener("click", () => {
      const i = box.value.indexOf(at), nl = i < 0 ? -1 : box.value.indexOf("\n", i);
      put(nl < 0 ? `${box.value.trimEnd()}\n\n${add.line}\n` : `${box.value.slice(0, nl + 1)}${add.line}\n${box.value.slice(nl + 1)}`, addBtn);
    });
    reset.addEventListener("click", async () => {
      reset.disabled = true;
      try { show(await api(`/api/learn/article/${slug}`, { method: "DELETE" }), "Put back: the article is as it ships again."); onSave?.(); recheck(el); }
      catch (e) { reset.disabled = false; said.innerHTML = oops(e, true); }
    });
  }

  // ---- a Run button for one preset ---------------------------------------------------------------------------------
  const MARK = { PASS: "ok", FLAKY: "warn", FAIL: "no" };
  const tone = (passed, runs) => passed === runs ? "ok" : passed ? "warn" : "no";
  // One dot a chat: green for each that passed, red for the rest; empty dots before a run.
  const dots = (passed, runs, empty = false) => `<span class="sr-dots" aria-hidden="true">${Array.from({ length: runs }, (_, i) => `<i class="${empty ? "" : i < passed ? "ok" : "no"}"></i>`).join("")}</span>`;
  const saved = (job) => `<p class="ls-note">Saved as ${esc(job.when)}. Each chat has a trace: <a href="/traces">Traces</a>, under Evals.</p>`;
  const sum = (job, said = true) => `<p class="sr-sum">${said ? `<b>${job.passed} of ${job.total} chats passed</b> (${Math.round(100 * job.passed / Math.max(job.total, 1))}%) · ` : ""}${esc(job.model)} · ${job.tokens.toLocaleString()} tokens · ${job.seconds} s</p>`;
  // Break it: the line taken out beside the line in, from one press.
  const SIDES = { out: "Line taken out", in: "Line in" };
  const sides = (job) => `<div class="sr-ab">${["out", "in"].map((k) => {
    const s = job.sides[k], why = s.cases.find((c) => c.why)?.why;
    return `<div class="sr-side" data-side="${k}"><small>${SIDES[k]}</small><b class="${tone(s.passed, s.total)}">${s.passed} of ${s.total}</b>${dots(s.passed, s.total)}
      <p>${s.passed === s.total ? "Passed every time." : esc(why || "")}</p></div>`;
  }).join("")}</div>${sum(job, false)}${saved(job)}`;
  // The gate: our run of the hard cases, and a column your run fills in.
  const grid = (recorded, job) => {
    const mine = Object.fromEntries((job?.cases || []).map((c) => [c.id, c]));
    const head = recorded[0]?.head || "Our run";
    return `<div class="sr-gate" role="table" aria-label="The hard cases"><div role="row" class="sr-gh"><span></span><span role="columnheader">${esc(head)}</span><span role="columnheader" class="you">Your run</span></div>
      ${recorded.map((r) => { const c = mine[r.case];
        return `<div role="row" data-case="${esc(r.case)}"><b role="rowheader">${esc(r.name)}</b><span role="cell">${dots(r.passed, r.runs)}<em>${r.passed}/${r.runs}</em></span>
          <span role="cell" class="you">${c ? `${dots(c.passed, c.runs)}<em>${c.passed}/${c.runs}</em>` : `${dots(0, r.runs, true)}<em>–</em>`}</span></div>`; }).join("")}</div>
      ${job ? `${job.cases.filter((c) => c.why && c.passed < c.runs).map((c) => `<p class="sr-why"><b>${esc(recorded.find((r) => r.case === c.id)?.name || c.id)}</b>: ${esc(c.why)}</p>`).join("")}${sum(job, false)}${saved(job)}` : ""}`;
  };
  // Model benchmarking: your run as a row in our table, under the model it ran on.
  const table = (cmp, job) => {
    const bar = (passed, runs) => `<span class="sr-bar sr-pass"><i style="width:${Math.round(100 * passed / Math.max(runs, 1))}%"></i></span>`;
    const row = (r, you) => `<tr${you ? ' class="you"' : ""}><td>${you ? "Your run: " : ""}<code>${esc(r.model).replace(/^claude-/, "claude-<wbr>")}</code>${r.name ? ` ${esc(r.name)}` : ""}</td><td>${bar(r.passed, r.runs)}${r.passed} of ${r.runs}</td><td>${esc(r.cost || "–")}</td></tr>`;
    const yours = { model: job.model, passed: job.passed, runs: job.total, cost: cmp.rows.find((r) => r.model === job.model)?.cost };
    const at = cmp.rows.findIndex((r) => r.model === job.model);
    const rows = cmp.rows.map((r) => row(r));
    rows.splice(at < 0 ? rows.length : at + 1, 0, row(yours, true));
    return `<table class="sr-cmp"><caption>${esc(cmp.caption)}</caption><thead><tr><th>Model</th><th>Passed</th><th>Cost a chat</th></tr></thead><tbody>${rows.join("")}</tbody></table>${cmp.note ? `<p class="ls-note">${cmp.note}</p>` : ""}`;
  };
  function result(job, focus, o = {}) {
    if (job.state === "failed") return `<p class="ls-err">${esc(job.error)}</p>`;
    if (job.sides) return sides(job);
    if (o.recorded) return grid(o.recorded, job);
    // Model benchmarking: the table is the result; under it, only why a case slipped (no PASS list that repeats it).
    if (o.compare) return `${table(o.compare, job)}${job.cases.filter((c) => c.why && c.passed < c.runs).map((c) => `<p class="sr-why"><code>${esc(c.id)}</code> ${c.passed}/${c.runs}: ${esc(c.why)}</p>`).join("")}${sum(job, false)}${saved(job)}`;
    const rows = [...job.cases].sort((x, y) => (x.id === focus ? -1 : y.id === focus ? 1 : 0) || x.passed / x.runs - y.passed / y.runs);
    return `${sum(job)}
      <ul class="sr-cases">${rows.map((c) => `<li class="${c.id === focus ? "sr-focus" : ""}"><b class="sr-mark ${MARK[c.mark]}">${c.mark}</b><code>${esc(c.id)}</code><span class="sr-n">${c.passed}/${c.runs}</span>
        ${c.why ? `<small>${esc(c.why)}</small>` : ""}</li>`).join("")}</ul>
      ${saved(job)}`;
  }
  async function run(el, { preset, line = "in", focus = "", label: named = null, recorded = null, compare = null } = {}) {
    el.classList.add("sr-run");
    el.innerHTML = `<p class="ls-wait">Getting the run ready…</p>`;
    let st;
    try { st = await api("/api/learn/evals"); } catch (e) { el.innerHTML = oops(e); return; }
    let p = st.presets[preset], busy = false;
    if (!p) { el.innerHTML = `<p class="ls-err">No run called ${esc(preset)}.</p>`; return; }
    const o = { recorded, compare };
    el.innerHTML = `<p class="sr-what" data-what></p>
      <div class="ls-row"><button type="button" data-run>Run</button></div>
      <div class="sr-out" data-out aria-live="polite"></div>`;
    const what = el.querySelector("[data-what]"), go = el.querySelector("[data-run]"), out = el.querySelector("[data-out]");
    const label = () => {
      if (!p.ok) return esc(p.why);
      const name = named ? named(p) : p.label;
      return `${name ? `${esc(name)} · ` : ""}${p.chats} chats with the real model${p.judge ? ", graded by the judge" : ""}`;
    };
    const last = () => st.last[preset + (preset === "returns" ? `-${line}` : "")];
    // The gate's grid shows before a run too: the press fills in the same picture (COURSE_SOP V4).
    const draw = () => { what.innerHTML = st.model_set ? label() : "No model is set up on this site, so nothing can run."; go.disabled = !p.ok || !st.model_set || !!st.running; const l = last(); out.innerHTML = l && l.state !== "running" ? result(l, focus, o) : recorded ? grid(recorded, null) : ""; };
    // `ended`: the run this page started, its POST's own answer once it has one (a rejection if it failed).
    const follow = async (job, ended = () => null) => {
      busy = true;
      go.disabled = true;
      let misses = 0;
      while (job.state === "running") {
        out.innerHTML = `<p class="sr-going"><span class="sr-bar"><i style="width:${Math.round(100 * job.done / Math.max(job.chats, 1))}%"></i></span>
          ${job.done} of ${job.chats} chats · ${job.seconds} s${job.preset !== preset ? ` · ${esc(job.label)}, started on another lesson` : ""}</p>`;
        await new Promise((r) => setTimeout(r, 1500));
        try {
          const last = await ended();
          job = last || await api(`/api/learn/evals/${job.id}`);
          misses = 0;
        } catch (e) {
          if (e.status === 404 && ++misses < 5) continue;  // not saved yet: the run is a second old
          out.innerHTML = oops(e); go.disabled = false; busy = false; return;
        }
      }
      busy = false;
      st = await api("/api/learn/evals").catch(() => st);
      p = st.presets[preset] || p;
      draw();
      if (job.preset === preset) { out.innerHTML = result(job, focus, o); recheck(el); window.Lesson?.tried?.("run", { preset, job: job.id, line: job.line, passed: job.passed, total: job.total }); }
    };
    go.addEventListener("click", async () => {
      go.disabled = true;
      out.innerHTML = `<p class="ls-wait">Starting…</p>`;
      // The page names the run, so it can follow it at once: on the hosted site the POST answers only when the
      // run is over (workshop/runs.py), on a laptop at once. Either way its answer ends the waiting.
      const id = [...crypto.getRandomValues(new Uint8Array(5))].map((b) => b.toString(16).padStart(2, "0")).join("");
      let ended = null, failed = null;
      const started = api("/api/learn/evals", json("POST", { preset, line, id })).then((j) => { ended = j; }, (e) => { failed = e; });
      await Promise.race([started, new Promise((r) => setTimeout(r, 1200))]);
      if (failed) { out.innerHTML = oops(failed); go.disabled = !p.ok; return; }
      await follow(ended || { id, state: "running", done: 0, chats: p.chats, seconds: 0, preset, line, label: p.label },
                   () => failed ? Promise.reject(failed) : ended && ended.state !== "running" ? ended : null);
    });
    // Back from Review (where "Turn into an eval case" makes the case your run needs): ask again. Another tab fires
    // visibilitychange; the same tab's ← Back to the lesson can bring the page back from the browser's cache (pageshow).
    const again = async () => {
      if (document.hidden || busy || !el.isConnected) return;
      st = await api("/api/learn/evals").catch(() => st);
      p = st.presets[preset] || p;
      if (st.running) follow(st.running); else draw();
    };
    document.addEventListener("visibilitychange", again);
    window.addEventListener("pageshow", (e) => { if (e.persisted) again(); });
    draw();
    if (st.running) follow(st.running);
  }

  window.SiteRuns = { article, run };
})();
