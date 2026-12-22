// Kai, inside the lesson: three ways to ask your coach about what's in front of you, without retyping it.
// The lesson card (.du-card on /learn/<unit>) and the Agent page's own parts (.ag-main on /agent, Unit 7); Kai itself
// is web/kai.js, and these call window.Kai.
//  A. Select words in a lesson (its Read, Try it or Takeaway, not a check) or on the Agent page (not its final check)
//     and a pill offers Ask Kai (the words go over Kai's box and you type the question), Explain simpler and Give an
//     example (each sent at once).
//  E. The open step of a trace (a waterfall row) gets Kai's round face at its right end: Kai is told the step's kind,
//     name, time and tokens.
//  F. Words Kai can explain: glossary words you've already met, and its setup and code words (git, JSON), from
//     window.UNIT_TERMS (server.py), dotted where a lesson first uses them: at most three in its Read and Takeaway, and
//     three in its Try it. The Read and the Try it dot only words this unit doesn't teach, so they give nothing away; the
//     Takeaway, which shows after the Try it, may dot this unit's too. The Try it is dotted again each time it redraws.
//     A tap shows the meaning and "Ask Kai". The course's own words (the dice) are dotted too, from Unit 1 on, and
//     their card names the pro term first (temperature): GLOSSARY.md's "In the course:".
// What you asked about goes to Kai as context, as a code peek's code does (web/learn/code.js): Kai reads it with the
// question; the chat shows your question, with the words you picked quoted over it.
(() => {
  const AGENT = document.body.classList.contains("agent");
  if (!document.body.classList.contains("learn") && !AGENT) return;
  const root = () => document.querySelector(AGENT ? ".ag-main" : ".du-card");
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const face = () => (window.face ? window.face("Kai", { size: "xs" }) : "");
  const clip = (t, n) => (t.length > n ? t.slice(0, n - 1).trimEnd() + "…" : t);
  const plain = (t) => String(t || "").replace(/\s+/g, " ").trim();
  const lesson = () => plain(document.querySelector(".du-card h2")?.textContent).replace(/^Lesson \d+:\s*/, "");
  const where = () => `the lesson "${lesson()}" in the unit "${document.title.replace(/\s*·.*$/, "")}"`;
  // On the Agent page, the part the words are in ("2. Follow one message through every part").
  const part = (el) => plain(el.closest("section")?.querySelector("h3")?.textContent).replace(/^\d+\.\s*/, "");
  const onAgent = (el) => `the Agent page (${plain(document.getElementById("ag-kicker")?.textContent) || "Unit 7"})${part(el) ? `, in its part "${part(el)}"` : ""}`;
  const kai = (text, opts) => window.Kai && window.Kai.ask(text, opts);
  const touch = matchMedia("(pointer: coarse)").matches;

  // ---- A. select, then ask ----
  const pill = Object.assign(document.createElement("div"), { className: "ka-pill", hidden: true });
  pill.setAttribute("role", "toolbar"); pill.setAttribute("aria-label", "Ask Kai about the words you selected");
  pill.innerHTML = `${face()}<button type="button" data-do="ask">Ask Kai</button><i></i>`
    + `<button type="button" data-do="simpler">Explain simpler</button><i></i><button type="button" data-do="example">Give an example</button>`;
  document.body.append(pill);
  let picked = null;  // { words, block }
  const NOT = "input, textarea, select, button, .du-check, .du-play, .du-foot, .du-steps, .ka-pill, .ka-pop, .ka-ask, #quiz";
  // The first and last text a selection really holds. A triple-click selects a whole line, and its range often ends
  // at the start of whatever comes next (a button, the quick check), so the range's own ends can't say where it is.
  function ends(r) {
    const top = r.commonAncestorContainer.nodeType === 1 ? r.commonAncestorContainer : r.commonAncestorContainer.parentElement;
    if (r.startContainer === r.endContainer && r.startContainer.nodeType === 3) return [top, top];
    let first = null, last = null;
    const walk = document.createTreeWalker(top, NodeFilter.SHOW_TEXT);
    for (let n; (n = walk.nextNode());) {
      if (!r.intersectsNode(n)) continue;
      const from = n === r.startContainer ? r.startOffset : 0, to = n === r.endContainer ? r.endOffset : n.length;
      if (!n.textContent.slice(from, to).trim()) continue;
      first ||= n.parentElement; last = n.parentElement;
    }
    return [first, last];
  }
  function selection() {
    const sel = getSelection();
    if (!sel || sel.isCollapsed || !sel.rangeCount) return null;
    const r = sel.getRangeAt(0), card = root();
    const [a, b] = ends(r);
    if (!card || !a || !b || !card.contains(a) || !card.contains(b) || a.closest(NOT) || b.closest(NOT)) return null;
    const words = plain(sel.toString());
    if (words.length < 3 || !/[a-z]{2}/i.test(words)) return null;
    const blk = AGENT ? "" : a.closest("[data-blk]")?.dataset.blk || "lesson";
    return { words: clip(words, 600), block: blk, at: AGENT ? onAgent(a) : where(), rect: r.getBoundingClientRect() };
  }
  function place() {
    const s = selection();
    if (!s) { pill.hidden = true; picked = null; return; }
    picked = s; pill.hidden = false;
    const w = pill.offsetWidth, h = pill.offsetHeight, gap = 10;
    const card = root().getBoundingClientRect();  // inside the lesson card (the Agent page's parts), not over the side nav
    const lo = Math.max(8, card.left + 12), hi = Math.min(innerWidth - 8, card.right - 12) - w;
    const left = hi < lo ? Math.max(8, (innerWidth - w) / 2) : Math.min(hi, Math.max(lo, s.rect.left + s.rect.width / 2 - w / 2));
    // Above the words on a laptop; under them on a phone, where the phone's own Copy menu sits above.
    let top = touch || s.rect.top - h - gap < 8 ? s.rect.bottom + gap : s.rect.top - h - gap;
    // Not under the bar at the foot of the lesson (Continue, Go to the check), which stays on screen.
    const floor = Math.min(innerHeight, document.querySelector(".du-foot")?.getBoundingClientRect().top ?? innerHeight);
    if (top + h > floor - 8 && s.rect.top - h - gap > 8) top = s.rect.top - h - gap;
    pill.style.left = `${left + scrollX}px`; pill.style.top = `${top + scrollY}px`;
  }
  let t = 0;
  const later = () => { clearTimeout(t); t = setTimeout(place, touch ? 350 : 120); };
  document.addEventListener("selectionchange", later);
  addEventListener("resize", () => { if (!pill.hidden) place(); });
  pill.addEventListener("mousedown", (e) => e.preventDefault());  // keep the selection while you press a button
  pill.addEventListener("click", (e) => {
    const b = e.target.closest("[data-do]"); if (!b || !picked) return;
    const { words, block, at } = picked;
    const context = `The student selected these words ${block ? `in the ${block} of` : "on"} ${at}, and is asking about them: "${words}"`;
    if (b.dataset.do === "ask") window.Kai?.quote(words, { context });
    else kai(b.dataset.do === "simpler" ? "Explain this more simply." : "Give me an example of this.", { quote: words, context });
    getSelection().removeAllRanges(); pill.hidden = true; picked = null;
  });

  // ---- E. ask about this step ----
  function spanContext(row) {
    const kind = plain(row.querySelector(".wf-kind")?.textContent);
    const name = plain([...row.querySelector(".wf-name").childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(""));  // one name, split only by <wbr>s
    const ms = row.querySelector(".wf-ms"), note = plain(ms?.querySelector("small")?.textContent);
    const time = plain([...(ms?.childNodes || [])].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(" "));
    const who = row.querySelector(".wf-who.model") ? "the model" : row.querySelector(".wf-who.code") ? "the agent's own code" : "";
    return { label: `${kind}: ${name}`, context: `The student opened one step (span) of a trace in ${where()}. Its kind: ${kind}. `
      + `Its name: ${name}. It took ${time || "no time"}${note ? `; ${note}` : ""}.${who ? ` It was run by ${who}.` : ""}` };
  }
  // Kai's face alone, at the right end of the open row of each waterfall (it follows the row in the page, not inside it,
  // since the row is a button of its own). Its name says what it does.
  const ROUND = `<button type="button" class="ka-ask ka-round" data-ka-on="span" aria-label="Ask Kai about this step" title="Ask Kai about this step">${face()}</button>`;
  const fit = (b) => { const row = b.previousElementSibling; b.style.top = `${row.offsetTop + (row.offsetHeight - b.offsetHeight) / 2}px`; };
  function buttons(card) {
    const want = new Set(card.querySelectorAll(".wf-row.open"));
    for (const b of card.querySelectorAll(".ka-ask[data-ka-on]")) if (!want.has(b.previousElementSibling)) b.remove();
    for (const el of want) if (!el.nextElementSibling?.matches(".ka-ask")) { el.insertAdjacentHTML("afterend", ROUND); tidied.add(el.nextElementSibling); }
    card.querySelectorAll(".ka-round").forEach(fit);
  }
  // A row grows when its words wrap (a phone, a narrower window): center the face on it again.
  const refit = new ResizeObserver(() => document.querySelectorAll(".du-card .ka-round").forEach(fit));
  document.addEventListener("click", (e) => {
    const b = e.target.closest(".du-card .ka-ask[data-ka-on]"); if (!b) return;
    e.stopPropagation();
    const s = spanContext(b.previousElementSibling);
    kai("What happened in this step, and why does it matter?", { quote: s.label, context: s.context });
  }, true);

  // ---- F. words Kai can explain ----
  const TERMS = (window.UNIT_TERMS || []).slice().sort((a, b) => b.word.length - a.word.length);
  // What this file adds to a lesson (a dotted word, the words split around it, a step's Ask Kai) isn't news: lesson.js's
  // follow never scrolls to it (UAT row 210).
  const tidied = (window.__duTidied ||= new WeakSet());
  // Never inside a control, a file bar (.cp-fbar), a line to copy or type (.ls-say), a chat bubble (the model's or a customer's words),
  // words quoted from a help article (a chunk in a blockquote, or .ls-quoted: there "temperature" is a sensor's, not the model's) or anything you click.
  const MOST = 3, SKIP = "a, code, kbd, pre, button, svg, blockquote, .ls-quoted, .du-keys, .ka-term, .ls-from, .cp-fbar, h1, h2, h3, h4, label, summary, " +
    "textarea, select, [role=button], [tabindex]:not([tabindex='-1']), [draggable=true], .ls-say, .ls-chat, .ls-msgs, .ls-reply, [class*='-msg'], [class*='-bub'], [class*='-chat']";
  const TRY = '[data-blk="Try it"]';
  const reOf = (w) => new RegExp(`(^|[^\\w-])(${w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?:e?s)?)(?![\\w-])`, /^[A-Z ]+$/.test(w) && w.length > 1 ? "" : "i");
  // Dot up to `most` words in root that pass may() and aren't in used, each at its first use. Returns how many.
  function mark(root, may, used, most) {
    let n = 0;
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, { acceptNode: (t) => (t.parentElement.closest(SKIP) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT) });
    const texts = []; for (let t; (t = walk.nextNode());) texts.push(t);
    for (let i = 0; i < texts.length && n < most; i++) {
      const node = texts[i];
      let best = null;
      for (const term of TERMS) {
        if (used.has(term.word) || !may(term)) continue;
        const m = reOf(term.word).exec(node.textContent);
        if (m && (!best || m.index < best.m.index)) best = { term, m };
      }
      if (!best) continue;
      // The earliest term in this text: the words before it hold none.
      const at = best.m.index + best.m[1].length, word = best.m[2];
      const rest = node.splitText(at); rest.textContent = rest.textContent.slice(word.length);
      // A span, not a button, so a term of three words still wraps at the end of a line like the words around it.
      const btn = Object.assign(document.createElement("span"), { className: "ka-term", textContent: word, tabIndex: 0 });
      btn.dataset.term = best.term.word; btn.setAttribute("role", "button"); btn.setAttribute("aria-haspopup", "dialog"); btn.setAttribute("aria-expanded", "false");
      rest.before(btn); used.add(best.term.word); n++;
      tidied.add(node); tidied.add(rest); tidied.add(btn);
      texts.splice(i + 1, 0, rest);  // the words after it may hold another one
    }
    return n;
  }
  const taught = (t) => !t.now;
  // Rarer words first, then the ones on most pages (token, trace: "often", from server.py) with the room that's left.
  const KINDS = [(t) => !t.often, (t) => t.often];
  function dot(card) {
    const read = card.querySelector(".ls-body"), note = card.querySelector(".du-note"), tries = [...card.querySelectorAll(TRY)];
    if (!read) return;
    const used = new Set([...card.querySelectorAll(".ka-term")].map((e) => e.dataset.term));
    if (!read.dataset.kaDone) {  // once a lesson: the Read, then the Try it as it is, then the Takeaway
      read.dataset.kaDone = "1";
      let left = MOST, had = 0;  // the Read and the Takeaway share three; the Try it has its own three
      for (const kind of KINDS) {
        left -= mark(read, (t) => taught(t) && kind(t), used, left);
        for (const t of tries) had += mark(t, (w) => taught(w) && kind(w), used, MOST - had);
        if (note) left -= mark(note, kind, used, left);
      }
      return;
    }
    // A Try it redraws its parts as you use it: dot what's new, up to three, never a word dotted elsewhere in the lesson.
    let have = tries.reduce((k, t) => k + t.querySelectorAll(".ka-term").length, 0);
    for (const kind of KINDS) for (const t of tries) if (have < MOST) have += mark(t, (w) => taught(w) && kind(w), used, MOST - have);
  }
  const pop = Object.assign(document.createElement("div"), { className: "ka-pop", hidden: true });
  pop.setAttribute("role", "dialog"); pop.setAttribute("aria-label", "What this word means");
  document.body.append(pop);
  let popFor = null;
  function shut() { if (popFor) popFor.setAttribute("aria-expanded", "false"); pop.hidden = true; popFor = null; }
  function openPop(btn) {
    const term = TERMS.find((x) => x.word === btn.dataset.term); if (!term) return;
    if (popFor === btn) return shut();
    shut(); popFor = btn; btn.setAttribute("aria-expanded", "true");
    pop.innerHTML = `<p class="ka-pop-h"><b>${esc(btn.textContent)}</b><small>${term.n == null ? "A setup and code word" : term.now ? "In this unit" : `From Unit ${term.n} · ${esc(term.unit)}`}</small></p>
      ${term.pro ? `<p class="ka-pro">The field calls it <b>${esc(term.pro.toLowerCase())}</b>.</p>` : ""}<p>${esc(term.meaning)}</p><button type="button" class="ka-ask" data-ka-more>${face()}Ask Kai</button>`;
    pop.hidden = false;
    const r = btn.getBoundingClientRect(), w = pop.offsetWidth, h = pop.offsetHeight;
    const left = Math.max(8, Math.min(innerWidth - w - 8, r.left + r.width / 2 - w / 2));
    const top = r.bottom + 8 + h > innerHeight - 8 && r.top - h - 8 > 8 ? r.top - h - 8 : r.bottom + 8;
    pop.style.left = `${left + scrollX}px`; pop.style.top = `${top + scrollY}px`;
    pop.querySelector("button").focus({ preventScroll: true });
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest(".ka-term");
    if (b) { e.preventDefault(); return openPop(b); }
    if (e.target.closest("[data-ka-more]") && popFor) {
      const term = TERMS.find((x) => x.word === popFor.dataset.term), word = plain(popFor.textContent), line = plain(popFor.closest("p, li")?.textContent);
      shut();
      return kai(`What does "${word}" mean, and how does it fit this lesson?`, { quote: clip(line, 220),
        context: `The student tapped the word "${word}" in ${where()}, in this sentence: "${clip(line, 400)}". The glossary says: ${term?.meaning || ""}` });
    }
    if (!e.target.closest(".ka-pop")) shut();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && popFor) { const b = popFor; shut(); b.focus(); }
    const t = e.target.closest?.(".ka-term");
    if (t && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); openPop(t); }
  });
  addEventListener("resize", shut);
  addEventListener("hashchange", shut);

  // A lesson is drawn again each time you open it (web/learn/lesson.js), and a Try it redraws its parts as you use it.
  let queued = false;
  const tick = () => { queued = false; const card = document.querySelector(".du-card"); if (card) { dot(card); buttons(card); refit.observe(card); } };
  if (AGENT) return;  // the Agent page gets the pill alone: no dotted words, no step buttons
  new MutationObserver(() => { if (!queued) { queued = true; requestAnimationFrame(tick); } })
    .observe(document.getElementById("app") || document.body, { childList: true, subtree: true });
  tick();
})();
