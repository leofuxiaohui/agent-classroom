// Code peeks on the unit pages. A lesson that names the agent's code, like <code>prompt_values()</code> in
// <code>agent/loop.py</code>, or a file on its own, like <code>business.yaml</code>, gets a chip for it: tap it and the
// real code opens right there, with its line numbers, read live from the file (/api/learn/code, workshop/learn.py).
// No unit marks anything up: this finds them. A name becomes a chip when a file it's in sits next to it
// ("X() in file", "file, X()", "file: X()", "file (X"). Without one, a name written with () or in CAPITALS gets the one
// file that has it (Penny's own code in agent/ first, when others share the name), and tools.available() or
// guardrails.drop_orders gets agent/tools.py or agent/guardrails.py. A file becomes a chip when it's one the server
// will open (the workshop's own code and docs: never .env or customer data).
// A file named next to a name stays plain: the name's peek says which file it's in. Buttons, links, labels, headings
// and code blocks are left alone. Names in Kai's answers get chips too. Ask Kai about this sends Kai the code with the
// question; the chat shows only the question (web/kai.js).
// The footer's words fit the unit: in Units 0 to 15 nobody needs to change code ("No coding needed"), so it says
// reading is enough; the Advanced units, 16 to 24, happen in your editor. Its buttons are the same in every unit: Open
// in VS Code (at that line) when the site runs on your own computer (the server sends the path only to localhost), and
// View on GitHub, the same lines in the course's public repo, for a file that's there. On a hosted site the student may
// have no copy yet, so "your own copy of the code" links the README's Quick start, which says how to get one.
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const SKIP = "button, a, pre, textarea, label, summary, h1, h2, h3, h4, .cp-peek, .ls-pre, .ag-pre";
  const NAME = /^(?:([a-z]\w*)\.)?(_?[A-Za-z]\w*)(\(\))?$/;  // [module.]name[()]
  const CAPS = /^[A-Z][A-Z0-9_]{3,}$/;
  const JOIN = /^\s*(in|,|:|\()\s*$/;
  const EDITOR = ["fix", "prove", "host", "connect", "voice", "vectors", "skills", "observe", "beyond"];  // Units 16 to 24 (a test checks it against the index)
  const inEditor = () => EDITOR.includes(location.pathname.split("/")[2]);
  let index = null;
  const files = () => (index ||= fetch("/api/learn/code").then((r) => (r.ok ? r.json() : { files: {} })).then((d) => d.files || {}).catch(() => ({})));

  // The <code> beside el with only a joiner between them ("in", a comma, a colon, an open bracket), or null.
  function beside(el, step) {
    let n = el[step], gap = "";
    while (n && n.nodeType === 3) { gap += n.textContent; n = n[step]; }
    return n && n.nodeName === "CODE" && JOIN.test(gap) ? n : null;
  }

  function chip(el, file, name) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "cp-chip"; b.dataset.file = file; if (name) b.dataset.name = name;
    b.setAttribute("aria-expanded", "false");
    b.title = name ? `Read ${name} in ${file}` : `Read ${file}`;
    b.innerHTML = `<code>${esc(el.textContent)}</code><span class="cp-car" aria-hidden="true">▸</span>`;
    el.replaceWith(b);
  }

  // A command or a name with dashes breaks only between its words, never inside --workers or
  // return-asks-before-acting: each word sits in a span that doesn't wrap. Copying it still gives the same text.
  function keep(c) {
    const t = c.textContent;
    if (c.children.length || !/\S[\s(-]|-\S/.test(t)) return;
    c.innerHTML = t.split(/(\s+)/).map((w) => (w.trim() && w.length <= 32 ? `<span class="cp-nb">${esc(w)}</span>` : esc(w))).join("");
  }

  async function scan(root) {
    const codes = [...root.querySelectorAll("code:not([data-cp])")].filter((c) => !c.closest(SKIP));
    if (!codes.length) return;
    codes.forEach((c) => { c.dataset.cp = "1"; keep(c); });
    const F = await files();
    const owners = (n) => Object.keys(F).filter((f) => F[f].includes(n));
    // The one file a name on its own means: the only one with it, else the only one in agent/ (Penny's code).
    const owner = (n, mod) => {
      let o = owners(n);
      if (mod) o = o.filter((f) => f.endsWith(`/${mod}.py`) || f === `${mod}.py`);
      if (o.length > 1) o = o.filter((f) => f.startsWith("agent/"));
      return o.length === 1 ? o[0] : "";
    };
    const plain = new Set();
    const named = [];
    for (const c of codes) {
      const m = c.textContent.trim().match(NAME);
      if (!m || F[c.textContent.trim()]) continue;
      const [, mod, name, call] = m;
      const near = mod ? null : [beside(c, "nextSibling"), beside(c, "previousSibling")].find((x) => x && F[x.textContent.trim()]?.includes(name));
      const file = near ? near.textContent.trim() : (mod || call || CAPS.test(name) ? owner(name, mod) : "");
      if (!file) continue;
      if (near) plain.add(near);
      named.push([c, file, name]);
    }
    for (const [c, file, name] of named) if (c.isConnected) chip(c, file, name);
    for (const c of codes) {
      const f = c.textContent.trim();
      if (F[f] && !plain.has(c) && c.isConnected) chip(c, f, "");
    }
  }

  // Where a peek opens: inside a list item or the Note, after a paragraph, or after a whole table.
  function place(b) {
    const li = b.closest("li, dd, .du-note"); if (li) return [li, "append"];  // a Note is a <p>: the peek goes in it
    const t = b.closest("table"); if (t) return [t, "after"];
    const p = b.closest("p"); if (p) return [p, "after"];
    return [b.closest("div") || b.parentElement, "append"];
  }

  // Kai reads up to 4,000 characters a message (server.py), the question included: a long function is cut, and says so.
  const clip = (src) => (src.length <= 3400 ? src : `${src.slice(0, 3400).replace(/\n[^\n]*$/, "")}\n# … cut here: the rest is in the file`);
  const lines = (src, from) => src.split("\n").map((l, i) => `<span class="cp-l" data-n="${from + i}">${esc(l) || " "}</span>`).join("\n");

  // View on GitHub: the same lines in the course's public repo, at the release this copy came from. The server sends
  // no link for a file the repo doesn't hold (one you made yourself), so that peek has none. It shows the GitHub mark and
  // GitHub ↗, short enough to stay on the file bar's line on a phone; its name says the whole thing (COURSE_SOP E9).
  const GH_MARK = '<svg class="cp-ghi" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z"/></svg>';
  const github = (d) => (d.github ? `<a class="cp-act cp-gh" href="${esc(d.github)}" target="_blank" rel="noopener" aria-label="View on GitHub"
        title="${esc(d.file)}${d.name ? `, lines ${d.start}–${d.end},` : ""} in the course's public repo, in a new tab">${GH_MARK}GitHub<span aria-hidden="true"> ↗</span></a>` : "");
  // Open in VS Code: that file at that line, in your own copy. Only your own computer gets a path, so a hosted site
  // never shows it. Another editor finds the file from the name and line the foot gives.
  const vscode = (d) => (d.path ? `<a class="cp-act" href="vscode://file${encodeURI(d.path.startsWith("/") ? d.path : `/${d.path}`)}:${d.start}"
        title="Opens VS Code at line ${d.start}, if you have it">Open in VS Code</a>` : "");
  // On a hosted site: the README's Quick start, in the same public repo, says how to get the code and run it.
  const QUICK = "#quick-start-about-5-minutes";  // its heading's anchor on GitHub (a test checks the README still has it)
  const copy = (d) => (d.github ? `<a href="${esc(d.github.split("/blob/")[0])}${QUICK}" target="_blank" rel="noopener"
        title="How to get the code and run it: the Quick start, in the course's public repo, in a new tab">your own copy of the code</a>` : "your own copy of the code");
  const acts = (...a) => (a.join("") ? `<span class="cp-acts">${a.join("")}</span>` : "");

  function foot(d) {
    const from = d.name ? `From <code>${esc(d.file)}</code>, line ${d.start} of ${d.total}.` : "The whole file.";
    const say = !inEditor() ? "Reading it is enough: changing code is optional, in Unit 16 (Fix it in code)."
      : d.path ? "To change it, open it in your editor." : `To change it, open <code>${esc(d.file)}</code> in ${copy(d)}.`;
    return `${from} ${say}${acts(vscode(d), github(d))}`;
  }

  // Marks on a peek a unit knows, so the lines its lesson talks about stand out. A unit lists them before any peek opens
  // (web/learn/marks.js has the course's; a unit with a live Try it keeps its own):
  //   (window.CP_MARKS ||= []).push({ file, name, when(box, chip), rows, key, top })
  // rows: [{ at: /the words where the mark starts/, k: its kind, n: a number, all: every line that has them,
  //   after: /a line/ (look only below it, up to a blank line), opt: may be missing, on: outlined (what decided the Try it),
  //   word: only the words at matches, not the rest of the line }].
  // A line is found by its words, never its number. If a row that isn't opt is missing, the code changed: it stays plain
  // rather than half marked. key: [{ k, n, sample, on, text }], shown above the code. top: /a line/ scrolled to the top, once.
  // rows and key can be functions, read each time: CodePeek.again(spec) marks the open peeks afresh after a Try it runs.
  const val = (x) => (typeof x === "function" ? x() : x) || [];
  function keyList(key) {
    const ul = document.createElement("ul");
    ul.className = "hv-key cp-key";
    ul.innerHTML = key.map((x) => `<li>${x.n ? `<i class="hv-n">${esc(x.n)}</i>` : ""}${x.sample != null
      ? `<mark class="hv-m${x.on ? " hv-on" : ""}" data-k="${x.k}">${esc(x.sample)}</mark> ` : ""}${esc(x.text)}</li>`).join("");
    return ul;
  }
  function markLine(span, k, n, at, on, word) {
    const t = span.dataset.plain ?? span.textContent, lead = t.match(/^\s*/)[0].length, got = t.slice(lead).match(at);
    const s = lead + Math.max(got ? got.index : 0, 0), body = word && got ? got[0] : t.slice(s).trimEnd(), rest = t.slice(s + body.length);
    span.dataset.plain = t;
    // the number sits in the indent's last 3 spaces, so the code doesn't move; mid-line it's added before the words
    const num = n ? `<i class="hv-n" aria-hidden="true">${n}</i>` : "", gap = n && s === lead && lead >= 3;
    const m = `<mark class="hv-m${on ? " hv-on" : ""}" data-k="${k}">${esc(body)}</mark>${esc(rest)}`;
    span.innerHTML = gap ? `${esc(t.slice(0, s - 3))}<span class="hv-gap">${num}</span>${m}` : `${esc(t.slice(0, s))}${num}${m}`;
  }
  function mark(box, s) {
    const pre = box.querySelector(".cp-src"); if (!pre) return;
    const rows = [...pre.querySelectorAll(".cp-l")], text = (r) => (r.dataset.plain ?? r.textContent).trim();
    for (const r of rows) if (r.dataset.plain != null) { r.textContent = r.dataset.plain; delete r.dataset.plain; }
    box.querySelector(".cp-key")?.remove();
    const hits = [];
    for (const w of val(s.rows)) {
      let pool = rows;
      if (w.after) {
        const i = rows.findIndex((r) => w.after.test(text(r)));
        pool = i < 0 ? [] : rows.slice(i + 1);
        const end = pool.findIndex((r) => !text(r)); if (end >= 0) pool = pool.slice(0, end);
      }
      const got = w.all ? pool.filter((r) => w.at.test(text(r))) : [pool.find((r) => w.at.test(text(r)))].filter(Boolean);
      if (!got.length && !w.opt) return;
      for (const r of got) hits.push([r, w]);
    }
    for (const [r, w] of hits) markLine(r, w.k, w.n, w.at, w.on, w.word);
    const key = val(s.key);
    if (key.length) pre.before(keyList(key));
    const top = s.top && rows.find((r) => s.top.test(text(r)));
    if (top && !box.__top) { box.__top = true; pre.scrollTop += top.getBoundingClientRect().top - pre.getBoundingClientRect().top - 4; }
  }
  // Code written into a lesson (a <pre>, not a peek) gets the same colours, on the words only:
  //   (window.CP_MARKS ||= []).push({ pre: "its first words", when(pre), rows: [{ at: /words/, k, opt }], key })
  // Every place a row's words are found is marked. If a row that isn't opt finds nothing, the code stays plain.
  function markPre(pre, s) {
    const t = pre.textContent, got = [];
    for (const w of val(s.rows)) {
      const re = new RegExp(w.at.source, w.at.flags.includes("g") ? w.at.flags : `${w.at.flags}g`);
      const found = [...t.matchAll(re)].filter((m) => m[0]);
      if (!found.length && !w.opt) return;
      for (const m of found) { const a = m.index, z = a + m[0].length; if (!got.some(([x, y]) => a < y && z > x)) got.push([a, z, w.k]); }
    }
    got.sort((p, q) => p[0] - q[0]);
    let out = "", i = 0;
    for (const [a, z, k] of got) { out += `${esc(t.slice(i, a))}<mark class="hv-m" data-k="${k}">${esc(t.slice(a, z))}</mark>`; i = z; }
    out += esc(t.slice(i));
    // lines: true, for code read line by line on a phone: each line is a block that wraps under its own indent
    // (COURSE_SOP F10), so a copy still gets one line each. A mark never spans a line. A line that opens a block (ends
    // in ":") wraps two levels in, so it never sits where its body does (PEP 8); any other wraps one (--hang).
    if (s.lines && !got.some(([a, z]) => t.slice(a, z).includes("\n"))) {
      out = out.split("\n").map((ln) => {
        const raw = ln.replace(/<[^>]+>/g, "");
        return `<span class="cp-ln" style="--in:${raw.match(/^ */)[0].length}ch${/:\s*$/.test(raw) ? "" : ";--hang:4ch"}">${ln || " "}</span>`;
      }).join("");
      pre.classList.add("cp-lines");
    }
    pre.innerHTML = out;
    pre.dataset.cpm = "1";
    const wrap = document.createElement("div");
    wrap.className = "cp-mk"; pre.before(wrap);
    const key = val(s.key); if (key.length) wrap.append(keyList(key));
    wrap.append(pre);
  }
  function pres() {
    const specs = (window.CP_MARKS || []).filter((s) => s.pre); if (!specs.length) return;
    for (const pre of document.querySelectorAll("#lesson pre:not([data-cpm])")) {
      if (pre.closest(".cp-peek")) continue;
      const t = pre.textContent.trim(), s = specs.find((x) => t.startsWith(x.pre) && (!x.when || x.when(pre)));
      if (s) markPre(pre, s);
    }
  }
  // A file bar: a snippet quoted from a real file says which, the way a peek's head does: the file, the function and its
  // first line, and View on GitHub (COURSE_SOP F24). A unit wraps the snippet:
  //   <div class="cp-file" data-file="agent/trace.py" data-name="span" data-note="trimmed"><pre class="ag-pre">…</pre></div>
  // The file shows at once; the line and the link come from /api/learn/code, so they're the file's own, never typed.
  // data-note says when the snippet isn't the function line for line ("trimmed"). A result or a sketch gets no bar.
  const fbars = new WeakSet();
  function bars() {
    for (const el of document.querySelectorAll(".cp-file[data-file]")) {
      if (fbars.has(el)) continue;
      fbars.add(el);
      const { file, name = "", note = "" } = el.dataset;
      const what = name ? `${/^[A-Z_]+$/.test(name) ? name : `${name}()`}` : "";
      const bar = document.createElement("div");
      bar.className = "cp-fbar";
      const draw = (d) => {
        const at = d?.start ? (name ? `, line ${d.start}` : "") : "";
        bar.innerHTML = `<span><b>${esc(file)}</b>${what ? ` <span class="cp-at">· ${note ? "from " : ""}${esc(what)}${at}</span>` : ""}${note ? ` <span class="cp-at">· ${esc(note)}</span>` : ""}</span>${d ? github(d) : ""}`;
      };
      draw(null);
      el.prepend(bar);
      fetch(`/api/learn/code?${new URLSearchParams({ file, name })}`).then((r) => (r.ok ? r.json() : null)).then((d) => d && draw(d)).catch(() => {});
    }
  }

  window.CodePeek = { again: (s) => document.querySelectorAll(".cp-peek").forEach((b) => { if (b.__marks === s) mark(b, s); }) };

  async function open(b) {
    const [host, how] = place(b);
    const was = host.__cp;
    if (was) { was.box.remove(); was.chip.setAttribute("aria-expanded", "false"); host.__cp = null; if (was.chip === b) return; }
    const box = document.createElement("div");
    box.className = "cp-peek"; box.setAttribute("role", "region");
    box.setAttribute("aria-label", `Code: ${b.dataset.name ? `${b.dataset.name} in ` : ""}${b.dataset.file}`);
    box.innerHTML = `<p class="cp-wait">Opening ${esc(b.dataset.file)}…</p>`;
    if (how === "after") host.after(box); else host.append(box);
    host.__cp = { box, chip: b };
    b.setAttribute("aria-expanded", "true");
    try {
      const q = new URLSearchParams({ file: b.dataset.file, name: b.dataset.name || "" });
      const r = await fetch(`/api/learn/code?${q}`);
      const d = await r.json();
      if (!r.ok) throw new Error(d.detail || `Couldn't open it (${r.status}).`);
      const what = d.name ? `${d.name}${/^[A-Z_]+$/.test(d.name) ? "" : "()"}` : d.file;
      const where = d.name ? `lines ${d.start}–${d.end}` : `${d.total} lines`;
      box.innerHTML = `<div class="cp-head"><span><b>${esc(d.file)}</b> <span class="cp-at">· ${where}</span></span>
          ${window.Kai ? `<button type="button" class="cp-kai">Ask Kai<span class="cp-more"> about this</span></button>` : ""}
          <button type="button" class="cp-x" aria-label="Close the code">✕</button></div>
        <pre class="cp-src" tabindex="0"><code>${lines(d.source, d.start)}</code></pre>
        <div class="cp-foot">${foot(d)}</div>`;
      box.querySelector(".cp-x").addEventListener("click", () => { open(b); b.focus(); });
      box.querySelector(".cp-kai")?.addEventListener("click", () => window.Kai.ask(
        `Walk me through ${what}${d.name ? ` in ${d.file}` : ""} in plain words: what does it do, and why is it there?`,
        { context: `The code the student is looking at, ${d.file} ${where}:\n\`\`\`\n${clip(d.source)}\n\`\`\`` }));
      // A page can add to a peek it knows (Unit 16 marks the loop's four parts in run_turn()), or list its marks.
      for (const s of window.CP_MARKS || []) {
        if (s.file === d.file && (s.name || "") === (d.name || "") && (!s.when || s.when(box, b))) { box.__marks = s; mark(box, s); }
      }
      document.dispatchEvent(new CustomEvent("cp:open", { detail: { box, file: d.file, name: d.name || "" } }));
    } catch (err) {
      box.innerHTML = `<p class="ls-err">${esc(err.message)}</p>`;
    }
  }

  document.addEventListener("click", (e) => { const b = e.target.closest(".cp-chip"); if (b) { e.preventDefault(); open(b); } });
  let queued = false;
  const later = () => { if (queued) return; queued = true; requestAnimationFrame(() => { queued = false; scan(document.body); pres(); bars(); }); };
  new MutationObserver(later).observe(document.body, { childList: true, subtree: true });
  later();
})();
