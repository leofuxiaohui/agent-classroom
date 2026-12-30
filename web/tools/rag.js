// The RAG simulator at /tools/rag (workshop/rag_sim.py serves it). Everything but the model runs here: chunking, keyword
// search, hybrid fusion and the prompt, the same way Penny's agent/knowledge.py does it. Embeddings for the sample
// questions ship in rag_data.json; a typed question or pasted text is embedded by the server. Send plays a recorded
// answer when one exists (rag_answers.json, free) and asks the model live otherwise, capped per visitor a day.
(() => {
"use strict";
const $ = id => document.getElementById(id);
const main = $("rs");
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
const TOPIC_HEX = ["#3f7cc4", "#c4507a", "#2f9a66", "#c98a12"];

// ---- Penny's search, as agent/knowledge.py runs it (tests/test_rag_sim.py checks STOP against it) ----------------
const STOP = new Set(("a an and are as at be but by can do does for from how i if in is it its my of on or so that the this to " +
  "was what when where which who why will with you your me we our not no").split(" "));
const tokenize = t => (t.toLowerCase().match(/[a-z0-9]+/g) || []).filter(w => !STOP.has(w)).map(w => w.length > 3 && w.endsWith("s") ? w.slice(0, -1) : w);
const words = body => body.replace(/^#+ /gm, "").split(/\s+/).filter(Boolean);
const RULES_ON = "You answer questions for Copper Pot, a home and kitchen store.\nUse only the help articles below. If they don't answer the question, say you don't know and offer to connect the customer with a person.\nCite the articles you use, like [1]. Keep it short.";
const RULES_OFF = "You answer questions for Copper Pot, a home and kitchen store.\nCite the articles you use, like [1]. Keep it short.";
const NO_SEARCH = "You answer questions for Copper Pot, a home and kitchen store.\nKeep it short.";
const DEPTH = 20, RRF_K = 60;
const MAX_LABEL = 160, MAX_PART = 3000, MAX_TEXTS = 500;  // what the server takes (workshop/rag_sim.py)
const IDK = /don[’']t know|don[’']t have|not sure|no information/i;
// a reply that only asks back: every sentence a question or an offer to help ("kettle", "care"; UAT row 741).
// "Is it a Copper Pot kettle? Descale it monthly." gives a fact, so it still counts as answered
const OFFER = /\bcan help\b|\bhappy to help\b|\btell me\b/i;
const asksBack = t => { const s = t.replace(/\s*\[\d\]/g, "").trim(); return s.includes("?") && s.split(/(?<=[.?!])\s+/).every(x => x.endsWith("?") || OFFER.test(x)); };

function bm25(docs, q) {
  const n = docs.length, avg = docs.reduce((s, d) => s + d.length, 0) / Math.max(1, n), df = new Map();
  for (const d of docs) for (const t of new Set(d)) df.set(t, (df.get(t) || 0) + 1);
  const qt = tokenize(q), out = [];
  docs.forEach((d, i) => {
    let s = 0;
    for (const t of qt) {
      let tf = 0;
      for (const w of d) if (w === t) tf++;
      if (tf) {
        const f = df.get(t), idf = Math.log(1 + (n - f + .5) / (f + .5));
        s += idf * (tf * 2.5 / (tf + 1.5 * (1 - .75 + .75 * d.length / avg)));
      }
    }
    if (s > 0) out.push([s, i]);
  });
  return out.sort((a, b) => b[0] - a[0] || b[1] - a[1]);
}
const hash = s => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return (h >>> 0).toString(36); };
const clip = (s, n) => s.length > n ? s.slice(0, n - 1) + "…" : s;

// ---- the broken settings: each says the step where it breaks and the knob that fixes it (rag.js renderBreak) ------
const PRESETS = {
  wrong: { label: "Wrong chunk wins", step: 4, knob: "methSeg", q: 4, set: { cut: "heading", method: "keyword", k: 3, rule: true },
    why: "Keyword search scores the words a chunk shares with the question. The damaged-items article never says “mugs” or “smashed”, so the only word that matches anything is “up”, and three chunks about other things win.",
    fix: { label: "Use vector search", set: { method: "meaning" } },
    after: "Vector search finds the damaged-items article, though it shares no words with the question: embeddings match what it means, not how it's spelled." },
  notin: { label: "Not in the docs", step: 1, knob: null, q: 5, set: { cut: "heading", method: "hybrid", k: 3, rule: true },
    why: "The help center never lists store hours. Search still hands over its three closest chunks, because it always returns something. The rule in the prompt tells the model to say it doesn't know, and that's the right answer here.",
    fix: { label: "Turn the rule off", set: { rule: false } },
    after: "With the rule off, this model still says it has no store hours. The rule is what tells it to say so, and to offer a person." },
  few: { label: "Too few chunks", step: 4, knob: "kStep", q: 6, set: { cut: "heading", method: "hybrid", k: 1, rule: true },
    why: "Top-k is 1, so only the best chunk goes in: the one about a flashing red light. The two chunks that explain amber rank #2 and #3, and they're left out.",
    fix: { label: "Set top-k to 3", set: { k: 3 } },
    after: "With 3 chunks, the light-colors table and the amber section make it in, and the answer is right." },
  small: { label: "Chunks too small", step: 2, knob: "cutSeg", q: 7, set: { cut: "size", size: 20, ov: 0, method: "keyword", k: 3, rule: true },
    why: "20-word chunks cut the return steps in half. The prompt gets “Go to Account → Orders → Start a return” and “choose the items”, but not the label and the drop-off that come next.",
    fix: { label: "Cut by heading", set: { cut: "heading" } },
    after: "Cut by heading, each chunk is a whole section, so all the steps arrive together." },
  low: { label: "Right chunk too low", step: 4, knob: "rerank", q: 9, set: { cut: "heading", method: "hybrid", k: 3, rule: true },
    why: "Search compares words and meaning, it doesn't read. The chunk about seasoning a pan is the right one, but it ranks #12, so with top-k at 3 the model never sees it.",
    fix: { label: "Turn on reranking", set: { rerank: true } },
    after: "The reranker is a model too. It reads the question with search's 20 best chunks and picks the 3 that answer it, so #12 moves to #1." },
  none: { label: "No search", step: 4, knob: "kStep", q: 0, set: { cut: "heading", method: "hybrid", k: 0, rule: true },
    why: "Top-k is 0, so no articles go in and the model answers from what it learned in training. It says used pans usually can't be returned. Copper Pot takes them back within 30 days if they're gently used.",
    fix: { label: "Set top-k to 3", set: { k: 3 } },
    after: "With the articles in the prompt, the model gives Copper Pot's real policy and cites it." },
};
const TRY = [0, 1, 2, 3, 8];  // 8: only the private article answers it, so it depends on who asks
const K_MAX = 5;  // the most chunks top-k sends
const STEP = ["Documents", "Chunk", "Embed", "Search", "Prompt", "Answer"];
// A break's card follows its settings, not the last button pressed: turn the knob back by hand and it says Broken
// again; turn another one and it says Changed by hand (presetState).
const KNOB_BASE = { cut: "heading", size: 40, ov: 0, method: "hybrid", k: 3, rerank: false, rule: true, who: "riley" };
const knobsOf = o => { const v = {}; for (const k in KNOB_BASE) v[k] = o[k]; if (v.cut !== "size") v.size = v.ov = null; return v; };
const sameKnobs = (a, b) => { const x = knobsOf(a), y = knobsOf(b); return Object.keys(x).every(k => x[k] === y[k]); };
// The settings a row can name, with the step each belongs to (changeRows)
const METHOD = { keyword: "Keyword", meaning: "Vector", hybrid: "Hybrid" };  // "meaning" stays the code name; the page says Vector, as the course does
const WHO = { riley: "Riley", jordan: "Jordan" };
const KNOB_ROWS = [[1, "Asking", o => WHO[o.who || "riley"]], [2, "Chunks", o => o.cut === "heading" ? "by heading" : `${o.size} words`], [4, "Method", o => METHOD[o.method]],
  [4, "Top-k", o => String(o.k)], [4, "Rerank", o => o.rerank ? "On" : "Off"], [5, "The rule", o => o.rule ? "On" : "Off"]];
const WHY = {
  keyword: "Keyword search (BM25) scores each chunk by the words it shares with your question. Rare words count more than common ones.",
  meaning: "Vector search compares your question's 384 numbers, its vector, with each chunk's (cosine similarity, closer to 1 is closer in meaning).",
  hybrid: "Hybrid runs both searches and merges the two rankings (reciprocal rank fusion): a chunk that does well in both lists can beat one that tops just one.",
};
const RR_WHY = " Then the reranker, a model, reads the question with the 20 best chunks and puts the 3 that answer it first.";
const HOW = { keyword: "shared words", meaning: "closeness in meaning", hybrid: "shared words and meaning" };  // what search ranks by
const VERDICT = { grounded: "Answered from the articles", idk: "Said it doesn't know", ask: "Asked what you mean", guess: "Guessed: no articles" };
const RAIL_V = { grounded: "from the articles", idk: "doesn't know", ask: "asked back", guess: "guessed" };

// ---- state ------------------------------------------------------------------------------------------------------
let D, ANS = {}, PICKS = {}, MODEL = "", A = [], CUT = {}, W = [];
const VIEW = {};  // what each person's search may read: the public articles, and for Jordan the private one too (viewOf)
const status = { known: false, hosted: false, left: null, per_day: 10, embed: false };
const S = { docs: "cp", q: "", cut: "heading", size: 40, ov: 0, method: "hybrid", k: 3, rerank: false, rule: true, who: "riley", show: null,
  preset: null, was: null, last: null, mine: "", asking: false };
const EMB = new Map();   // embedding requests: key -> {state: pending | ok | off | err, sim, xy, msg, promise}
const XY = new Map();    // pasted text's map, by text and cut: it doesn't change with the question
const LIVE = new Map();  // live answers already paid for, by prompt
const RR = new Map();    // live rerankings of a typed question or pasted text: key -> the picks, as chunk indexes
const docCache = new Map();
let C = null, mineOpen = false, reveal = false, busy = false;

// ---- the pipeline, from the state -------------------------------------------------------------------------------
function customCut(id, body) {
  const ws = words(body), chunks = [];
  if (id === "heading") {
    const lines = body.split("\n"), starts = [], heads = lines.some(l => /^#{1,6} /.test(l));
    let n = 0, para = true;
    lines.forEach(l => {
      const isHead = heads ? /^#{1,6} /.test(l) : (l.trim() && para);
      if (isHead) starts.push([n, heads ? l.replace(/^#+ /, "").trim() : `Paragraph ${starts.length + 1}`]);
      para = !l.trim();
      n += words(l).length;
    });
    if (!starts.length || starts[0][0] > 0) starts.unshift([0, "Overview"]);
    starts.forEach(([s, sec], j) => {
      const e = j + 1 < starts.length ? starts[j + 1][0] : ws.length;
      if (e > s) chunks.push({ a: 0, s, e, section: sec, text: ws.slice(heads && sec !== "Overview" ? s + words(sec).length : s, e).join(" ") });
    });
  } else {
    const [size, ov] = id.split("-").map(Number), step = Math.max(1, size - Math.floor(size * ov / 100));
    for (let s = 0; s < ws.length; s += step) {
      const e = Math.min(ws.length, s + size);
      chunks.push({ a: 0, s, e });
      if (e === ws.length) break;
    }
  }
  return { id, chunks };
}

// Access control: the code takes the private article out before any search runs, so for Riley it isn't there to find
function viewOf(who) {
  if (VIEW[who]) return VIEW[who];
  const P = D.private, all = who === "jordan", arts = all ? [...D.articles, P.article] : D.articles;
  return VIEW[who] = { A: arts, W: arts.map(x => words(x.body)), CUT: Object.fromEntries(D.cuts.map(c => {
    const x = P.cuts[c.id];
    return [c.id, all ? { ...c, chunks: [...c.chunks, ...x.chunks], sim: c.sim.map((row, q) => [...row, ...x.sim[q]]), xy: [...c.xy, ...x.xy] } : c];
  })) };
}
const goldOf = (qi, who) => who === "jordan" && D.private.gold[qi] ? D.private.gold[qi].map(i => i + D.cuts.find(c => c.id === "heading").chunks.length) : D.gold[qi];

// Hybrid: each list's top 20, merged by reciprocal rank fusion. A tie keeps the order the lists were read in (sort is stable)
function fuse(kw, vec) {
  const f = new Map();
  for (const lst of [kw.slice(0, DEPTH), vec.slice(0, DEPTH)]) lst.forEach(([, i], r) => f.set(i, (f.get(i) || 0) + 1 / (RRF_K + r + 1)));
  return [...f].map(([i, s]) => [s, i]).sort((a, b) => b[0] - a[0]);
}
const byScore = sims => sims.map((s, i) => [s, i]).sort((a, b) => b[0] - a[0] || b[1] - a[1]);

// What the embedding model has for this state: the question's similarity to each chunk, and the map.
function embedding(mine, cut, cutId, q, qi, text, heading) {
  if (!mine && qi >= 0) return { state: "ok", sim: cut.sim[qi], xy: cut.xy, qxy: cut.qxy[qi], need: null };
  const xyKey = mine ? `${hash(S.mine)}|${cutId}` : null;
  let need = null;
  if (mine) {
    const texts = cut.chunks.map(c => heading ? `${c.section}. ${c.text}` : text(c));
    if (texts.length && texts.length <= MAX_TEXTS) need = { key: `m|${xyKey}|${q}`, xyKey, body: { q, texts } };
  } else if (q) need = { key: `c|${cutId}|${S.who}|${q}`, body: { q, cut: cutId, who: S.who } };
  const e = need && EMB.get(need.key);
  const xy = mine ? (e && e.xy) || XY.get(xyKey) || null : cut.xy;
  let state = !status.embed ? "off" : !need ? (mine && cut.chunks.length > MAX_TEXTS ? "big" : "noq") : e ? e.state : "pending";
  const sim = q && e && e.state === "ok" ? e.sim || null : null;
  if (state === "ok" && !sim) state = "noq";
  let qxy = null;
  if (sim && xy) {  // the question sits among the chunks closest to it in meaning
    const top = sim.map((s, i) => [s, i]).sort((a, b) => b[0] - a[0]).slice(0, 5), mx = top[0][0];
    let wx = 0, wy = 0, ws = 0;
    for (const [s, i] of top) { const w = Math.exp((s - mx) * 20); wx += w * xy[i][0]; wy += w * xy[i][1]; ws += w; }
    qxy = [wx / ws, wy / ws];
  }
  return { state, sim, xy, qxy, need, msg: e && e.msg };
}

function compute() {
  const mine = S.docs === "mine", q = S.q.trim(), who = mine ? "riley" : S.who;
  ({ A, W, CUT } = viewOf(who));
  const arts = mine ? [{ title: "Your text", body: S.mine, topic: null }] : A;
  const Wd = mine ? [words(S.mine)] : W;
  const cutId = S.cut === "heading" ? "heading" : `${S.size}-${S.ov}`;
  const cut = mine ? customCut(cutId, S.mine) : CUT[cutId];
  const heading = cutId === "heading";
  const text = c => heading ? c.text : Wd[c.a].slice(c.s, c.e).join(" ");
  const label = c => clip(heading ? `${arts[c.a].title} › ${c.section}` : `${arts[c.a].title} (words ${c.s + 1}–${c.e})`, MAX_LABEL);
  const ptext = c => mine ? clip(text(c), MAX_PART) : text(c);
  const key = `${S.docs}|${who}|${cutId}|${mine ? hash(S.mine) : ""}`;
  if (!docCache.has(key)) docCache.set(key, cut.chunks.map(c => tokenize(heading ? `${arts[c.a].title} ${c.section} ${c.text}` : `${arts[c.a].title} ${text(c)}`)));
  const docs = docCache.get(key);
  const qi = mine ? -1 : D.questions.indexOf(q);
  const emb = embedding(mine, cut, cutId, q, qi, text, heading);
  const method = emb.sim || !q && !mine ? S.method : "keyword";  // no question yet: the setting, with nothing ranked
  const kw = bm25(docs, q);
  const vec = emb.sim ? byScore(emb.sim) : [];
  const kwRank = new Map(kw.map(([, i], r) => [i, r + 1])), vecRank = new Map(vec.map(([, i], r) => [i, r + 1]));
  // every method's ranking, so a miss can say which other one would have sent the answer (missLine)
  const lists = { keyword: kw };
  if (emb.sim) {
    lists.meaning = vec;
    lists.hybrid = fuse(kw, vec);
  }
  let ranked = (lists[method] || []).map(([s, i], n) => ({ i, s, was: n + 1 }));
  ranked.forEach(r => { r.kr = kwRank.get(r.i); r.vr = vecRank.get(r.i); });
  // reranking: the model's picks first, the rest in search's order. The samples' picks are recorded; for your own question
  // or text the model is asked on Send (rrNeed), and until then search's order stands
  const pickKey = `${qi}|${cutId}|${method}${who === "jordan" ? "|jordan" : ""}`, first = ranked.slice(0, DEPTH);
  let picks = qi >= 0 ? PICKS[pickKey] || null : null, rrNeed = null;
  if (S.rerank && S.k > 0 && !picks && first.length > 1) {
    const cand = first.map(x => x.i), rk = `${key}|${q}|${cand}`;
    if (RR.has(rk)) picks = RR.get(rk);
    else rrNeed = { key: rk, cand, body: { q, ...(mine ? { parts: cand.map(i => ({ label: label(cut.chunks[i]), text: ptext(cut.chunks[i]) })) } : { cut: cutId, who, ids: cand }) } };
  }
  const rr = S.rerank && S.k > 0 && !!picks && ranked.length > 1;
  if (rr) { const by = new Map(ranked.map(x => [x.i, x])); ranked = [...picks.map(i => by.get(i)).filter(Boolean), ...ranked.filter(x => !picks.includes(x.i))]; }
  const k = S.k, rule = S.rule, ids = ranked.slice(0, k).map(r => r.i);
  const gold = new Set();
  if (qi >= 0) {
    const ids = goldOf(qi, who), g = ids.map(i => CUT.heading.chunks[i]);
    if (heading) ids.forEach(i => gold.add(i));
    else cut.chunks.forEach((c, i) => { if (g.some(h => h.a === c.a && c.s < h.e && c.e > h.s)) gold.add(i); });
  }
  const goldRank = {};  // method: where its best chunk with the answer ranks, 0 if it never finds one
  for (const m in lists) goldRank[m] = lists[m].findIndex(([, i]) => gold.has(i)) + 1;
  const rrRank = picks ? picks.findIndex(i => gold.has(i)) + 1 : 0;  // and where the reranker would put it
  let system, user;
  if (k === 0) { system = NO_SEARCH; user = q; }
  else {
    system = rule ? RULES_ON : RULES_OFF;
    const parts = ids.map((i, n) => `[${n + 1}] ${label(cut.chunks[i])}\n${ptext(cut.chunks[i])}`);
    user = "Help articles:\n\n" + (parts.length ? parts.join("\n\n") : "(none found)") + `\n\nQuestion: ${q}`;
  }
  const sig = k === 0 ? `${qi}|none` : `${qi}|${cutId}|${ids.join(",")}|${rule ? 1 : 0}`;
  const rec = qi >= 0 ? ANS[sig] || null : null;
  return { mine, who, rr, rrNeed, rrRank, arts, Wd, cut, cutId, heading, text, label, ptext, q, qi, k, rule, emb, method, kw, vec, ranked, ids, gold, goldRank,
    system, user, sig, rec, tokens: Math.round((system.length + user.length) / 4), promptKey: system + "\u0000" + user + (rrNeed ? "\u0000rerank" : "") };
}

// ---- embeddings from the server ---------------------------------------------------------------------------------
async function post(url, body) {
  const r = await fetch(url, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  let j = null;
  try { j = await r.json(); } catch (e) { /* no body */ }
  if (!r.ok) {
    const d = j && j.detail;
    const err = new Error(typeof d === "string" ? d : r.status === 429 ? "Too many requests. Try again shortly." : "That didn't fit the simulator's limits.");
    err.status = r.status;
    throw err;
  }
  return j;
}
let embTimer = 0, embWant = null;
function fetchEmbed(need) {
  embWant = null;
  if (EMB.has(need.key)) return;
  const e = { state: "pending" };
  EMB.set(need.key, e);
  e.promise = post("/api/tools/rag/embed", need.body).then(r => {
    if (!r.live) { status.embed = false; e.state = "off"; return; }
    e.state = "ok"; e.sim = r.sim || null; e.xy = r.xy || null;
    if (r.xy && need.xyKey) XY.set(need.xyKey, r.xy);
  }).catch(err => {
    e.state = "err"; e.msg = err.message;
    setTimeout(() => { if (EMB.get(need.key) === e) EMB.delete(need.key); }, 20000);
  }).then(() => { if (C && C.emb.need && C.emb.need.key === need.key) render(); });
}
function scheduleEmbed() {
  const need = C.emb.need;
  if (!need || !status.embed || EMB.has(need.key)) { clearTimeout(embTimer); embWant = null; return; }
  if (embWant && embWant.key === need.key) return;
  embWant = need; clearTimeout(embTimer);
  embTimer = setTimeout(() => fetchEmbed(need), 500);
}
function flushEmbed() {
  const need = C.emb.need;
  if (!need || !status.embed) return Promise.resolve();
  if (!EMB.has(need.key)) { clearTimeout(embTimer); fetchEmbed(need); }
  return EMB.get(need.key).promise || Promise.resolve();
}

// One live reranking: which of search's best chunks the model puts first. It counts as one of today's live answers
async function fetchRerank(need) {
  if (status.hosted && status.left < 2) {
    throw Object.assign(new Error(`Reranking your own question takes 2 live answers, one to rerank and one to answer, and you have ${status.left} left today. Turn reranking off, or pick a sample question: those are free.`), { status: 429 });
  }
  try {
    const r = await post("/api/tools/rag/rerank", need.body);
    if (r.left !== null && r.left !== undefined) status.left = r.left;
    RR.set(need.key, r.picks.map(n => need.cand[n]));
  } catch (e) {
    if (!e.status) e.message = "The simulator couldn't reach the server. Check your connection and press Send again.";
    throw e;
  }
}

// ---- render -----------------------------------------------------------------------------------------------------
const isStale = () => !!(S.last && C && S.last.C.promptKey !== C.promptKey);
function verdictOf(L) {
  if (!L.ans) return null;
  if (L.C.k === 0) return "guess";
  return IDK.test(L.ans.text) ? "idk" : asksBack(L.ans.text) ? "ask" : "grounded";
}
function render() {
  C = compute();
  renderAsk(); renderDocs(); renderChunks(); renderMap(); renderSearch(); renderPrompt(); renderEvals(); renderAnswer(); renderRail(); renderBreak();
  lightSlot(litSlot, true);
  scheduleEmbed();
}

// One mark for a chunk sent to the model, the same in every step: its number is its place in the prompt, which is
// its rank in search. Point at one (or tap it) and the same chunk lights up everywhere (lightSlot below). Outside step 2
// a number is a button (go = the chunk's index): it opens that chunk's text in step 2 (jumpTo).
const slotTitle = n => `${+n === 1 ? "The best match" : `Match ${n}`}, sent to the model`;
const slot = (n, text = n, go = null) => go === null ? `<span class="slot" data-slot="${n}" title="${slotTitle(n)}">${text}</span>`
  : `<button type="button" class="slot" data-slot="${n}" data-go="${go}" title="${slotTitle(n)}. Click to read it">${text}</button>`;
const slots = (go = false) => `<span class="slots">${C.ids.map((i, n) => slot(n + 1, n + 1, go ? i : null)).join("")}</span>`;
let litSlot = "";
const offTopics = new Set();  // map topics turned off in its legend
function lightSlot(n, again = false) {
  if (n === litSlot && !again) return;
  litSlot = n;
  document.querySelectorAll(".lit-slot").forEach(e => e.classList.remove("lit-slot"));
  if (n) document.querySelectorAll(`[data-slot="${n}"]`).forEach(e => e.classList.add("lit-slot"));
}
// After a number opens its chunk, the chunk's cut line carries a button back to where you were (goBack). It goes when
// used, or when you change anything (change, run, typing).
let back = null;
function originOf(el) {
  const hit = el.closest(".hit"), sq = el.closest(".mslot"), art = el.closest(".p-art"), cite = el.closest(".cite"), chip = el.closest(".art");
  if (hit) return [`#hits .hit[data-i="${hit.dataset.i}"]`, "Back to Search"];
  if (sq) return [`#mapSvg .mslot[data-i="${sq.dataset.i}"]`, "Back to the map"];
  if (art) return [`#prompt .p-art[data-slot="${art.dataset.slot}"]`, "Back to the prompt"];
  if (cite) return [`#ansBody .cite[data-cite="${cite.dataset.cite}"]`, "Back to the answer"];
  if (chip) return [`#arts .art[data-a="${chip.dataset.a}"]`, "Back to Documents"];
  if (el.closest("#artsNote")) return ["#artsNote", "Back to Documents"];
  return null;
}
function flash(el) { el.classList.remove("flash"); void el.getBoundingClientRect(); el.classList.add("flash"); }
function jumpTo(i, el) {
  const c = C.cut.chunks[i];
  if (!c) return;
  const from = originOf(el);
  back = from ? { i, sel: from[0], label: from[1] } : null;
  if (!C.mine) set({ show: c.a });
  render();
  $("tip").style.display = "none";
  const box = $("chunks"), cut = box.querySelector(`.cut[data-i="${i}"]`);
  if (!cut) return;
  box.scrollTop = box._top = Math.max(0, cut.offsetTop - 8);
  box.scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "center" });
  flash(cut);
  $("backBtn")?.focus({ preventScroll: true });
}
function goBack() {
  if (!back) return;
  const { sel } = back;
  back = null; renderChunks();
  const t = document.querySelector(sel);
  if (!t) return;
  t.scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "center" });
  flash(t);
  (t.matches("button") ? t : t.querySelector("button"))?.focus({ preventScroll: true });
}

function runsLine() {
  if (!status.known) return "";
  if (!status.hosted) return "";  // on your own computer: your key, no cap, nothing to say
  return `${status.left} of ${status.per_day} live answers left today. The sample settings play recorded answers for free.`;
}
let calloutHtml = "";
function renderAsk() {
  $("qLabel").textContent = C.mine ? "answers from your text" : "answers from its help center";
  $("runs").textContent = runsLine();
  $("runs").hidden = status.known && !status.hosted;
  $("run").disabled = $("runBar").disabled = busy;
  document.querySelectorAll("#try .chip").forEach(b => b.setAttribute("aria-pressed", String(S.docs === "cp" && C.q === D.questions[+b.dataset.q] && !S.preset)));
  document.querySelectorAll("#breaks .chip").forEach(b => b.setAttribute("aria-pressed", String(S.preset === b.dataset.p)));
  document.querySelectorAll(".chips .crow").forEach(r => {  // a phone's swipe row brings the pressed chip into view
    const b = r.querySelector('[aria-pressed="true"]'); if (!b || r.scrollWidth <= r.clientWidth) return;
    const rb = r.getBoundingClientRect(), bb = b.getBoundingClientRect();
    if (bb.left < rb.left + 14 || bb.right > rb.right - 14) r.scrollBy({ left: bb.left - rb.left - 14, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  });
  const co = $("callout"), p = S.preset && PRESETS[S.preset], st = presetState();
  co.hidden = !p;
  if (!p) return;
  const fix = esc(p.fix.label.toLowerCase()), list = rows => rows ? `<ul class="chg" aria-label="What changed">${rows}</ul>` : "";
  const done = S.was && !busy && S.last && !isStale() ? list(changeRows(S.was)) : "";
  const h = st === "fixed"
    ? `<b class="ct">Fixed: ${fix}</b>${done}<p>${esc(p.after)}</p><button class="btn small ghost" type="button" data-act="rebreak">Break it again</button>`
    : st === "broken"
    ? `<b class="ct">Broken at step ${p.step} · ${STEP[p.step - 1]}</b>${done}<p>${esc(p.why)} <a class="see" href="#st${p.step}">See step ${p.step} ↓</a></p><button class="btn small" type="button" data-act="fix">Fix it: ${fix}</button>`
    : `<b class="ct">Changed by hand</b>${list(knobRows({ ...KNOB_BASE, ...p.set }, S))}<p>That's not the break or its fix${isStale() ? ". Ask again to see what it does" : ""}.</p><button class="btn small ghost" type="button" data-act="rebreak">Back to the break</button>`;
  co.className = "callout" + (st === "broken" ? "" : ` ${st}`);
  if (h !== calloutHtml) co.innerHTML = calloutHtml = h;  // only when it changes, so the new values flash once
}
function presetState() {
  const p = S.preset && PRESETS[S.preset];
  if (!p) return null;
  const broken = { ...KNOB_BASE, ...p.set };
  return sameKnobs(S, broken) ? "broken" : sameKnobs(S, { ...broken, ...p.fix.set }) ? "fixed" : "own";
}

// What a press of Fix it or Break it again changed: the setting, old → new, then what that did to the ★ chunk and
// the answer, each with its step. Taken from the runs before and after, so it holds for every break (UAT row 694).
function starOf(c) {  // how many of the chunks that hold the answer went to the model: a count, since a new cut makes new chunks
  if (!c.gold.size) return null;
  const sent = c.ranked.slice(0, c.k).filter(x => c.gold.has(x.i)).length;
  return `${sent} of ${c.gold.size}` + (c.k === 0 ? ", search off" : c.ranked.some(x => c.gold.has(x.i)) ? "" : ", not found");
}
function snapshot() {  // the settings now and what they gave, if known: the last run, a recorded answer or one you got
  const L = !isStale() && S.last?.ans ? S.last : C.rec ? { C, ans: { text: C.rec[0] } } : LIVE.has(C.promptKey) ? { C, ans: LIVE.get(C.promptKey) } : null;
  return { knobs: knobsOf(S), star: starOf(C), v: L ? verdictOf(L) : null };
}
function changeRow(st, k, a, b) {
  const v = a === b ? `<span class="same">still ${esc(b)}</span>`
    : (a === null ? "" : `<s class="was"><span class="sr">was </span>${esc(a)}</s>`) + `<span><span class="arr" aria-hidden="true">→</span> <b class="now"><span class="sr">now </span>${esc(b)}</b></span>`;
  return `<li><span class="chs"><span class="sr">Step </span>${st}</span><span class="chk">${k}</span><span class="chv">${v}</span></li>`;
}
const knobRows = (a, b) => KNOB_ROWS.map(([st, k, f]) => [st, k, f(a), f(b)]).filter(([, , x, y]) => x !== y).map(r => changeRow(...r)).join("");
function changeRows(was) {
  const L = S.last, star = starOf(L.C), v = verdictOf(L);
  let h = knobRows(was.knobs, S);
  if (star && star !== was.star) h += changeRow(4, "★ sent", was.star, star);
  if (v) h += changeRow(6, "Answer", was.v ? RAIL_V[was.v] : null, RAIL_V[v]);  // the rail's short words: the long ones took three lines
  return h;
}

// A break marks where it broke: its step says so, the knob that fixes it is ringed, and its rail tile turns red
// (renderRail). Fixed, the marks go.
function renderBreak() {
  const p = presetState() === "broken" ? PRESETS[S.preset] : null;
  document.querySelectorAll(".brk-tag").forEach(e => e.remove());
  document.querySelectorAll(".rs .ring").forEach(e => e.classList.remove("ring"));
  if (!p) return;
  $(`st${p.step}`).querySelector(".st-head h2").insertAdjacentHTML("afterend", `<span class="brk-tag">✕ broke here</span>`);
  if (p.knob) $(p.knob).parentElement.classList.add("ring");  // the knob with its label: "Top-k [− 1 +]"
}

function renderRail() {
  const L = S.last, v = L && !isStale() ? verdictOf(L) : null;
  const items = [
    ["st1", "Documents", C.mine ? "your text" : C.who === "jordan" ? `${A.length}, 1 private` : `${A.length} articles`],
    ["st2", "Chunk", `${C.cut.chunks.length} chunks`],
    ["st3", "Embed", C.method === "keyword" ? "not used by keyword" : "384 numbers"],
    ["st4", "Search", C.k === 0 ? "top 0: off" : `top ${C.k} by ${C.rr ? "reranker" : METHOD[C.method].toLowerCase()}`],
    ["st5", "Prompt", C.q ? `≈ ${C.tokens} tokens` : "–"],  // a dash until there is a question: the page opens on none
    ["answer", "Answer", S.asking ? "asking…" : !L && !C.q ? "–" : isStale() || !L ? "ask again" : v ? RAIL_V[v] : ""],
  ];
  const broke = presetState() === "broken" ? PRESETS[S.preset].step - 1 : -1;
  $("rail").innerHTML = items.map(([id, t, m], n) => {
    const cls = [n === broke ? "broke" : "", n === railHere ? "here" : ""].filter(Boolean).join(" ");
    return `<li><a href="#${id}" data-n="${n}"${cls ? ` class="${cls}"` : ""}${n === railHere ? ` aria-current="step"` : ""}><span class="rn">${n + 1}</span><span class="rt"${n === 0 ? ` data-short="Docs"` : ""}>${t}</span><span class="rm">${n === broke ? "✕ the cause" : esc(m)}</span></a></li>`;
  }).join("");
  fitRail();
}

// The rail stays pinned under the site bar as you scroll: small, the step you're in dark (rag.css .rail.stuck).
// Its place in the page keeps one height, stuck or not, so nothing below it jumps.
let railHere = -1, railSmall = 0;
const barH = () => document.querySelector(".bl-bar")?.getBoundingClientRect().height || 0;
function fitRail() {
  const rail = $("rail"), stuck = rail.classList.contains("stuck");
  rail.classList.remove("stuck"); rail.style.marginBottom = "";
  const h0 = rail.offsetHeight, base = parseFloat(getComputedStyle(rail).marginBottom) || 0;
  rail.classList.add("stuck");
  railSmall = rail.offsetHeight;
  if (stuck) rail.style.marginBottom = `${base + h0 - railSmall}px`; else rail.classList.remove("stuck");
  // a jump to a step lands below the bar and the pinned rail
  document.documentElement.style.scrollPaddingTop = `${barH() + railSmall + 10}px`;
}
function pinRail() {
  const rail = $("rail"), top = barH();
  rail.style.top = `${top}px`;
  const stuck = $("railMark").getBoundingClientRect().top < top - 1;
  if (stuck !== rail.classList.contains("stuck")) { rail.classList.toggle("stuck", stuck); fitRail(); }
  let here = -1;
  if (stuck) {
    const line = top + railSmall + 24;
    for (let n = 0; n < 5; n++) if ($(`st${n + 1}`).getBoundingClientRect().top <= line) here = n;
    if ($("evals").getBoundingClientRect().top <= line) here = -1;  // past the steps: the tests aren't one
  }
  if (here === railHere) return;
  railHere = here;
  rail.querySelectorAll("a").forEach((a, n) => {
    a.classList.toggle("here", n === here);
    if (n === here) a.setAttribute("aria-current", "step"); else a.removeAttribute("aria-current");
  });
}
let pinQueued = false;
const queuePin = () => { if (!pinQueued) { pinQueued = true; requestAnimationFrame(() => { pinQueued = false; pinRail(); }); } };

// The Chunk step opens on the article that holds the answer, at its best-ranked ★ chunk: the one the ★ line under Search names
const goldChunk = () => C.ranked.find(r => C.gold.has(r.i))?.i ?? [...C.gold][0];
function shownArticle() {
  if (C.mine) return 0;
  if (S.show !== null) return S.show;
  if (C.gold.size) return C.cut.chunks[goldChunk()].a;
  if (C.ids.length) return C.cut.chunks[C.ids[0]].a;
  return C.ranked.length ? C.cut.chunks[C.ranked[0].i].a : 0;
}
function leftOut(ci) {  // why a ★ chunk didn't go to the model
  const r = C.ranked.findIndex(x => x.i === ci) + 1;
  return C.k === 0 ? "left out: top-k is 0" : r ? `left out · ranked #${r}` : C.method === "keyword" ? "left out · no shared words" : "left out · ranked below 20";
}
function renderDocs() {
  $("tabCp").setAttribute("aria-selected", String(!C.mine && !mineOpen));
  $("tabMine").setAttribute("aria-selected", String(C.mine || mineOpen));
  $("docsCp").hidden = C.mine || mineOpen;
  $("docsMine").hidden = !(C.mine || mineOpen);
  const nWords = C.Wd.reduce((s, w) => s + w.length, 0);
  $("s1stat").textContent = C.mine ? `your text · ${nWords.toLocaleString()} words` : `${A.length} articles · ${nWords.toLocaleString()} words`;
  const note = $("artsNote"), touch = matchMedia("(hover: none)").matches, one = C.ids.length === 1;
  note.hidden = mineOpen && !C.mine || !C.q && !C.mine;  // the paste box is open but not in use, or no question yet: nothing was sent
  note.innerHTML = !C.q ? "Type a question: search sends the chunks that match it best to the model."
    : C.k === 0 ? "Top-k is 0, so search sends no chunk to the model."
    : !C.ids.length ? "No chunk matches your question, so search sends nothing to the model."
    : `${slots(true)} ${one ? "is the chunk" : "are the chunks"} search sent to the model${one ? "" : ", 1 the best match"}. `
      + (touch ? "Tap one to read it and find it in every step." : "Point at one to find it in every step, or click it to read it.");
  if (C.mine) return;
  document.querySelectorAll("#whoSeg button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.v === S.who)));
  $("whoNote").innerHTML = S.who === "jordan" ? `Jordan has a business account, so the search reads the private article too: <b>🔒 ${esc(D.private.article.title)}</b>.`
    : "One article is private, for business accounts. The code takes it out <b>before</b> the search, so the model never sees it.";
  $("moreArts").textContent = $("arts").classList.contains("fold") ? `Show all ${A.length} articles` : "Show only the ones used";
  const inp = new Map();
  C.ids.forEach((i, n) => { const a = C.cut.chunks[i].a; inp.set(a, [...(inp.get(a) || []), n + 1]); });
  const shown = shownArticle();
  $("arts").innerHTML = A.map((a, i) => `<button type="button" class="art${inp.has(i) ? " inp" : ""}" data-a="${i}" aria-current="${i === shown}"><i style="background:${TOPIC_HEX[D.topics.indexOf(a.topic)]}"></i>${a === D.private.article ? "🔒 " : ""}${esc(a.title)}${(inp.get(i) || []).map(n => slot(n)).join("")}</button>`).join("");
}

function renderChunks() {
  const segs = { cutSeg: S.cut, sizeSeg: String(S.size), ovSeg: String(S.ov) };
  for (const [id, v] of Object.entries(segs)) document.querySelectorAll(`#${id} button`).forEach(b => b.setAttribute("aria-pressed", String(b.dataset.v === v)));
  $("sizeCtl").hidden = $("ovCtl").hidden = S.cut === "heading";
  const n = C.cut.chunks.length, avg = Math.round(C.cut.chunks.reduce((s, c) => s + (c.e - c.s), 0) / Math.max(1, n));
  $("s2stat").textContent = `${n} chunks · about ${avg} words each`;
  const ai = shownArticle();
  $("pickRow").hidden = C.mine;
  if (!C.mine) $("pick").innerHTML = A.map((a, i) => `<option value="${i}"${i === ai ? " selected" : ""}>${esc(a.title)}</option>`).join("");
  $("artLink").hidden = !C.mine && A[ai] === D.private.article;  // the store shows it only to a business account
  if (!C.mine) $("artLink").href = `/articles/${encodeURIComponent(A[ai].slug)}`;  // the real help article on the store
  $("chunkLegend").hidden = S.cut === "heading" || S.ov === 0;  // only overlap needs a key: each cut line names its own number and star
  const mineChunks = [];  // which chunks hold each word of the shown article
  C.cut.chunks.forEach((c, i) => { if (c.a === ai) mineChunks.push(i); });
  const ws = C.Wd[ai] || [], cover = ws.map(() => []);
  mineChunks.forEach((ci, j) => { const c = C.cut.chunks[ci]; for (let w = c.s; w < c.e; w++) cover[w].push(j); });
  const inPrompt = new Map(C.ids.map((i, n) => [i, n + 1]));
  const starts = new Map(mineChunks.map(ci => [C.cut.chunks[ci].s, ci]));
  const body = C.mine ? S.mine : A[ai].body;
  let w = 0, html = "";
  for (const line of body.split("\n")) {
    const lw = words(line), hd = /^#+ /.test(line);
    let out = "";
    for (let j = 0; j < lw.length; j++, w++) {
      if (starts.has(w)) {  // a cut line: which chunk of the article this is, and its number if it went to the model
        const ci = starts.get(w), p = inPrompt.get(ci);
        const right = (p ? `sent to the model ${slot(p)}` : C.gold.has(ci) && C.q ? `<span class="left">${leftOut(ci)}</span>` : "")
          + (C.gold.has(ci) ? `<span class="gk">${p ? " · " : " "}<span class="cb g">★</span> holds the answer</span>` : "")
          + (back && back.i === ci ? `<button type="button" class="back" id="backBtn">↩ ${back.label}</button>` : "");
        out += `<span class="cut${p ? " in" : ""}" data-i="${ci}"${p ? ` data-slot="${p}"` : ""}><span>✂ chunk ${mineChunks.indexOf(ci) + 1} of ${mineChunks.length}</span>${right ? `<span class="cr">${right}</span>` : ""}</span>`;
      }
      const cov = cover[w] || [];
      const sent = cov.map(x => inPrompt.get(mineChunks[x])).filter(Boolean);
      const cls = sent.length ? "wp" : cov.length > 1 ? "wo" : "";
      out += `<span${cls ? ` class="${cls}"` : ""}${sent.length ? ` data-slot="${Math.min(...sent)}"` : ""}>${esc(lw[j].replace(/\*\*/g, ""))} </span>`;
    }
    html += `<div class="ln${hd ? " hd" : ""}">${out}</div>`;
  }
  const box = $("chunks"), key = `${ai}|${C.cutId}|${C.ids}|${C.mine}|${C.mine ? hash(S.mine) : ""}`;
  box.innerHTML = html;
  if (box.dataset.key !== key) {
    box.dataset.key = key;
    const g = C.gold.size ? box.querySelector(`.cut[data-i="${goldChunk()}"]`) : null;
    const first = g || box.querySelector(".cut .cb.g")?.closest(".cut") || box.querySelector(".cut.in");
    box.scrollTop = box._top = first ? Math.max(0, first.offsetTop - 8) : 0;
  } else box.scrollTop = box._top || 0;
}

const diamond = (cx, cy, R) => `M${cx} ${cy - R}L${cx + R} ${cy}L${cx} ${cy + R}L${cx - R} ${cy}Z`;
function star(cx, cy, R, r) {
  let d = "";
  for (let i = 0; i < 10; i++) { const a = Math.PI / 5 * i - Math.PI / 2, rr = i % 2 ? r : R; d += `${i ? "L" : "M"}${(cx + rr * Math.cos(a)).toFixed(1)} ${(cy + rr * Math.sin(a)).toFixed(1)}`; }
  return d + "Z";
}
const mapSize = () => innerWidth < 640 ? [1000, 860] : [1000, 520];
const dotColor = c => C.mine ? TOPIC_HEX[0] : TOPIC_HEX[D.topics.indexOf(A[c.a].topic)];
function renderMap() {
  const svg = $("mapSvg"), off = $("mapOff"), E = C.emb, xy = E.xy;
  const qKey = `<span><svg width="16" height="16" viewBox="-12 -12 24 24" aria-hidden="true"><path d="${diamond(0, 0, 11)}" fill="#1f1f27"/><text y="4.5" text-anchor="middle" font-size="12" font-weight="800" fill="#fff">?</text></svg>your question</span>`;
  $("mapLegend").innerHTML = (C.mine ? `<span><i class="dot" style="background:${TOPIC_HEX[0]}"></i>a chunk of your text</span>`
    : D.topics.map((t, i) => `<button type="button" class="tg" data-t="${i}" aria-pressed="${!offTopics.has(i)}" title="${offTopics.has(i) ? "Show" : "Hide"} these dots"><i class="dot" style="background:${TOPIC_HEX[i]}"></i>${esc(t)}</button>`).join(""))
    + (C.ids.length ? `<span>${slots()}sent to the model, best match first</span>` : "")
    + (C.gold.size ? `<span><span class="cb g">★</span>holds the answer</span>` : "") + (E.qxy ? qKey : "");
  if (!xy) {
    svg.innerHTML = ""; svg.setAttribute("viewBox", "0 0 1000 300");
    off.hidden = false;
    off.textContent = E.state === "pending" ? "Embedding your chunks…" : E.state === "err" ? E.msg
      : E.state === "big" ? `Your text makes more than ${MAX_TEXTS} chunks, too many to map. Try bigger chunks.`
      : "The embedding model isn't running on this server, so your text can't be mapped. Keyword search still works.";
    $("mapNote").textContent = "";
    return;
  }
  off.hidden = true;
  const [Wv, Hv] = mapSize(), pad = 34, X = x => pad + x * (Wv - 2 * pad), Y = y => pad + (1 - y) * (Hv - 2 * pad);
  svg.setAttribute("viewBox", `0 0 ${Wv} ${Hv}`);
  const inP = new Map(C.ids.map((i, n) => [i, n + 1]));
  const u = Wv / Math.max(280, svg.clientWidth || 760), n = C.cut.chunks.length;
  const rd = (n > 200 ? 4 : n > 40 ? 5.5 : 7) * u, rp = 12 * u, fs = 13 * u;
  let s = "", stars = "";
  const goldStar = (x, y) => { stars += `<path d="${star(x, y, 8 * u, 3.6 * u)}" fill="#ffd95e" stroke="#1f1f27" stroke-width="${(1.5 * u).toFixed(1)}" pointer-events="none"/>`; };
  C.cut.chunks.forEach((c, i) => {
    if (inP.has(i) || !C.mine && offTopics.has(D.topics.indexOf(A[c.a].topic))) return;  // a topic turned off in the legend
    const x = X(xy[i][0]), y = Y(xy[i][1]);
    s += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${rd.toFixed(1)}" fill="${dotColor(c)}" fill-opacity=".6" data-i="${i}"/>`;
    if (C.gold.has(i)) goldStar(x + rd, y - rd);
  });
  if (E.qxy) {
    const [qx, qy] = E.qxy;
    C.ids.forEach(i => { s += `<line x1="${X(qx).toFixed(1)}" y1="${Y(qy).toFixed(1)}" x2="${X(xy[i][0]).toFixed(1)}" y2="${Y(xy[i][1]).toFixed(1)}" stroke="#1f1f27" stroke-width="${(1.5 * u).toFixed(1)}" stroke-dasharray="${(4 * u).toFixed(1)} ${(3 * u).toFixed(1)}"/>`; });
  }
  if (E.qxy) {  // your question: a dark diamond (the star means one thing on the page: holds the answer), under the numbered squares so none hides
    const qx = X(E.qxy[0]), qy = Y(E.qxy[1]);
    s += `<path d="${diamond(qx, qy, 15 * u)}" fill="#1f1f27" stroke="#fff" stroke-width="${(1.5 * u).toFixed(1)}" data-q="1"/><text x="${qx.toFixed(1)}" y="${(qy + 5.5 * u).toFixed(1)}" text-anchor="middle" font-size="${(16 * u).toFixed(1)}" font-weight="800" fill="#fff" pointer-events="none">?</text>`;
  }
  C.ids.forEach((i, m) => {  // the chunks sent to the model: the same numbered mark as in every other step
    const x = X(xy[i][0]), y = Y(xy[i][1]), h = rp * .9;
    s += `<g class="mslot" data-i="${i}" data-slot="${m + 1}"><rect x="${(x - h).toFixed(1)}" y="${(y - h).toFixed(1)}" width="${(2 * h).toFixed(1)}" height="${(2 * h).toFixed(1)}" rx="${(4 * u).toFixed(1)}" stroke-width="${(2 * u).toFixed(1)}" data-i="${i}"/><text x="${x.toFixed(1)}" y="${(y + fs * .36).toFixed(1)}" text-anchor="middle" font-size="${fs.toFixed(1)}" font-weight="800" pointer-events="none">${m + 1}</text></g>`;
    if (C.gold.has(i)) goldStar(x + h, y - h);
  });
  svg.innerHTML = s + stars;
  let note;
  if (!E.qxy) note = !C.q ? (C.mine ? "Type a question to see where it lands." : "Each dot is a chunk. Pick a question to see where it lands and which chunks go to the model.") : E.state === "pending" ? "Embedding your question…"
    : E.state === "err" ? E.msg : "The embedding model isn't running on this server, so your question has no place on the map. Keyword search still works.";
  else note = C.method === "keyword" ? "Keyword search doesn't use this map: it counts shared words. See how far the chunks it sent sit from your question."
    : C.k === 0 ? "Top-k is 0: nothing is picked."
    : `Dashed lines run from your question to each chunk sent to the model. ${matchMedia("(hover: none)").matches ? "Tap a dot to read it, or a number to open its chunk." : "Point at a dot to read it, or click a number to open its chunk."}`;
  $("mapNote").textContent = note;
}

function snippet(t, qt, mark) {
  const toks = t.replace(/\*\*/g, "").replace(/\s+/g, " ").split(/(\s+)/);
  let first = -1;
  const out = toks.map((w, j) => { const hit = mark && w.trim() && tokenize(w).some(x => qt.has(x)); if (hit && first < 0) first = j; return hit ? `<span class="mk">${esc(w)}</span>` : esc(w); });
  const from = first > 24 ? first - 10 : 0;
  return (from ? "… " : "") + out.slice(from, from + 46).join("") + (from + 46 < out.length ? " …" : "");
}
function methodNote() {
  if (S.method === C.method || !C.q) return "";
  const E = C.emb, name = METHOD[S.method];
  if (E.state === "pending") return `Embedding your question for ${name.toLowerCase()} search… keyword results for now.`;
  if (E.state === "err") return `${E.msg} Showing keyword search.`;
  if (E.state === "big") return `${name} search needs your chunks embedded, and there are too many. Showing keyword search.`;
  return `${name} search needs the embedding model, which isn't running on this server. Showing keyword search.`;
}
function renderSearch() {
  document.querySelectorAll("#methSeg button").forEach(b => {
    b.setAttribute("aria-pressed", String(b.dataset.v === C.method));
    b.disabled = b.dataset.v !== "keyword" && C.emb.state === "off" && !!C.q;
    b.title = b.disabled ? "Needs the embedding model, which isn't running on this server" : "";
  });
  const mn = methodNote();
  $("methNote").hidden = !mn; $("methNote").textContent = mn;
  $("kOut").textContent = S.k; $("kDown").disabled = S.k <= 0; $("kUp").disabled = S.k >= K_MAX;
  $("rerank").checked = S.rerank; $("rerank").disabled = S.k === 0;
  $("rrNote").hidden = !C.rrNeed || !C.q;
  $("rrNote").textContent = !C.rrNeed ? "" : `Still in search's order. ${S.last && S.last.C.q === C.q ? "Ask again" : "Press Send"} and the reranker reads these chunks${status.hosted ? ", which takes one more live answer" : ""}.`;
  $("s4why").textContent = WHY[C.method] + (S.rerank && S.k > 0 ? RR_WHY : "");
  $("s4stat").textContent = C.k === 0 ? "nothing picked" : `top ${C.q ? Math.min(C.k, C.ranked.length) : C.k} of ${C.cut.chunks.length} go in`;
  const qt = new Set(tokenize(C.q)), inP = new Map(C.ids.map((i, n) => [i, n + 1]));
  const max = Math.max(...C.ranked.map(x => x.s), 1e-9), show = C.ranked.slice(0, Math.max(6, C.k));
  const hy = C.method === "hybrid";
  // hybrid: each hit's two ranks, which say why it's there (only the top 20 of each count), and the score they add up to;
  // numbers only: a bar under a rank only drew the rank again, twelve bars on six hits
  const ranks = r => [["keyword", r.kr], ["vector", r.vr]].map(([l, n]) => `<div class="rr"><span>${l}</span><b>${n ? "#" + n : "–"}</b></div>`).join("")
    + `<div class="rr sum"><span>score</span><b>${r.s.toFixed(4)}</b></div>`;
  const items = show.map((r, n) => {
    const c = C.cut.chunks[r.i], p = inP.get(r.i), sc = C.method === "keyword" ? r.s.toFixed(1) : C.method === "meaning" ? r.s.toFixed(2) : r.s.toFixed(4);
    const up = C.rr && r.was > n + 1 ? `<span class="tag up">↑ was #${r.was}</span>` : "", star = C.gold.has(r.i) ? `<span class="tag gold">★ holds the answer</span>` : "";
    const tags = up || star ? `<div class="tags">${star}${up}</div>` : "";
    const score = hy ? `<div class="scw">${ranks(r)}</div>`
      : `<div class="scw"><div class="sc">${sc}</div><div class="bar"><i style="width:${Math.max(3, 100 * r.s / max).toFixed(0)}%"></i></div></div>`;
    return `<li class="hit${p ? " in" : ""}${hy ? " hy" : ""}" data-i="${r.i}"${p ? ` data-slot="${p}"` : ""}><span class="rk">${p ? slot(p, p, r.i) : n + 1}</span><div><div class="hl">${esc(C.label(c))}</div><div class="sn">${snippet(C.text(c), qt, C.method !== "meaning")}</div>${tags}</div>${score}</li>`;
  });
  // top-k is one cut line: what's above it goes to the model, what's below stays out
  const all = C.ranked.length <= C.k, n = C.ranked.length;
  const kline = C.k === 0 ? "✂ top-k 0 · nothing goes to the model"
    : all ? `✂ top-k ${C.k} · ${n === 1 ? "the one match goes" : `all ${n} matches go`} to the model`
    : `✂ top-k ${C.k} · above the line goes to the model · below stays out`;
  if (items.length) items.splice(Math.min(C.k, items.length), 0, `<li class="kline">${kline}</li>`);
  // no question yet (the page opens on none): one line says what a press will show, in place of the hits and the prompt
  $("s4idle").hidden = !!C.q; $("hits").hidden = !C.q;
  $("s4idle").textContent = `${C.mine ? "Type" : "Pick"} a question to see what search finds${C.mine ? "" : ", and where the chunk with the answer ranks"}.`;
  $("hits").innerHTML = items.length ? items.join("") : `<li class="hit"><span class="rk">–</span><div class="sn">${C.q ? "No chunk shares a word with your question, so keyword search finds nothing." : "Type a question to search."}</div></li>`;
  // hybrid: the sum written out once, for the top hit and the one with the answer (or #2), so the order can be checked by hand
  let fuse = "";
  if (C.rr) fuse = "Reranked: the model picked the first 3. The scores are still search's.";
  else if (hy && C.ranked.length > 1) {
    const gi = C.ranked.findIndex(r => C.gold.has(r.i)), j = gi > 0 && gi < show.length ? gi : 1, a = C.ranked[0], b = C.ranked[j];
    const part = n => n && n <= DEPTH ? `1/${RRF_K + n}` : "0", zero = [a.kr, a.vr, b.kr, b.vr].some(n => !n || n > DEPTH);
    const sum = (r, n) => `<span class="fs">#${n}: ${part(r.kr)} + ${part(r.vr)} = <b>${r.s.toFixed(4)}</b></span>`;
    const tie = a.s.toFixed(4) === b.s.toFixed(4) ? ", a tie to 4 places" : (a.s - b.s) / a.s < .02 ? ", nearly a tie" : "";
    fuse = `Score = 1/(${RRF_K} + keyword rank) + 1/(${RRF_K} + vector rank)${zero ? `, and a rank past ${DEPTH} adds 0` : ""}. ${sum(a, 1)}. ${sum(b, j + 1)}${tie}.`;
  }
  $("fuse").innerHTML = fuse;
  const more = C.cut.chunks.length - show.length;  // of all the chunks, not just the ones that scored: "top 3 of 124" above
  $("s4note").textContent = show.length && more > 0 ? `The other ${more} chunks scored lower.` : "";
  let g = "", miss = true;
  if (C.qi >= 0) {
    if (!C.gold.size) g = goldOf(C.qi, "jordan").length ? "No chunk Riley may read holds the answer: it's in the private article, and the code took that out before the search."
      : "No chunk holds the answer: the help center doesn't cover this.";
    else {
      const best = C.ranked.findIndex(r => C.gold.has(r.i)), how = HOW[C.method], was = best >= 0 ? C.ranked[best].was : 0;
      // sent but not first: say why the top hit isn't the answer (search ranks likeness, not answers); not a miss, so not red
      miss = !(best >= 0 && best < C.k);
      g = best < 0 ? "★ The chunk with the answer shares no words with the question, so keyword search never finds it."
        : C.rr && best < C.k ? was > best + 1 ? `★ Reranking moved the chunk with the answer from #${was} to #${best + 1}${was > C.k ? ", so now the model reads it" : ""}.` : ""
        : best === 0 ? ""
        : best < C.k ? `★ The chunk with the answer ranks #${best + 1}: search ranks by ${how}, not by what answers the question. It's in the top ${C.k}, so the model still reads it.`
        : `★ The chunk with the answer ranks #${best + 1}: below the top ${C.k}, so it's left out.`;
    }
  }
  $("goldline").textContent = g;
  $("goldline").classList.toggle("miss", !!g && miss);
}

// The answer's chunk wasn't sent: say which method ranked it where, then what would send it: another method that ranks it
// in the top k (the best rank; the default on a tie), else a bigger top-k. Vector alone ranks the pan question's #7, and
// a page left on Vector said only "ranked #7", so it read as if the default had failed (renderAnswer)
function missLine(c) {
  const r = c.goldRank[c.method], dflt = KNOB_BASE.method;
  if (c.rr) return r && r <= DEPTH ? "The reranker didn't pick the chunk with the answer, so it was left out." : "The reranker reads search's 20 best chunks, and the one with the answer wasn't there.";
  const s = r ? `${METHOD[c.method]} search ranked the chunk with the answer #${r}, so it was left out.` : `${METHOD[c.method]} search never found the chunk with the answer.`;
  const [m, n] = Object.entries(c.goldRank).filter(([m, n]) => m !== c.method && n && n <= c.k)
    .sort((a, b) => a[1] - b[1] || (b[0] === dflt) - (a[0] === dflt))[0] || [];
  // no top-k reaches it and the default search doesn't either: reranking does (the skillet question, #12)
  if (c.rrRank && c.rrRank <= c.k && m !== dflt && !(r && r <= K_MAX)) return `${s} With reranking it's #${c.rrRank}, so it would go to the model.`;
  if (m) return `${s} ${METHOD[m]} search${m === dflt ? ", the default," : ""} ranks it #${n}, so it would go to the model.`;
  return r && r <= K_MAX ? `${s} With top-k ${r} it would go to the model.` : s;
}

function renderPrompt() {
  const r = $("rule");
  r.checked = S.rule; r.disabled = S.k === 0;
  $("s5stat").textContent = C.q ? `≈ ${C.tokens} tokens` : "";
  $("s5idle").hidden = !!C.q; $("prompt").hidden = !C.q;
  $("s5idle").textContent = `${C.mine ? "Type" : "Pick"} a question to see the prompt the model is sent, chunks and all.`;
  let h = `<span class="role">SYSTEM</span><span class="p-sys">${esc(C.system)}</span>\n\n<span class="role">USER</span>`;
  if (C.k === 0) h += `<span class="p-q">${esc(C.user)}</span>`;
  else {
    const cut = C.user.indexOf("\n\n") + 2, head = C.user.slice(0, cut), rest = C.user.slice(cut);
    const qAt = rest.lastIndexOf("\n\nQuestion: ");
    const arts = rest.slice(0, qAt).split(/\n\n(?=\[\d+\] )/);
    h += esc(head) + arts.map(a => {
      const m = /^\[(\d+)\]/.exec(a), nl = a.indexOf("\n");
      return m ? `<span class="p-art" data-slot="${m[1]}"><span class="p-lbl">${slot(m[1], m[0], C.ids[m[1] - 1])}${esc(a.slice(m[0].length, nl))}</span>${esc(a.slice(nl))}</span>` : esc(a);
    }).join("\n\n") +
      `\n\n<span class="p-q">${esc(rest.slice(qAt + 2))}</span>`;
  }
  $("prompt").innerHTML = h;
}

// ---- Evals: 68 questions whose right chunk is known, run through each search ------------------------------------------
// The questions' similarities ship in rag_evals.json (loaded on the press), so every test runs here, on your cut and top-k.
// The reranker's picks are recorded, for the cut by heading only.
let EV = null, evState = "idle", evFresh = false;
const evCache = new Map();
function evalLists(cutId) {
  if (evCache.has(cutId)) return evCache.get(cutId);
  const v = viewOf("riley"), cut = v.CUT[cutId], heading = cutId === "heading", n = cut.chunks.length;
  const docs = cut.chunks.map(c => tokenize(heading ? `${v.A[c.a].title} ${c.section} ${c.text}` : `${v.A[c.a].title} ${v.W[c.a].slice(c.s, c.e).join(" ")}`));
  const raw = Uint8Array.from(atob(EV.sims[cutId]), x => x.charCodeAt(0)), at = j => raw[2 * j] + 256 * raw[2 * j + 1];
  const gold = EV.gold.map(g => heading ? new Set(g) : new Set(cut.chunks.flatMap((c, i) => g.some(h => { const x = v.CUT.heading.chunks[h]; return x.a === c.a && c.s < x.e && c.e > x.s; }) ? [i] : [])));
  const out = { gold, keyword: [], meaning: [], hybrid: [] };
  EV.questions.forEach((q, e) => {
    const kw = bm25(docs, q), vec = byScore(Array.from({ length: n }, (_, i) => at(e * n + i)));
    for (const [m, l] of [["keyword", kw], ["meaning", vec], ["hybrid", fuse(kw, vec)]]) out[m].push(l.map(x => x[1]));
  });
  evCache.set(cutId, out);
  return out;
}
async function runEvals() {
  if (evState === "loading") return;
  if (!EV) {
    evState = "loading"; renderEvals();
    try { const r = await fetch(main.dataset.evals); if (!r.ok) throw new Error(r.status); EV = await r.json(); }
    catch (e) { evState = "err"; renderEvals(); return; }
  }
  evState = "done"; evFresh = true; renderEvals(); evFresh = false;
  $("evOut").querySelector(".ev-row.on")?.scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "nearest" });
}
function renderEvals() {
  $("evals").hidden = C.mine;  // the tests are about Copper Pot's help center
  if (C.mine) return;
  const done = evState === "done";
  $("evRun").hidden = done; $("evRun").disabled = evState === "loading";
  $("evRun").textContent = evState === "loading" ? "Running…" : "Run the 68 tests";
  $("evErr").hidden = evState !== "err";
  $("evOut").hidden = !done;
  $("evStat").textContent = "";
  if (!done) return;
  const L = evalLists(C.cutId), k = S.k, canRr = C.cutId === "heading";
  const rows = [["keyword", 0], ["meaning", 0], ["hybrid", 0], ...(canRr ? [[S.method, 1]] : [])];
  const list = (m, rr, e) => rr ? [...EV.picks[m][e], ...L[m][e].filter(i => !EV.picks[m][e].includes(i))] : L[m][e];
  let mine = null;
  const h = rows.map(([m, rr]) => {
    const rank = EV.questions.map((_, e) => list(m, rr, e).findIndex(i => L.gold[e].has(i)) + 1), ok = rank.map(n => n > 0 && n <= k);
    const on = m === S.method && !!rr === (S.rerank && canRr), n = ok.filter(Boolean).length, name = METHOD[m] + (rr ? " + rerank" : "");
    if (on) mine = { ok, rank, n, name };
    return `<div class="ev-row${on ? " on" : ""}"><div class="ev-l"><b>${name}</b>${on ? "<small>your settings</small>" : ""}</div>`
      + `<div class="ev-g${evFresh ? " fresh" : ""}" role="img" aria-label="${name}: ${n} of ${ok.length} questions found">${ok.map((y, e) => `<i class="${y ? "y" : "n"}" style="--e:${e}" title="${esc(EV.questions[e])} · ${rank[e] ? `right chunk is #${rank[e]}` : "right chunk not found"}"></i>`).join("")}</div>`
      + `<div class="ev-n"><b>${n}</b> of ${ok.length}<small>${Math.round(100 * n / ok.length)}%</small></div></div>`;
  }).join("");
  $("evRows").innerHTML = h;
  $("evStat").textContent = `${mine.n} of ${EV.questions.length} with your settings`;
  $("evNote").textContent = (k === 0 ? "Top-k is 0, so nothing is sent and every test fails. " : "") + (canRr ? "" : "Reranking was tested only with chunks cut by heading. ")
    + "Change the cut, the method or top-k above, and the counts change. This checks the search, not the answer.";
  const miss = mine.ok.flatMap((y, e) => y ? [] : [e]);
  $("evMiss").hidden = !miss.length || k === 0;
  $("evMiss").innerHTML = `<span class="clbl">Questions it missed</span><div class="crow">${miss.slice(0, 5).map(e => `<button type="button" class="chip" data-e="${e}">${esc(EV.questions[e])}</button>`).join("")}</div>`
    + `<small class="note">${miss.length > 5 ? `and ${miss.length - 5} more. ` : ""}Press one to ask it${status.hosted ? " (uses a live answer)" : ""}.</small>`;
}

function staleWords() {
  if (C.rec) return ["Settings changed. This setting has a recorded answer, so asking again is free.", "Settings changed · free"];
  if (LIVE.has(C.promptKey)) return ["Settings changed. Ask again to see the answer you already got.", "Settings changed"];
  if (C.rrNeed && status.hosted && status.left > 1) return [`Settings changed. Ask again: one live answer to rerank, one to answer (${status.left} of ${status.per_day} left today).`, `Settings changed · ${status.left} live left`];
  if (!status.hosted) return ["Settings changed. Ask again to ask the model.", "Settings changed"];
  if (status.left > 0) return [`Settings changed. Ask again to ask the model live (${status.left} of ${status.per_day} left today).`, `Settings changed · ${status.left} live left`];
  return ["Settings changed. Today's live answers are used up: a sample question or a broken setting still plays a recorded answer.", "No live answers left today"];
}
// The answer is a chat with Penny, as on the trace simulator: your question, her typing, then her reply with its
// citations. Under the reply, outside the bubble, step 6 grades it: recorded or live, grounded or not, and where the
// chunk with the answer went. One exchange at a time: a changed knob dims it until you ask again.
const TYPING = `<p class="pen typing" aria-label="Penny is typing"><i></i><i></i><i></i></p>`;
let staleHtml = "";
function renderAnswer() {
  const box = $("answer"), L = S.last, waiting = busy || S.asking, stale = !waiting && isStale();
  box.classList.toggle("stale", stale);
  document.body.classList.toggle("stale", stale);
  const [long, short] = staleWords();
  const sh = `<span>${esc(long)}</span><button class="btn small" type="button" data-act="again">Ask again</button>`;
  if (sh !== staleHtml) $("staleNote").innerHTML = staleHtml = sh;  // only when it changes, so the button keeps focus
  $("staleText").textContent = short;
  const q = waiting ? C.q : L ? L.C.q : "", me = q ? `<p class="me">${esc(q)}</p>` : "";
  const put = (msgs, grade = "") => { $("ansBody").innerHTML = `<div class="msgs">${msgs}</div>${grade}`; };
  if (waiting) return put(me + TYPING);
  if (!L) return put(C.mine ? `<p class="pen ans-text">Ask me something your text answers.</p>`
    : `<p class="idle">Pick a question above and watch each step, from the articles to Penny's answer.</p>`);  // the page opens here, as the red-team simulator does
  box.classList.toggle("nolive", !L.ans);
  if (!L.ans) {
    return put(me + `<div class="pen nolive"><p class="ans-text">${esc(L.err.message)}</p>` +
      (L.err.status === 429 ? `<button class="btn small ghost" type="button" data-act="reset">Back to a recorded setting</button>` : "") + `</div>`);
  }
  const v = verdictOf(L), a = L.ans;
  const kind = `<b class="kind${a.kind === "live" ? " live" : ""}" id="ansBadge">${a.kind === "live" ? "Live answer" : "Recorded answer"}</b>`;
  const txt = a.text ? esc(a.text).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/\[(\d)\]/g, (m, n) => +n >= 1 && +n <= L.C.ids.length ? `<button type="button" class="cite" data-cite="${n}"${stale ? "" : ` data-slot="${n}"`} aria-label="Source ${n}">${n}</button>` : m).replace(/\n/g, "<br>")
    : "(The model sent back an empty answer.)";
  let check = "", cls = "";
  const c = L.C;
  if (c.k === 0) { check = "The model never saw the articles."; cls = "bad"; }
  else if (c.qi >= 0 && !c.gold.size && goldOf(c.qi, "jordan").length) {
    check = `${v === "idk" ? "Right call: only a private article has this answer, and Riley can't read it." : "The answer is in a private article Riley can't read."} <button type="button" class="linkbtn" data-act="who" data-who="jordan">Ask it as Jordan</button>`; cls = v === "idk" ? "good" : "bad";
  }
  else if (c.qi >= 0 && !c.gold.size) { check = v === "idk" ? "Right call: no article has this answer." : "No article has this answer."; cls = v === "idk" ? "good" : "bad"; }
  else if (c.qi >= 0) {
    const n = c.ids.findIndex(i => c.gold.has(i));
    const sent = `Sent ${c.ids.length} of ${c.cut.chunks.length} chunks. `;  // the run in one line, beside the answer
    if (n >= 0) { check = sent + `The answer is in chunk ${stale ? `<span class="slot">${n + 1}</span>` : slot(n + 1)}.` + (c.who === "jordan" && !goldOf(c.qi, "riley").length ? ` It's private: a customer doesn't get it. <button type="button" class="linkbtn" data-act="who" data-who="riley">Ask it as Riley</button>` : ""); cls = "good"; }
    else { check = sent + missLine(c); cls = "bad"; }
  }
  else if (v === "idk" || v === "ask") {  // your own question: say what went in, so the call reads as one, not a bug (UAT rows 740, 741)
    const t = [...new Set(c.ids.map(i => c.arts[c.cut.chunks[i].a].title))].map(x => `<i>${esc(x)}</i>`);
    const from = c.mine ? "your text" : t.length > 1 ? `${t.slice(0, -1).join(", ")} and ${t.at(-1)}` : t[0];
    check = `Sent ${c.ids.length} of ${c.cut.chunks.length} chunks, from ${from}. ` + (v === "idk"
      ? "Penny found no answer in them, so she said she doesn't know instead of guessing."
      : "She can only offer what's in them, so she asked what you mean.");
  }
  const secs = (a.ms / 1000).toFixed(1);
  const meta = `${kind} · ${esc(a.model || "the model")} · took ${secs} s`;  // recorded or live, said once, in the small print
  put(me + `<div class="pen"><p class="ans-text">${txt}</p></div>`,
    `<div class="grade"><div class="gr-head"><span class="st-n" title="Step 6 · Answer">6</span><span class="verdict ${v}">${VERDICT[v]}</span></div>` +
    `${check ? `<p class="check ${cls}">${check}</p>` : ""}<p class="meta">${meta}</p></div>`);
}

// ---- Run ----------------------------------------------------------------------------------------------------------
function showAnswer() {
  const r = $("answer").getBoundingClientRect();
  if (r.top < 70 || r.bottom > innerHeight) $("answer").scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: r.height > innerHeight - 90 ? "start" : "nearest" });
}
function railFlash() {
  if (REDUCED) return new Promise(res => setTimeout(res, 600));  // still dots, the same short wait: question, then reply
  const links = [...document.querySelectorAll("#rail a")];
  links.forEach((a, n) => setTimeout(() => { a.classList.add("lit"); setTimeout(() => a.classList.remove("lit"), 420); }, n * 130));
  return new Promise(res => setTimeout(res, links.length * 130 + 260));
}
async function getAnswer(c) {
  if (c.rec) return { text: c.rec[0], ms: c.rec[1], model: MODEL, kind: "recorded" };
  if (LIVE.has(c.promptKey)) return LIVE.get(c.promptKey);
  if (status.hosted && status.left === 0) {
    throw Object.assign(new Error(`You've used today's ${status.per_day} live answers. The recorded answers and every knob still work, and live answers start again at midnight UTC.`), { status: 429 });
  }
  const body = { q: c.q, k: c.k, rule: c.rule };
  if (c.mine) body.parts = c.ids.map(i => ({ label: c.label(c.cut.chunks[i]), text: c.ptext(c.cut.chunks[i]) }));
  else { body.cut = c.cutId; body.who = c.who; body.ids = c.ids; }
  S.asking = true; renderAnswer(); renderRail();
  try {
    const r = await post("/api/tools/rag/answer", body);
    if (r.left !== null && r.left !== undefined) status.left = r.left;
    const a = { text: r.answer, ms: r.ms, model: r.model, kind: "live" };
    LIVE.set(c.promptKey, a);
    return a;
  } catch (e) {
    if (!e.status) e.message = "The simulator couldn't reach the server. Check your connection and press Send again.";
    throw e;
  } finally { S.asking = false; }
}
async function run(user = true) {
  if (busy || !D) return;
  back = null;
  render();
  if (user && !C.q) { $("q").focus(); return; }
  busy = true; render();
  try {
    if (S.method !== "keyword" && C.emb.state === "pending") { await flushEmbed(); render(); }
    let rrErr = null;
    if (C.rrNeed) { try { await fetchRerank(C.rrNeed); } catch (e) { rrErr = e; } render(); }
    const c = C, flash = user ? railFlash() : Promise.resolve();  // Penny types while the rail lights the six steps
    let ans = null, err = null;
    try { if (rrErr) throw rrErr; ans = await getAnswer(c); } catch (e) { err = e; }
    await flash;
    S.last = { C: c, ans, err };
  } finally {
    busy = false;
    render();
  }
  if (asked) { const a = asked; asked = null; return window.RAG.show(...a); }
  if (reveal) { reveal = false; showAnswer(); }
}
const set = o => Object.assign(S, o);
function applyPreset(key, was = null) {
  const p = PRESETS[key];
  set({ docs: "cp", q: D.questions[p.q], ...KNOB_BASE, show: null, preset: key, was });
  set(p.set); mineOpen = false; return run();
}
// The quiz's See it in the simulator (web/tools/quiz.js): a sample question with the usual settings, and o on top.
let asked = null;  // pressed before the data came: shown once it has
window.RAG = { show(q, o) { if (busy || !D) { asked = [q, o]; return; } mineOpen = false; back = null; reveal = true; set({ docs: "cp", q: D.questions[q], ...KNOB_BASE, show: null, preset: null, was: null, ...o }); return run(); } };
const change = o => { back = null; if (Object.keys(o).some(k => k in KNOB_BASE)) S.was = null; set(o); render(); };
const focusCallout = () => $("callout").querySelector("button")?.focus({ preventScroll: true });
function backToCopperPot() {
  mineOpen = false;
  set({ docs: "cp", q: D.questions[0], ...KNOB_BASE, preset: null, show: null });
  run(false);
}

// ---- wiring -------------------------------------------------------------------------------------------------------
function wire() {
  $("ask").addEventListener("submit", e => {  // the box is a chat's: what you type is asked on Send, then it clears
    e.preventDefault();
    if (busy) return;
    const v = $("q").value.trim();
    if (!v && S.last?.ans && !isStale()) { $("q").focus(); return; }  // nothing new to ask
    if (v) {
      set({ q: v, show: null }); back = null; $("q").value = "";
      if (S.preset && v !== D.questions[PRESETS[S.preset].q]) S.preset = null;
    }
    reveal = innerWidth < 900; run();
  });
  $("runBar").addEventListener("click", () => { reveal = true; run(); });
  $("try").querySelector(".crow").insertAdjacentHTML("beforeend", TRY.map(q => `<button type="button" class="chip" data-q="${q}">${esc(D.questions[q])}</button>`).join(""));
  $("breaks").querySelector(".crow").insertAdjacentHTML("beforeend", Object.entries(PRESETS).map(([k, p]) => `<button type="button" class="chip brk" data-p="${k}">${esc(p.label)}</button>`).join(""));
  document.querySelectorAll(".chips .crow").forEach(r => {  // the row fades at its right edge until it's scrolled to the end
    const f = () => r.classList.toggle("end", r.scrollLeft + r.clientWidth >= r.scrollWidth - 2);
    r.addEventListener("scroll", f, { passive: true }); addEventListener("resize", f); f();
  });
  document.addEventListener("click", e => {
    const t = e.target.closest("button, a, .mslot");
    if (!t || busy && t.closest("#rs") && !t.matches(".cite, .art, .tabs button, #moreArts, button.slot, .mslot, .back, .tg")) return;
    if (t.matches("#try .chip, #breaks .chip, [data-act]")) reveal = true;
    if (t.matches("#try .chip")) { set({ docs: "cp", q: D.questions[+t.dataset.q], preset: null, show: null }); mineOpen = false; run(); }
    else if (t.matches("#breaks .chip")) applyPreset(t.dataset.p);
    else if (t.dataset.act === "fix") { S.was = snapshot(); set(PRESETS[S.preset].fix.set); run().then(focusCallout); }
    else if (t.dataset.act === "rebreak") applyPreset(S.preset, snapshot()).then(focusCallout);
    else if (t.dataset.act === "reset") backToCopperPot();
    else if (t.dataset.act === "again") run();
    else if (t.dataset.act === "who") { reveal = true; back = null; set({ who: t.dataset.who, show: null, preset: null }); run(); }
    else if (t.matches("#whoSeg button")) change({ who: t.dataset.v, show: null });
    else if (t.id === "evRun") runEvals();
    else if (t.matches("#evMiss .chip")) { reveal = true; set({ q: EV.questions[+t.dataset.e], preset: null, show: null }); run(); }
    else if (t.matches("#cutSeg button")) change({ cut: t.dataset.v });
    else if (t.matches("#sizeSeg button")) change({ size: +t.dataset.v });
    else if (t.matches("#ovSeg button")) change({ ov: +t.dataset.v });
    else if (t.matches("#methSeg button")) change({ method: t.dataset.v });
    else if (t.id === "kDown") change({ k: Math.max(0, S.k - 1) });
    else if (t.id === "kUp") change({ k: Math.min(K_MAX, S.k + 1) });
    else if (t.matches("button.slot[data-go]")) jumpTo(+t.dataset.go, t);
    else if (t.matches(".mslot")) jumpTo(+t.dataset.i, t);
    else if (t.id === "backBtn") goBack();
    else if (t.matches("#mapLegend .tg")) {
      const k = +t.dataset.t;
      if (!offTopics.delete(k)) offTopics.add(k);
      renderMap(); $("mapLegend").querySelector(`[data-t="${k}"]`).focus();
    }
    else if (t.matches(".art") && e.target.closest(".slot")) jumpTo(C.ids[+e.target.closest(".slot").dataset.slot - 1], e.target.closest(".slot"));
    else if (t.matches(".art")) { change({ show: +t.dataset.a }); $("st2").scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "start" }); }
    else if (t.id === "tabCp") { if (S.docs === "mine") backToCopperPot(); else { mineOpen = false; render(); } }
    else if (t.id === "moreArts") { $("arts").classList.toggle("fold"); renderDocs(); }
    else if (t.id === "tabMine") { mineOpen = true; render(); $("mine").focus(); }
    else if (t.id === "backCp") backToCopperPot();
    else if (t.id === "useMine") {
      const v = $("mine").value.trim();
      if (!v) { $("mine").focus(); return; }
      set({ docs: "mine", mine: v, q: "", preset: null, show: null, cut: "heading", k: Math.max(1, S.k) });
      mineOpen = true; S.last = null; render();
      $("q").focus();
    }
    else if (t.classList.contains("cite")) {  // a citation opens the chunk it cites; after a change, the chunk now at the same words
      const L = S.last, oc = L && L.C.cut.chunks[L.C.ids[+t.dataset.cite - 1]];
      if (!oc || L.C.mine !== C.mine) return;
      let i = C.cut.chunks.findIndex(c => c.a === oc.a && c.s === oc.s);
      if (i < 0) i = C.cut.chunks.findIndex(c => c.a === oc.a && c.s <= oc.s && oc.s < c.e);
      if (i >= 0) jumpTo(i, t);
    }
  });
  const slotOf = t => t instanceof Element && t.closest("[data-slot]")?.dataset.slot || "";
  document.addEventListener("pointerover", e => { if (e.pointerType !== "touch") lightSlot(slotOf(e.target)); });
  document.addEventListener("pointerdown", e => { if (e.pointerType === "touch") lightSlot(slotOf(e.target)); });
  document.addEventListener("focusin", e => lightSlot(slotOf(e.target)));
  $("chunks").addEventListener("scroll", e => { e.target._top = e.target.scrollTop; });
  $("pick").addEventListener("change", e => change({ show: +e.target.value }));
  $("rule").addEventListener("change", e => change({ rule: e.target.checked }));
  $("rerank").addEventListener("change", e => change({ rerank: e.target.checked }));
  const tip = $("tip");
  const showTip = e => {
    const el = e.target.closest("[data-i], [data-q]");
    if (!el || !C) { tip.style.display = "none"; return; }
    if (el.dataset.q) tip.innerHTML = `<b>Your question</b><br>${esc(C.q)}`;
    else {
      const i = +el.dataset.i, c = C.cut.chunks[i];
      tip.innerHTML = `<b>${esc(C.label(c))}</b>${C.emb.sim ? `<br>similarity ${C.emb.sim[i].toFixed(2)}` : ""}`;
    }
    tip.style.display = "block";
    const x = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8), y = Math.min(e.clientY + 14, innerHeight - tip.offsetHeight - 8);
    tip.style.left = x + "px"; tip.style.top = y + "px";
  };
  $("mapSvg").addEventListener("pointermove", showTip);
  $("mapSvg").addEventListener("pointerdown", showTip);  // a tap reads a dot on a phone, until the next tap
  $("mapSvg").addEventListener("pointerleave", e => { if (e.pointerType !== "touch") tip.style.display = "none"; });
  document.addEventListener("pointerdown", e => { if (!$("mapSvg").contains(e.target)) tip.style.display = "none"; });
  addEventListener("scroll", () => { if (matchMedia("(hover: none)").matches) tip.style.display = "none"; }, { passive: true });
  let lastW = innerWidth;
  addEventListener("resize", () => { if (Math.abs(innerWidth - lastW) > 40) { lastW = innerWidth; renderMap(); } });
  addEventListener("scroll", queuePin, { passive: true });
  addEventListener("resize", () => { fitRail(); queuePin(); });
}

async function load() {
  const json = url => fetch(url).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
  try {
    const [d, a, st] = await Promise.all([json(main.dataset.data), json(main.dataset.answers), json("/api/tools/rag").catch(() => null)]);
    D = d; ANS = a.answers; PICKS = a.picks; MODEL = a.model;
    if (st) Object.assign(status, st, { known: true });
  } catch (e) {
    $("ansBody").innerHTML = `<div class="msgs"><p class="pen ans-text">The simulator didn't load. Reload the page to try again.</p></div>`;
    return;
  }
  wire();
  window.__rs = { S, compute, set, render, run, status, EMB, LIVE, RR, D, ANS, evalLists, get C() { return C; }, get busy() { return busy; } };
  render();  // no question yet: a press plays the first run, so the reader sees it start (UAT row 739)
  pinRail();
  main.dataset.ready = "1";
  if (asked) { const a = asked; asked = null; window.RAG.show(...a); }
}
load();
})();
