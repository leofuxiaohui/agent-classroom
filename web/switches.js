// The switches: turn a part of the agent off (knowledge, tools, guardrails...), ask the same question
// in the chat, and compare the two traces. They live on the Agent page (/agent#switches).
// Switches.panel(el) draws the controls; Switches.banner(el) draws the "you changed ..." strip any page can show.
// Both post to /api/config and tell the chat widget (event "switches-changed").
// Each row links the lesson that teaches it (cfg.learn, from workshop/learn.py SWITCH_LESSONS), and that lesson's
// Takeaway links back here: /agent#sw-max_steps scrolls to the Max steps row and lights it.
// Two switches share one row, Prompt: instructions (the full playbook, or one generic line) and prompt (your prompt B
// from Unit 1's Compare prompts, which that page keeps in this browser as cp-prompt-b). The switches the Advanced
// units teach (Search, Skills, Model) wait in a closed fold under the rest; a link to one of them opens it.
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const HELP = {
    knowledge: ["Knowledge", "Context: can it search the help center?"],
    tools: ["Tools", "Can it look up orders, start returns, hand off?"],
    guardrails: ["Guardrails", "In code: safety, secrets and return rules"],
    instructions: ["Prompt", "Context: the standing instructions the model gets first"],
    page_context: ["Page", "Context: does it know which shop page the customer has open?"],
    search: ["Search", "Context: find help by keywords, by meaning (vectors) or both"],
    skills: ["Skills", "Context: keep know-how out of the prompt until she loads it"],
    max_steps: ["Max steps", "In code: most model calls per message"],
    model: ["Model", "Penny runs on one model, set in .env (LLM_MODEL)"],
    prompt: ["Prompt", "Context: the standing instructions the model gets first"],
  };
  const LATER = ["search", "skills", "model"];  // taught in the Advanced units: in the fold
  const mine = () => { try { return localStorage.getItem("cp-prompt-b") || ""; } catch { return ""; } };
  const panels = [], banners = [];

  async function post(url, body) {
    const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
    return r.json();
  }
  const set = async (body) => draw(await post("/api/config", body));
  const reset = async () => draw(await post("/api/config/reset"));

  // Say plainly when the assistant isn't the finished agent, so a switch left off doesn't confuse the next test.
  function describe(cfg) {
    return cfg.changed.map((k) => {
      const v = cfg.switches[k];
      const name = (HELP[k] || [k])[0].toLowerCase();
      if (k === "instructions") return "prompt: one generic line";
      if (k === "prompt") return cfg.switches.instructions ? "prompt: yours from Unit 1" : null;
      return typeof v === "boolean" ? `${name} ${v ? "on" : "off"}` : `${name} ${v || "default"}`;
    }).filter(Boolean);
  }

  function drawBanner(el, cfg) {
    el.hidden = !cfg.changed.length;
    el.innerHTML = cfg.changed.length ? `<span>⚠ You changed: <b>${esc(describe(cfg).join(", "))}</b>. The assistant in the chat isn't the finished agent right now.
      ${location.pathname === "/agent" ? "" : '<a href="/agent#switches">See the switches</a>.'} (Evals in the terminal ignore these switches.)</span>
      <button type="button" data-sw-reset>Reset to finished agent</button>` : "";
  }

  // A lesson's title starts with its emoji ("🛑 Loop limit"); the switch's link keeps only the words, to stay short.
  const plain = (t) => t.replace(/^[^\p{L}\p{N}]+/u, "");

  // The Prompt row: which prompt she gets, from the two switches behind it.
  function promptControl(cfg) {
    const { instructions, prompt } = cfg.switches, b = mine();
    const now = !instructions ? "line" : prompt ? "mine" : "full";
    const opts = [["full", "Penny's full prompt"], ["mine", "Your Unit 1 prompt"], ["line", "One generic line"]];
    return `<span class="sw-pick"><select data-prompt aria-label="Which prompt">${opts.map(([v, name]) =>
      `<option value="${v}" ${v === now ? "selected" : ""} ${v === "mine" && !b && now !== "mine" ? "disabled" : ""}>${name}</option>`).join("")}</select>${b || now === "mine" ? ""
      : `<small class="sw-need">Your Unit 1 prompt: make a prompt B in <a href="/learn/prompt#playground">Compare prompts</a> first</small>`}</span>`;
  }

  function row(k, v, cfg) {
    const [label, help] = HELP[k] || [k, ""];
    let control;
    if (k === "instructions") control = promptControl(cfg);
    else if (typeof v === "boolean") control = `<input type="checkbox" role="switch" data-k="${k}" aria-label="${esc(label)}" ${v ? "checked" : ""}>`;
    // One model here, with no picker: comparing models is Unit 17's job (the Learn it link). A model left set from
    // before shows with a button back to the default.
    else if (k === "model") control = `<span class="sw-fixed"><code>${esc(v || cfg.default_model)}</code>${v && v !== cfg.default_model
      ? ` <button type="button" data-model-reset>Use ${esc(cfg.default_model)}</button>` : ""}</span>`;
    else if (k === "search") control = `<span class="sw-pick"><select data-k="search" aria-label="Search">${[["keywords", "keywords"], ["vectors", "vectors (meaning)"], ["hybrid", "hybrid (both)"]].map(([m, name]) =>
      `<option value="${m}" ${m === v ? "selected" : ""} ${m !== "keywords" && !cfg.vectors ? "disabled" : ""}>${name}</option>`).join("")}</select>${cfg.vectors ? "" : `<small class="sw-need">Vectors need <code>uv sync --extra vectors</code></small>`}</span>`;
    else control = `<input type="number" min="1" max="12" style="width:56px" data-k="${k}" aria-label="${esc(label)}" value="${esc(v)}">`;
    const l = (cfg.learn || {})[k];
    const learn = l ? `<a class="sw-learn" href="${esc(l.href)}">Learn it: Unit ${l.unit} · ${esc(plain(l.title))} <span aria-hidden="true">→</span></a>` : "";
    return `<div class="sw" id="sw-${k}"><div><b class="sw-name">${label}</b><small>${help}</small>${learn}</div>${control}</div>`;
  }

  function drawPanel(el, cfg) {
    const all = Object.entries(cfg.switches).filter(([k]) => k !== "prompt");  // prompt shares the Prompt row
    const later = all.filter(([k]) => LATER.includes(k)), wasOpen = el.querySelector(".sw-more")?.open;
    el.innerHTML = all.filter(([k]) => !LATER.includes(k)).map(([k, v]) => row(k, v, cfg)).join("")
      + (later.length ? `<details class="sw-more"${wasOpen || later.some(([k]) => cfg.changed.includes(k)) ? " open" : ""}><summary>More switches, from the Advanced units (${later.length})</summary>${later.map(([k, v]) => row(k, v, cfg)).join("")}</details>` : "")
      + `<p><button type="button" data-sw-reset>Reset to finished agent</button></p>`;
  }

  // /agent#sw-<switch>, from a lesson: bring that row into view and light it for a moment. Again after "Look around
  // anyway" on a page that isn't open yet (web/xp.js scrolls to the top), and when the hash changes.
  function goTo() {
    const id = location.hash === "#sw-prompt" ? "sw-instructions" : location.hash.slice(1);  // both live in the Prompt row
    const row = /^#sw-\w+$/.test(location.hash) && document.getElementById(id);
    if (!row || row.closest(".is-later")) return;
    const fold = row.closest("details.sw-more"); if (fold) fold.open = true;
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    row.scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" });
    row.classList.remove("is-here"); void row.offsetWidth; row.classList.add("is-here");
    row.tabIndex = -1; row.focus({ preventScroll: true });  // the row, not its control: a phone would open its keyboard
  }
  window.addEventListener("hashchange", goTo);
  document.addEventListener("click", (e) => { if (e.target.closest("#later-peek")) setTimeout(goTo, 50); });

  let first = true;
  function draw(cfg) {
    panels.forEach((el) => drawPanel(el, cfg));
    if (first && panels.length) { first = false; requestAnimationFrame(goTo); }
    banners.forEach((el) => drawBanner(el, cfg));
    window.dispatchEvent(new CustomEvent("switches-changed", { detail: cfg }));
    return cfg;
  }
  const load = () => fetch("/api/config").then((r) => r.json()).then(draw);

  function watch(el) {
    el.addEventListener("click", (e) => {
      if (e.target.closest("[data-sw-reset]")) reset();
      else if (e.target.closest("[data-model-reset]")) set({ model: "" });
    });
    el.addEventListener("change", (e) => {
      const p = e.target.closest("[data-prompt]");
      if (p) return set({ full: { instructions: true, prompt: "" }, mine: { instructions: true, prompt: mine() }, line: { instructions: false, prompt: "" } }[p.value]);
      const t = e.target.closest("[data-k]");
      if (t) set({ [t.dataset.k]: t.type === "checkbox" ? t.checked : t.type === "number" ? Number(t.value) : t.value });
    });
  }

  window.Switches = {
    panel(el) { panels.push(el); watch(el); return load(); },
    banner(el) { banners.push(el); watch(el); return load(); },
    reset,  // the chat's strip on the Agent page resets from the bench (web/widget.js)
  };
})();
