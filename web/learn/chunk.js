/* Full chunk: a lesson that lists chunks by their heading lets you open each one to its whole text.
   A row puts in Chunk.button({article or title, section, q}); a tap opens the chunk right under its row, as the
   index keeps it (/api/learn/chunk), with the question's words marked, the same way the search reads them.
   Its article's name links to the article on the store's help center, in a new tab; a members-only article has no
   public page, so its name stays plain. One chunk is open at a time in a list, so a phone's list stays short. A table row opens a row under it that
   spans the table; a list item opens inside itself; any other row opens a box after it. */
(() => {
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const got = {};
  let n = 0;

  // The button a row shows. article is the slug; title stands in where a recorded row keeps only the article's title.
  function button({ article = "", title = "", section = "", q = "" }) {
    const id = `ls-chunk-${++n}`;
    return `<button type="button" class="ls-chunk" aria-expanded="false" aria-controls="${id}" data-chunk-article="${esc(article)}" data-chunk-title="${esc(title)}" data-chunk-section="${esc(section)}" data-chunk-q="${esc(q)}">Full chunk</button>`;
  }

  // A word is marked when the search would count it: lowercased, a plural's "s" off (agent/knowledge.py tokenize).
  const stem = w => { w = w.toLowerCase(); return w.length > 3 && w.endsWith("s") ? w.slice(0, -1) : w; };
  const mark = (text, terms) => text.split(/([A-Za-z0-9]+)/).map((part, i) =>
    i % 2 && terms.has(stem(part)) ? `<mark>${esc(part)}</mark>` : esc(part)).join("");

  function panel(c, q, id) {
    const terms = new Set(c.terms);
    const found = [...terms].filter(t => `${c.title} ${c.section} ${c.text}`.toLowerCase().split(/[^a-z0-9]+/).some(w => stem(w) === t));
    const key = !q ? "" : found.length
      ? `<p class="ls-chunk-key">Words from the question are marked: ${found.map(t => `<mark>${esc(t)}</mark>`).join(" ")}</p>`
      : `<p class="ls-chunk-key">No word from the question is in this chunk${terms.size ? ` (${[...terms].map(esc).join(", ")})` : ""}.</p>`;
    return `<div class="ls-chunk-box" id="${id}"><blockquote>${c.section === "Overview" ? "" : `<h5>${mark(c.section, terms)}</h5>`}<p>${mark(c.text, terms)}</p>`
      + `<small>From the article ${c.audience || !c.article ? mark(c.title, terms) : `<a href="/articles/${encodeURIComponent(c.article)}" target="_blank" rel="noopener">${mark(c.title, terms)}</a>`}${c.audience ? ` · for ${esc(c.audience)} accounts only` : ""}</small></blockquote>${key}</div>`;
  }

  // A table keeps its columns where they were when a chunk opens under a row: their widths, as shares of the table,
  // become a colgroup and the table lays out fixed, so the numbers beside the next row don't move.
  function pin(table) {
    if (!table || table.querySelector("colgroup.ls-chunk-cols")) return;
    const row = table.tHead?.rows[0] || table.rows[0], all = table.getBoundingClientRect().width;
    if (!row || !all) return;
    table.insertAdjacentHTML("afterbegin", `<colgroup class="ls-chunk-cols">${[...row.cells].map(c => `<col style="width:${(c.getBoundingClientRect().width / all * 100).toFixed(2)}%">`).join("")}</colgroup>`);
    table.style.tableLayout = "fixed";
  }

  const hostOf = btn => btn.closest("[data-chunk-host], tr, li") || btn.parentElement;
  function close(btn) {
    btn.setAttribute("aria-expanded", "false");
    const box = document.getElementById(btn.getAttribute("aria-controls"));
    (box?.closest(".ls-chunk-row") || box)?.remove();
  }

  async function open(btn) {
    const host = hostOf(btn), id = btn.getAttribute("aria-controls"), d = btn.dataset;
    host.parentElement?.querySelectorAll(".ls-chunk[aria-expanded=true]").forEach(b => b !== btn && close(b));
    btn.setAttribute("aria-expanded", "true");
    const key = new URLSearchParams({ article: d.chunkArticle, title: d.chunkTitle, section: d.chunkSection, q: d.chunkQ }).toString();
    let c = got[key];
    if (!c) {
      try {
        const r = await fetch(`/api/learn/chunk?${key}`);
        c = got[key] = r.ok ? await r.json() : { error: true };
      } catch { c = { error: true }; }
    }
    if (btn.getAttribute("aria-expanded") !== "true" || document.getElementById(id)) return;  // closed again, or already open
    const html = c.error ? `<div class="ls-chunk-box" id="${id}"><p class="ls-chunk-key">This chunk isn't in the help center any more.</p></div>` : panel(c, d.chunkQ, id);
    if (host.tagName === "TR") pin(host.closest("table"));
    if (host.tagName === "TR") host.insertAdjacentHTML("afterend", `<tr class="ls-chunk-row"><td colspan="${host.cells.length}">${html}</td></tr>`);
    else if (host.tagName === "LI" || host.hasAttribute("data-chunk-host")) host.insertAdjacentHTML("beforeend", html);
    else host.insertAdjacentHTML("afterend", html);
  }

  document.addEventListener("click", e => {
    const btn = e.target.closest?.(".ls-chunk");
    if (!btn) return;
    e.preventDefault();
    btn.getAttribute("aria-expanded") === "true" ? close(btn) : open(btn);
  });

  window.Chunk = { button };
})();
