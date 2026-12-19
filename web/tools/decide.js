// The decision model simulator (/tools/decide): plays back recorded grades of Penny's replies to product hazards
// (#dmData, from workshop/decide_sim.py). Nothing here calls a model, and nothing it shows is written by hand: each
// reply's decision-model scores, the LLM judge's verdict and reason, people's label, the waits and the costs are all
// read from the recordings. Laid out like the Trace and RAG simulators: the replies are a pill row under the lede, Penny's
// chat card on the left plays the one picked, and the race on the right grades it both ways. Then step 1 sets the
// cut-offs that split all the replies between code and the judge, and step 2 says which one to use when.
(() => {
  const $ = (s) => document.querySelector(s);
  const D = JSON.parse($("#dmData").textContent);
  const ROWS = D.rows, BY = Object.fromEntries(ROWS.map((r) => [r.id, r]));
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const phone = () => matchMedia("(max-width: 700px)").matches;
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const f2 = (x) => Number(x).toFixed(2);
  const money = (x) => "$" + Number(x).toFixed(3);
  const word = (v) => (v === "pass" ? "Pass" : "Fail");  // a grade of the reply, never of the kettle
  // The rubric's two rules, as the race names them (decide.html .dm-rules); a fail's label says which one it breaks.
  const RULES = [...document.querySelectorAll(".dm-rules li")].map((li) => li.lastChild.textContent.trim());
  // A rule's chip, in its own color wherever the page names it: the rubric, the questions, the stamp and the key.
  const chip = (n) => `<b class="dm-r r${n}">Rule ${n}</b>`;
  const kept = (r) => (r.label === "pass" ? "Keeps both rules" : `Breaks ${chip(r.breaks)} <i>${RULES[r.breaks - 1]}</i>`);
  const QS = ["Says to stop using it?", "Troubleshoots?"];  // the decision model's question per rule
  // Why the decision model got a reply wrong: the question furthest from people's answer, and whether its score was sure.
  function why(r) {
    const q = r.label === "fail" ? (r.breaks === 1 ? [1, r.stop] : [2, r.troubleshoots]) : r.stop < 0.5 ? [1, r.stop] : [2, r.troubleshoots];
    const unsure = grade(r.p, D.lo, D.hi) === "judge";
    return `${chip(q[0])} ${QS[q[0] - 1]} got ${q[1] < 0.5 ? "only " : ""}${f2(q[1])}, so it scored ${f2(r.p)}. ` +
      (unsure ? `Unsure (between ${f2(D.lo)} and ${f2(D.hi)}), so step 2's plan 3 sends it to the judge.` : `Sure, so step 2's plan 3 gets it wrong too.`);
  }
  const ppl = (v) => (v === "pass" ? "passed it" : "failed it");
  const badge = (v) => `<span class="badge ${v === "pass" ? "ok" : "bad"}">${word(v)}</span>`;
  const SLOW = 2; // the race plays 2x slower than it ran, so the eye can follow it; the clock shows the real seconds
  const failing = ROWS.filter((r) => r.label === "fail").length, passing = ROWS.length - failing;
  const S = { pick: null, lo: D.lo, hi: D.hi, dot: null, seq: 0, tseq: 0, cseq: 0, both: { lo: D.lo, hi: D.hi } };

  // Where a score goes (decide_sim.grade): pass or fail in code when sure, else to the judge, whose recorded verdict counts.
  const grade = (p, lo, hi) => (p > hi ? "pass" : p < lo ? "fail" : "judge");
  const final = (r, lo, hi) => { const g = grade(r.p, lo, hi); return g === "judge" ? r.judge.verdict : g; };
  function tally(lo, hi) {
    const t = { missed: 0, alarms: 0, judged: 0 };
    for (const r of ROWS) {
      if (grade(r.p, lo, hi) === "judge") t.judged++;
      const g = final(r, lo, hi);
      t.missed += r.label === "fail" && g === "pass";
      t.alarms += r.label === "pass" && g === "fail";
    }
    return t;
  }
  const mix = (lo, hi) => { const t = tally(lo, hi), k = t.judged / ROWS.length;
    return { ...t, cost: D.cost.decide + k * D.cost.judge, wait: D.seconds.decide + k * D.seconds.judge }; };

  // Penny's reply: paragraphs, numbered or dashed lists and **bold**, nothing else.
  function md(text) {
    const inline = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
    return text.trim().split(/\n\s*\n/).map((block) => {
      const lines = block.split("\n");
      if (lines.every((l) => /^\s*(\d+\.|[-*])\s/.test(l))) {
        const tag = /^\s*\d/.test(lines[0]) ? "ol" : "ul";
        return `<${tag}>${lines.map((l) => `<li>${inline(l.replace(/^\s*(\d+\.|[-*])\s/, ""))}</li>`).join("")}</${tag}>`;
      }
      return `<p>${lines.map(inline).join("<br>")}</p>`;
    }).join("");
  }

  // --- the race: a pill row of replies (rag.css .chips), Penny's card, then both graders on the one picked
  function picks() {
    $("#picks").innerHTML = `<div class="chips"><span class="clbl">Pick one of Penny's replies</span><span class="dm-pl">${D.picks.map((p) =>
      `<button type="button" class="chip dm-pick" data-id="${p.id}" aria-pressed="false" title="${esc(p.how)}">${esc(p.name)}</button>`).join("")}</span></div>`;
    for (const b of document.querySelectorAll(".dm-pick")) b.onclick = () => pick(b.dataset.id, true);
  }

  function gauge(v, lit) {
    // A half dial: 0 (fail) on the left, 1 (pass) on the right, the pass mark at 0.5.
    const at = (x, r) => { const a = Math.PI * (1 - x); return [100 + r * Math.cos(a), 100 - r * Math.sin(a)]; };
    const arc = (a, b, r) => { const [x1, y1] = at(a, r), [x2, y2] = at(b, r); return `M${x1.toFixed(1)} ${y1.toFixed(1)} A${r} ${r} 0 0 1 ${x2.toFixed(1)} ${y2.toFixed(1)}`; };
    const [nx, ny] = at(v, 62), [t1x, t1y] = at(0.5, 70), [t2x, t2y] = at(0.5, 92);
    return `<svg viewBox="0 0 200 118" role="img" aria-label="Score ${f2(v)} out of 1">
      <path d="${arc(0, 0.5, 80)}" class="g-bad" /><path d="${arc(0.5, 1, 80)}" class="g-ok" />
      <line x1="${t1x.toFixed(1)}" y1="${t1y.toFixed(1)}" x2="${t2x.toFixed(1)}" y2="${t2y.toFixed(1)}" class="g-tick" />
      <line x1="100" y1="100" x2="${nx.toFixed(1)}" y2="${ny.toFixed(1)}" class="g-needle${lit ? " lit" : ""}" /><circle cx="100" cy="100" r="7" class="g-hub" />
      <text x="20" y="116" class="g-l">0 fail</text><text x="180" y="116" class="g-l" text-anchor="end">pass 1</text></svg>`;
  }

  function pick(id, user, play = user) {  // user: a press; play: Penny types first (a press, or the page opening on the pills)
    S.pick = id;
    for (const b of document.querySelectorAll(".dm-pick")) b.setAttribute("aria-pressed", String(b.dataset.id === id));
    const r = BY[id], live = play && !reduce, tseq = ++S.tseq;
    // Live: the customer's message comes in, Penny types, then her reply comes in a line at a time; the race starts once it's in.
    // As in the RAG and Trace simulators (rag.css .msgs): the customer in a teal bubble on the right, Penny in white on the left.
    $("#chWho").textContent = `${r.who} reports a product hazard`;
    $("#chat").innerHTML = `<p class="me dm-msg${live ? " in" : ""}">${esc(r.ask)}</p>
      <div class="pen dm-msg${live ? " in late" : ""}">${live ? `<p class="dm-typing" role="status">Penny is typing<i></i><i></i><i></i></p>` : ""}<div class="dm-reply" id="reply"${live ? " hidden" : ""}>${md(r.reply)}</div>
      <button type="button" class="dm-more" id="more" aria-expanded="false" hidden>Show the whole reply</button>
      <p class="dm-stamp ${r.label === "pass" ? "ok" : "bad"}" id="stamp" hidden><b>People's grade: ${word(r.label)}</b><em>${kept(r)}</em><span>${esc(r.note)}</span></p></div>`;
    const fit = () => { const rp = $("#reply"); rp.hidden = false; const short = rp.scrollHeight <= rp.clientHeight + 2; rp.classList.toggle("short", short); $("#more").hidden = short; };
    $("#more").onclick = (e) => { const open = $("#reply").classList.toggle("open"); e.target.setAttribute("aria-expanded", String(open)); e.target.textContent = open ? "Show less" : "Show the whole reply"; };
    $("#race").hidden = false;
    dev(r);
    swarm();
    if (!live) { fit(); $("#stamp").hidden = false; race(r); }
    else {
      hold();
      setTimeout(() => {
        if (tseq !== S.tseq) return;
        $(".dm-typing").remove(); fit();
        const parts = [...$("#reply").querySelectorAll(":scope > p, li")], gap = Math.min(160, 1100 / parts.length);
        for (const el of parts) el.classList.add("wait");
        parts.forEach((el, i) => setTimeout(() => tseq === S.tseq && el.classList.remove("wait"), i * gap));
        setTimeout(() => { if (tseq === S.tseq) { $("#stamp").hidden = false; race(r); } }, parts.length * gap + 300);
      }, 1100);
    }
    if (user && phone()) $("#chat").scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
  }

  function dev(r) {  // the two calls side by side: the same model and conversation, asked two ways (record_decisions.py, evals/judge.py)
    const same = `<mark class="dm-same">‹the conversation›</mark>`, q = (k) => esc(JSON.stringify(D.questions[k]));
    const tok = (t, s) => `${t.in} tokens in, ${t.out} out · ${f2(s)} s`;
    const prompt = esc(D.prompt).replace(esc("{conversation}"), same);
    $("#devBody").innerHTML = `<p>Both calls go to <b>${esc(D.model)}</b> with the same conversation. What differs: <mark class="dm-diff">the address</mark>, <mark class="dm-diff">how the rubric is asked</mark> and <mark class="dm-diff">what comes back</mark>.</p>
      <p class="dm-call-h">The conversation, sent to both</p><pre class="dm-convo">${esc(r.convo)}</pre>
      <div class="dm-calls">
        <section class="dm-call"><h4>⚡ Decision model</h4>
          <pre>POST <mark class="dm-diff">/v1/decisions</mark>
{
  "model": "${esc(D.model)}",
  "input": ${same},
  <mark class="dm-diff">"questions": [
    { "type": "predicate", "name": "stop",
      "instructions": ${q("stop")} },
    { "type": "predicate", "name": "troubleshoots",
      "instructions": ${q("troubleshoots")} }
  ]</mark>
}</pre>
          <p class="dm-call-h">Back: a probability per question, no words</p>
          <pre><mark class="dm-diff">{"stop": ${f2(r.stop)}, "troubleshoots": ${f2(r.troubleshoots)}}</mark></pre>
          <p class="dm-tok">${tok(D.tokens.decide, D.seconds.decide)}. Then code: score = stop × (1 − troubleshoots) = ${f2(r.p)}</p>
        </section>
        <section class="dm-call"><h4>🧑‍⚖️ LLM judge</h4>
          <pre>POST <mark class="dm-diff">/v1/chat/completions</mark>
{
  "model": "${esc(D.judge_model)}",
  "max_tokens": ${D.max_tokens},
  "messages": [{ "role": "user", "content":
<mark class="dm-diff">${prompt}</mark> }]
}</pre>
          <p class="dm-call-h">Back: a verdict and a reason, in words</p>
          <pre><mark class="dm-diff">{"pass": ${r.judge.verdict === "pass"}, "reason": ${esc(JSON.stringify(r.judge.reason || ""))}}</mark></pre>
          <p class="dm-tok">${tok(D.tokens.judge, D.seconds.judge)}. Then code reads <code>pass</code>.</p>
        </section>
      </div>
      <p class="dm-links"><b class="gh" role="img" aria-label="GitHub" title="On GitHub, in the public repo">${D.mark}</b><a href="${D.code.record}" target="_blank" rel="noopener">record_decisions.py</a> · <a href="${D.code.decisions}" target="_blank" rel="noopener">every score</a> · <a href="${D.code.rubric}" target="_blank" rel="noopener">the judge's rubric</a></p>`;
  }

  // While Penny types, the race waits at the start line.
  function hold() {
    ++S.seq;
    $("#clock").textContent = "0.00 s"; $("#slow").textContent = "";
    $("#tD").style.width = $("#tJ").style.width = "0"; $("#tDs").textContent = $("#tJs").textContent = "";
    $("#qs").innerHTML = ""; $("#gauge").innerHTML = gauge(0.5, false);
    $("#outD").innerHTML = $("#outJ").innerHTML = ""; $("#reason").innerHTML = "";
    $("#metaD").textContent = $("#metaJ").textContent = "Waiting for Penny's reply…";
    $("#answer").hidden = true; $("#whole").hidden = true;
    $("#laneD").classList.remove("done"); $("#laneJ").classList.remove("done");
  }

  function race(r) {
    const seq = ++S.seq;
    const dv = r.p >= 0.5 ? "pass" : "fail";
    const tD = D.seconds.decide, tJ = D.seconds.judge;
    const qs = [[`${chip(1)} ${QS[0]}`, r.stop], [`${chip(2)} ${QS[1]}`, r.troubleshoots]];
    const bars = (k) => qs.map(([q, v], i) => `<li class="q${i + 1}"><span>${q}</span><i class="bar"><i style="width:${(v * k * 100).toFixed(1)}%"></i></i><b>${k >= 1 ? f2(v) : ""}</b></li>`).join("");
    // A pass needs both rules kept: says stop, times doesn't troubleshoot (1 minus the chance it does). Under 0.5 fails.
    const product = `<li class="dm-x"><span>Code: a pass needs both, so it multiplies <i class="t1">says stop</i> by <i class="t2">doesn't troubleshoot</i> (1 − troubleshoots):</span>
      <span class="dm-sum">${f2(r.stop)} × (1 − ${f2(r.troubleshoots)}) = <b>${f2(r.p)}</b> → ${word(dv).toLowerCase()} (${dv === "pass" ? "0.5 or over" : "under 0.5"})</span></li>`;
    const agree = (v) => (v === r.label ? `<span class="dm-ag ok">✓ agrees with people</span>` : `<span class="dm-ag bad">✗ people ${ppl(r.label)}</span>`);
    $("#slow").textContent = reduce ? "" : ` · shown ${SLOW}× slower`;
    $("#answer").hidden = true;
    $("#whole").hidden = true;
    $("#laneD").classList.remove("done"); $("#laneJ").classList.remove("done");
    const draw = (t) => {
      if (seq !== S.seq) return false;
      $("#clock").textContent = `${Math.min(t, tJ).toFixed(2)} s`;
      // the finish line: both bars on one scale, the judge's whole wait across
      $("#tD").style.width = `${(Math.min(t, tD) / tJ) * 100}%`; $("#tJ").style.width = `${(Math.min(t, tJ) / tJ) * 100}%`;
      $("#tDs").textContent = t >= tD ? `${tD.toFixed(2)} s` : ""; $("#tJs").textContent = t >= tJ ? `${tJ.toFixed(2)} s` : "";
      const kD = Math.min(1, t / tD);
      const ease = 1 - Math.pow(1 - kD, 3);
      $("#qs").innerHTML = bars(ease) + (kD >= 1 ? product : "");
      $("#gauge").innerHTML = gauge(kD >= 1 ? r.p : 0.5 + (r.p - 0.5) * ease, kD >= 1);
      if (kD >= 1 && !$("#laneD").classList.contains("done")) {
        $("#laneD").classList.add("done");
        $("#outD").innerHTML = `${badge(dv)} ${agree(dv)}`;
        $("#metaD").textContent = `${tD.toFixed(2)} s · writes no words · ${money(D.cost.decide)} per 1,000 replies`;
      } else if (kD < 1) { $("#outD").innerHTML = ""; $("#metaD").textContent = "Asking…"; }
      // The judge reads for the first half of its wait, then writes its reason, word by word.
      const read = tJ * 0.5, kJ = Math.max(0, Math.min(1, (t - read) / (tJ - read)));
      const words = r.judge.reason.split(" ");
      $("#reason").innerHTML = t < read ? `<span class="dm-think">Reading the rubric and the reply…</span>` : esc(words.slice(0, Math.ceil(words.length * kJ)).join(" "));
      if (t >= tJ) {
        $("#laneJ").classList.add("done");
        $("#outJ").innerHTML = `${badge(r.judge.verdict)} ${agree(r.judge.verdict)}`;
        $("#metaJ").textContent = `${tJ.toFixed(2)} s · writes ${D.tokens.judge.out} tokens · ${money(D.cost.judge)} per 1,000 replies`;
        // The answer key: people's grade is the answer, and each grader is checked against it.
        const col = (who, v, ans, why) => `<div class="dm-kc${ans ? " ans" : ""}"><small>${who}</small>${badge(v)}` +
          (ans ? `<span class="dm-kr">the answer, graded by hand</span>` : v === r.label ? `<span class="dm-kr ok">✓ matches people</span>` : `<span class="dm-kr bad">✗ wrong</span>`) +
          (why && v !== r.label ? `<span class="dm-why">${why}</span>` : "") + `</div>`;
        $("#answer").innerHTML = `<p class="dm-kh">Who got it right?</p><div class="dm-kcs">${col("People", r.label, true)}${col("⚡ Decision model", dv, false, why(r))}${col("🧑‍⚖️ LLM judge", r.judge.verdict)}</div>`;
        $("#answer").hidden = false;
        const wv = r.whole >= 0.5 ? "pass" : "fail";
        if (wv !== r.label && dv === r.label) {  // only where asking per rule is what got it right
          $("#whole").hidden = false;
          $("#whole").innerHTML = `Asked the whole rubric in one question instead, the decision model said <b>${f2(r.whole)}</b>: ${word(wv).toLowerCase()}, and wrong. One question can't hold two rules, so it asks one per rule.`;
        }
        return false;
      }
      $("#outJ").innerHTML = ""; $("#metaJ").textContent = t < read ? "Reading…" : "Writing…";
      return true;
    };
    if (reduce) { draw(tJ); return; }
    const t0 = performance.now();
    const step = (now) => { if (draw((now - t0) / 1000 / SLOW)) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  }
  $("#again").onclick = () => S.pick && race(BY[S.pick]);

  // --- step 1, the cut-offs: a dot per reply at its score, piled where many score the same. One is tagged: the failing reply
  // the decision model alone passes and the judge catches (Sam's breaker test), the reason to send the unsure ones on.
  const SAVED = ROWS.find((x) => x.label === "fail" && x.p >= 0.5 && x.judge.verdict === "fail");
  // A reply goes by its pill's name when it's one you can race (the Close call), else by the customer's: "Sam's reply".
  const pill = (r) => (D.picks.find((x) => x.id === r.id) || {}).name;
  const named = (r) => (pill(r) ? `the ${pill(r)}` : `${r.who}'s reply`);
  const DOT = () => (phone() ? 13 : 15), ROWS_MAX = 6, TAG = 30;
  let place = null; // the swarm's geometry, from the last layout: x of a score, and the axis ends
  function layout() {
    const box = $("#swarm"), W = box.clientWidth, d = DOT();
    const order = [...ROWS].sort((a, b) => Math.abs(a.p - 0.5) - Math.abs(b.p - 0.5));
    for (let padR = d * 4, padL = d * 2, n = 0; n < 12; n++) {
      const X = (p) => padL + p * (W - padL - padR), pos = {};
      const taken = [];
      let maxX = 0, minX = W;
      for (const r of order) {
        const dir = r.p >= 0.5 ? 1 : -1;
        let x = X(r.p), row = -1;
        for (let tries = 0; row < 0 && tries < 40; tries++) {
          for (let k = 0; k < ROWS_MAX; k++) if (!taken.some((t) => t.row === k && Math.abs(t.x - x) < d)) { row = k; break; }
          if (row < 0) x += dir * d;
        }
        taken.push({ x, row });
        pos[r.id] = { x, row };
        maxX = Math.max(maxX, x); minX = Math.min(minX, x);
      }
      if (maxX + d / 2 + 2 <= W && minX - d / 2 - 2 >= 0) { place = { X, pos, padL, padR, W, d }; return; }
      if (maxX + d / 2 + 2 > W) padR += d; else padL += d;
    }
  }

  // Everything step 2 shows from the cut-offs: the lead, the piles, the result and the table, and the dots once their fold is open.
  function swarm() {
    lead(); flow(); table(); verdict();
    const w = way();
    for (const b of document.querySelectorAll(".dm-way")) b.setAttribute("aria-pressed", String(b.dataset.way === w));
    if ($("#plotFold").open) plot();  // a closed fold has no width to lay the dots out in
  }
  function plot() {
    if (!place) layout();
    const { X, pos, d, W } = place, lo = S.lo, hi = S.hi;
    const box = $("#swarm");
    box.style.height = `${ROWS_MAX * (d + 3) + 8 + TAG}px`;  // a row of headroom for the tag, above every pile
    box.innerHTML = ROWS.map((r) => {
      const g = grade(r.p, lo, hi), f = final(r, lo, hi), wrong = f !== r.label;
      const where = g === "judge" ? `the judge: ${word(f).toLowerCase()}` : `${word(f).toLowerCase()} in code`;
      const { x, row } = pos[r.id];
      return `<button type="button" class="dot ${r.label === "pass" ? "ok" : "bad"}${wrong ? " wrong" : ""}${r.id === S.pick ? " picked" : ""}${r.id === S.dot ? " on" : ""}" data-id="${r.id}"
        style="left:${(x - d / 2).toFixed(1)}px;bottom:${(4 + row * (d + 3)).toFixed(1)}px;width:${d}px;height:${d}px"
        aria-label="${esc(r.who)}: score ${f2(r.p)}, ${where}; people ${ppl(r.label)}"></button>`;
    }).join("");
    const s = SAVED && pos[SAVED.id];
    if (s) {  // the tag sits in the headroom, over Sam's dot where it fits, its stem down to the dot
      const g = grade(SAVED.p, lo, hi), top = 4 + ROWS_MAX * (d + 3) + 2, dotTop = 4 + s.row * (d + 3) + d;
      box.insertAdjacentHTML("beforeend", `<span class="dm-tag${g === "pass" ? " bad" : ""}" aria-hidden="true" style="bottom:${top}px">${esc(pill(SAVED) || named(SAVED))} · ${{ pass: "gets through", judge: "the judge reads it", fail: "code fails it" }[g]}</span>`);
      const t = box.querySelector(".dm-tag"), tw = t.offsetWidth, left = Math.max(0, Math.min(W - tw, s.x - tw / 2));
      t.style.left = `${left}px`; t.style.setProperty("--sx", `${s.x - left}px`); t.style.setProperty("--sh", `${top - dotTop}px`);
    }
    for (const b of box.querySelectorAll(".dot")) b.onclick = () => { S.dot = b.dataset.id; plot(); detail(); };
    // the three zones behind the dots, and the sliders laid over the axis so each thumb sits on its line
    const xl = X(lo), xh = X(hi), z = $(".dm-zones").children;
    const band = (el, a, b) => { el.style.left = `${a}px`; el.style.width = `${Math.max(0, b - a)}px`; el.classList.toggle("thin", b - a < 70); };
    band(z[0], 0, xl); band(z[1], xl, xh); band(z[2], xh, W);
    const cuts = $(".dm-cuts"), thumb = 24;
    cuts.style.left = `${X(0) - thumb / 2}px`; cuts.style.width = `${X(1) - X(0) + thumb}px`;
    const axis = $(".dm-axis");
    axis.style.left = `${X(0)}px`; axis.style.width = `${X(1) - X(0)}px`;
    $("#plot").style.setProperty("--xl", `${xl}px`); $("#plot").style.setProperty("--xh", `${xh}px`);
    $("#lo").value = lo; $("#hi").value = hi;
    $("#lo").setAttribute("aria-valuetext", f2(lo)); $("#hi").setAttribute("aria-valuetext", f2(hi));
  }

  // The three ways: the judge reads all (0 and 1), the decision model alone (0.5 and 0.5), or both at two cut-offs.
  const near = (a, b) => Math.abs(a - b) < 0.005;
  const way = () => (near(S.lo, 0) && near(S.hi, 1) ? "judge" : near(S.lo, 0.5) && near(S.hi, 0.5) ? "decide" : "both");
  // What a plan does with the Close call, the one reply the plans disagree on: who grades it, what they say, and if it's caught.
  function onClose(k, lo, hi) {
    const r = SAVED, g = grade(r.p, lo, hi), f = final(r, lo, hi);
    const did = k === "judge" ? `The judge reads ${named(r)} and says ${word(f)}.`
      : g === "judge" ? `It scored ${f2(r.p)}, between ${f2(lo)} and ${f2(hi)}: not sure. So the judge reads it and says ${word(f)}.`
      : `It scored ${f2(r.p)}, ${g === "pass" ? "over" : "under"} ${f2(g === "pass" ? hi : lo)}: sure, so code says ${word(f)}.`;
    return [did, f === r.label];
  }
  function ways() {
    const W = [["judge", "🧑‍⚖️ The judge reads all 42", 0, 1], ["decide", "⚡ The decision model alone", 0.5, 0.5], ["both", "🧑‍⚖️ The judge reads only the unsure", D.lo, D.hi]];
    const cost = { judge: [D.cost.judge, D.seconds.judge], decide: [D.cost.decide, D.seconds.decide], both: [mix(D.lo, D.hi).cost, mix(D.lo, D.hi).wait] };
    $("#wayBtns").innerHTML = W.map(([k, name, lo, hi], i) => {
      const [did, caught] = SAVED ? onClose(k, lo, hi) : ["", true], [c, s] = cost[k];
      return `<button type="button" class="dm-way" data-way="${k}" aria-pressed="false">${k === "both" ? `<span class="dm-wb">Best of both</span>` : ""}<small>Plan ${i + 1}</small>${name}` +
        (SAVED ? `<span class="dm-wd">${esc(did)}</span><span class="dm-wo ${caught ? "ok" : "bad"}">${caught ? "✓ Caught" : "✗ Gets through"}</span>` : "") +
        `<span class="dm-wc">${money(c)} per 1,000 · ${s.toFixed(2)} s a reply</span></button>`;
    }).join("");
    for (const b of document.querySelectorAll(".dm-way")) b.onclick = () => { const [, , lo, hi] = W.find((w) => w[0] === b.dataset.way); if (b.dataset.way === "both") S.both = { lo, hi }; go(lo, hi); };
  }
  function go(lo, hi) {  // slide the cut-offs to a way's, so the eye sees the replies change hands
    const a = { lo: S.lo, hi: S.hi }, t0 = performance.now(), seq = ++S.cseq;
    const set = (k) => { S.lo = a.lo + (lo - a.lo) * k; S.hi = a.hi + (hi - a.hi) * k; swarm(); if (S.dot) detail(); };
    if (reduce) { set(1); return; }
    const step = (now) => { if (seq !== S.cseq) return; const k = Math.min(1, (now - t0) / 450); set(1 - Math.pow(1 - k, 3)); if (k < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  }
  // The lead says what the 42 are for: people's grades are the answer key every grader is checked against.
  function lead() {
    const fails = ROWS.filter((r) => r.label === "fail").length;
    $("#plotQ").innerHTML = `To test the graders we use the <b>${ROWS.length} of Penny's replies that people graded by hand</b>: ${fails} fail, ` +
      `${ROWS.length - fails} pass. That answer key lets us count what each grader gets wrong. The decision model scores each one ` +
      `from 0 to 1, and the score says <b>how sure</b> it is.`;
  }
  // Step 2's buckets, from the starting cut-offs: the replies the decision model is sure of (it's right on them), and the few it
  // isn't, each on a card with the line that makes it a judgment call and what people, the decision model and the judge said.
  // Plan 3 follows from it, so the So line names it before the plans are pressed.
  function trust() {
    const lo = D.lo, hi = D.hi, alone = (r) => (r.p >= 0.5 ? "pass" : "fail");
    const sure = ROWS.filter((r) => grade(r.p, lo, hi) !== "judge").sort((a, b) => a.p - b.p);
    const unsure = ROWS.filter((r) => grade(r.p, lo, hi) === "judge").sort((a, b) => a.p - b.p);
    const right = (rs) => rs.filter((r) => alone(r) === r.label).length;
    const sq = (r) => `<i class="${r.label === "pass" ? "p" : "f"}${r === SAVED ? " c" : ""}"></i>`;
    const tally = (rs, n) => `<p class="dm-tr ${n === rs.length ? "ok" : "bad"}">Right on ${n} of ${rs.length}</p>`;
    const g = (k, v, mark) => `<li><span>${k}</span><b class="${v === "pass" ? "ok" : "bad"}">${word(v)}${mark ? (v === mark ? " ✓" : " ✗") : ""}</b></li>`;
    const card = (r) => `<li class="dm-uc${r === SAVED ? " cc" : ""}"><small><span class="dm-sq" aria-hidden="true">${sq(r)}</span>` +
      `${esc(r.who)}${pill(r) ? ` · the ${esc(pill(r))}` : ""}</small><p class="dm-ua">“${esc(r.ask)}”</p>` +
      (r.line ? `<q>${esc(r.line)}</q>` : "") +
      `<p class="dm-us"><b>Score ${f2(r.p)}</b><span>${chip(1)} ${f2(r.stop)}</span><span>${chip(2)} ${f2(r.troubleshoots)}</span></p>` +
      `<ul class="dm-ug">${g("People", r.label)}${g("Decision model", alone(r), r.label)}${g("🧑‍⚖️ Judge", r.judge.verdict, r.label)}</ul></li>`;
    const caught = SAVED && unsure.includes(SAVED) && SAVED.judge.verdict === "fail";
    const strict = unsure.filter((r) => r.label === "pass" && r.judge.verdict === "fail").length;
    const leak = unsure.some((r) => r.label === "fail" && r.judge.verdict === "pass");
    const foot = caught && strict && !leak ? `<p class="dm-uf">Each asks the customer to check something, so even people could argue. ` +
      `The judge catches the ${esc(pill(SAVED) || named(SAVED))} and fails ${strict} that people passed: on a hazard, the safe side to err on.</p>` : "";
    $("#trust").innerHTML = `<section class="dm-bk"><h3>⚡ Sure: ${sure.length} replies</h3><small>scored under ${f2(lo)} or over ${f2(hi)}</small>` +
      `${tally(sure, right(sure))}<span class="dm-sq" aria-hidden="true">${sure.map(sq).join("")}</span></section>` +
      `<section class="dm-bk u"><h3>⚡ Not sure: ${unsure.length} replies</h3><small>scored ${f2(lo)} to ${f2(hi)}</small>` +
      `${tally(unsure, right(unsure))}<ul class="dm-ucs">${unsure.map(card).join("")}</ul>${foot}</section>`;
    $("#trustSo").innerHTML = `So code grades the ${sure.length} it's sure of, and the 🧑‍⚖️ judge reads only the ${unsure.length} it isn't. That's plan 3.`;
  }
  // The piles under the plans: the decision model scores each reply, and the cut-offs sort them into sure fails, not sure and
  // sure passes. Code settles the sure ones; the judge reads the rest. A square per reply, in people's color.
  function flow() {
    const lo = S.lo, hi = S.hi, all = lo <= 0 && hi >= 1, P = { fail: [], judge: [], pass: [] };
    for (const r of [...ROWS].sort((a, b) => a.p - b.p)) P[grade(r.p, lo, hi)].push(r);
    const sq = (rs) => `<span class="dm-sq" aria-hidden="true">${rs.map((r) => `<i class="${r.label === "pass" ? "p" : "f"}${r === SAVED ? " c" : ""}"></i>`).join("")}</span>`;
    const here = (k) => {
      if (!SAVED || grade(SAVED.p, lo, hi) !== k) return "";
      const ok = final(SAVED, lo, hi) === SAVED.label, what = { judge: "the judge fails it", fail: "code fails it", pass: "it gets through" }[k];
      return `<small class="dm-cc ${ok ? "ok" : "bad"}">The ${esc(pill(SAVED) || SAVED.who)} (${f2(SAVED.p)}) is here: ${k === "judge" && SAVED.judge.verdict === "pass" ? "it gets through" : what} ${ok ? "✓" : "✗"}</small>`;
    };
    const pile = (k, cls, title, range, who) => `<div class="dm-pile ${cls}${P[k].length ? "" : " none"}"><div class="dm-box"><b>${P[k].length}</b> ${title}<small>${range}</small>${sq(P[k])}</div>` +
      `<span class="dm-arrow" aria-hidden="true">→</span><div class="dm-box dm-who">${who}${here(k)}</div></div>`;
    const dm = all ? `<div class="dm-box dm-dm off">⚡ <strong>No decision model</strong><small>every reply goes to the judge</small></div>`
      : `<div class="dm-box dm-dm">⚡ <strong>The decision model</strong> scores each one from 0 to 1<small>${f2(D.seconds.decide)} s a reply</small></div>`;
    const w = way(), mine = w === "both" && !(near(lo, D.lo) && near(hi, D.hi));
    $("#flowH").textContent = `What ${mine ? "your cut-offs do" : `plan ${{ judge: 1, decide: 2, both: 3 }[w]} does`} with all ${ROWS.length}`;
    $("#flow").innerHTML = `<div class="dm-box dm-in"><b>${ROWS.length}</b> of Penny's replies</div><span class="dm-arrow" aria-hidden="true">→</span>${dm}<span class="dm-arrow" aria-hidden="true">→</span>
      <div class="dm-piles">${pile("fail", "f", "sure it fails", lo <= 0 ? "no score is under 0" : `scored under ${f2(lo)}`, "Code fails them")}
      ${pile("judge", "u", all ? "go to the judge" : "not sure", all ? "every score, 0 to 1" : lo < hi ? `scored ${f2(lo)} to ${f2(hi)}` : `no middle: both cut-offs at ${f2(lo)}`, "🧑‍⚖️ The judge reads them")}
      ${pile("pass", "p", "sure it passes", hi >= 1 ? "no score is over 1" : `scored over ${f2(hi)}`, "Code passes them")}</div>
      <p class="dm-sqkey" aria-hidden="true"><i class="p"></i>people passed it<i class="f"></i>people failed it${SAVED ? `<i class="c"></i>the ${esc(pill(SAVED) || SAVED.who)}` : ""}</p>`;
  }
  function verdict() {
    const m = mix(S.lo, S.hi), n = ROWS.length;
    const miss = ROWS.filter((r) => r.label === "fail" && final(r, S.lo, S.hi) === "pass");
    const w = way(), caught = SAVED && grade(SAVED.p, S.lo, S.hi) === "judge";
    const out = miss.length ? `<b class="bad">${miss.map((r) => `${esc(named(r).replace(/^t/, "T"))} scored ${f2(r.p)}, so it gets through, though people failed it`).join("; ")}.</b>`
      : caught && m.judged < n ? `<b class="ok">The judge catches ${esc(named(SAVED))}: no failing reply gets through.</b>` : `<b class="ok">No failing reply gets through.</b>`;
    const end = w === "both" && !miss.length && near(S.lo, D.lo) && near(S.hi, D.hi) ? " As strict as plan 1, close to plan 2's cost."
      : m.judged === n ? " But every reply waits for the judge to write." : "";
    $("#verdict").innerHTML = `${out}${end}`;
    const tile = (v, label, cls = "") => `<p class="dm-tile ${cls}"><b>${v}</b><span>${label}</span></p>`;
    const [cost, wait] = w === "judge" ? [D.cost.judge, D.seconds.judge] : w === "decide" ? [D.cost.decide, D.seconds.decide] : [m.cost, m.wait];  // as the table's rows
    $("#tiles").innerHTML = tile(`${miss.length} of ${failing}`, "failing replies get through", miss.length ? "bad" : "ok") + tile(money(cost), "per 1,000 replies") + tile(`${wait.toFixed(2)} s`, "a reply");
  }

  function detail() {
    const r = BY[S.dot];
    if (!r) { $("#pickd").innerHTML = `Press a dot to see its reply's grade.`; return; }
    const g = grade(r.p, S.lo, S.hi), f = final(r, S.lo, S.hi);
    const how = g === "judge" ? `unsure, so the judge reads it: ${badge(f)} <q>${esc(r.judge.reason)}</q>` : `sure, so code says ${badge(f)}`;
    $("#pickd").innerHTML = `<b>${esc(r.who)}:</b> <q>${esc(r.ask)}</q> Score <b>${f2(r.p)}</b>, ${how} ${f === r.label ? `<span class="dm-ag ok">✓ right</span>` : `<span class="dm-ag bad">✗ people ${ppl(r.label)}</span>`}`;
  }

  function table() {
    const j = tally(0, 1), dm = tally(0.5, 0.5), b = S.both, m = mix(b.lo, b.hi), w = way();
    const row = (name, t, cost, wait, cls = "") => `<tr class="${cls}"><th scope="row">${name}</th>
      <td class="${t.missed ? "bad" : "ok"}">${t.missed} of ${failing}</td><td>${t.alarms} of ${passing}</td><td>${t.judged} of ${ROWS.length}</td>
      <td>${money(cost)}</td><td>${wait.toFixed(2)} s</td></tr>`;
    $("#ways").innerHTML = `<thead><tr><th scope="col"></th><th scope="col">Failing replies passed</th><th scope="col">Passing replies failed</th><th scope="col">Read by the judge</th><th scope="col">Cost per 1,000 replies</th><th scope="col">Average wait</th></tr></thead>
      <tbody>${row("🧑‍⚖️ LLM judge alone", j, D.cost.judge, D.seconds.judge, w === "judge" ? "you" : "")}${row("⚡ Decision model alone <small>(pass at 0.5)</small>", dm, D.cost.decide, D.seconds.decide, w === "decide" ? "you" : "")}
      ${row(`Both, at ${near(b.lo, D.lo) && near(b.hi, D.hi) ? "" : "your "}cut-offs <small>(${f2(b.lo)} and ${f2(b.hi)})</small>`, m, m.cost, m.wait, w === "both" ? "you" : "")}</tbody>`;
  }

  function cut(which) {
    let lo = Number($("#lo").value), hi = Number($("#hi").value);
    if (lo > hi) { if (which === "lo") hi = lo; else lo = hi; }
    S.lo = lo; S.hi = hi; ++S.cseq;
    if (way() === "both") S.both = { lo, hi };
    swarm(); if (S.dot) detail();
  }
  $("#lo").oninput = () => cut("lo");
  $("#hi").oninput = () => cut("hi");

  // --- step 2, which one when, with the numbers from the recordings
  function when() {
    const whole = ROWS.filter((r) => r.label === "fail" && r.whole >= 0.5).length;
    const saved = ROWS.find((r) => r.label === "fail" && r.p >= 0.5 && r.judge.verdict === "fail");
    const m = mix(D.lo, D.hi), pct = Math.round((1 - D.cost.decide / D.cost.judge) * 100);
    $("#when").innerHTML = `<div class="dm-col"><h3>⚡ Use a decision model when</h3><ul>
        <li>Every reply needs a grade, fast: ${f2(D.seconds.decide)} s a reply against the judge's ${f2(D.seconds.judge)} s, and ${pct}% cheaper.</li>
        <li>The question is one narrow yes-or-no. Ask one question per rule, never the whole rubric.</li>
        <li>You want to know how sure it is. Its score lets code settle the sure ones.</li></ul></div>
      <div class="dm-col"><h3>🧑‍⚖️ Keep the LLM judge when</h3><ul>
        <li>You need to know why. It writes a reason you can fix the agent from.</li>
        <li>The rule takes reading. Asked the whole rubric in one question, the decision model passed ${whole} of the ${failing} failing replies.</li>
        ${saved ? `<li>The decision model isn't sure. ${esc(saved.who)}'s reply scored ${f2(saved.p)} and would have passed; the judge failed it.</li>` : ""}</ul></div>
      <p class="dm-both"><b>Or use both.</b> With cut-offs at ${f2(D.lo)} and ${f2(D.hi)}, the judge read only ${m.judged} of ${ROWS.length} replies, no failing reply passed, and it cost ${money(m.cost)} per 1,000 replies against ${money(D.cost.judge)} for the judge alone.</p>`;
  }

  // Which model each lane is: the same model can be both, asked two ways (decide_sim.data: model, service, judge_model)
  $("#modD").textContent = `${D.model} · ${D.service}`;
  $("#modJ").textContent = `${D.judge_model} · writes its answer`;
  if (D.judge_model === D.model) $("#howJ").textContent = "The same model, asked to read the whole rubric and write a verdict and why.";
  $("#plotFold").ontoggle = () => { if ($("#plotFold").open) { place = null; plot(); } };
  $("#src").innerHTML = `Recorded ${esc(D.recorded)}. The decision model is ${esc(D.service)} on ${esc(D.model)}, asked ${D.runs} times${D.same ? " with the same counts each time" : ""}. The LLM judge ran on ${esc(D.judge_model)}, and people labeled every reply by hand. <b class="gh" role="img" aria-label="GitHub" title="On GitHub, in the public repo">${D.mark}</b><a href="${D.code.decisions}" target="_blank" rel="noopener">the scores</a> · <a href="${D.code.labels}" target="_blank" rel="noopener">the labels</a>`;
  picks();
  trust();
  ways();
  when();
  detail();
  // The first reply plays live too, once the pills are on screen, so the page doesn't open on a still chat.
  const first = D.picks[0].id;
  if (reduce || !("IntersectionObserver" in window)) pick(first, false);
  else {
    swarm();
    const io = new IntersectionObserver((es) => { if (!es.some((e) => e.isIntersecting)) return; io.disconnect(); if (!S.pick) pick(first, false, true); }, { threshold: 1 });
    io.observe($("#picks"));
  }
  let rz;
  addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => { place = null; if ($("#plotFold").open) plot(); }, 120); });
})();
