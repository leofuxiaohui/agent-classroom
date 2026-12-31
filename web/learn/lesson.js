// The engine for the unit pages (web/learn/*.html). One card at a time, Duolingo style:
// a progress bar and your XP on top, the lesson in a card, and a bar at the bottom to Check and Continue.
// Words: a file in web/learn/ is a "unit" (Unit 1 · LLM & prompt) and each entry in its `steps` is shown to the student
// as a "lesson" (Lesson 3 of 8). The code keeps the old names: Lesson.start, `steps:`, L.steps, localStorage keys.
// A unit is plain data: Lesson.start({ id, n, name, title, lead, steps: [...], quiz: [...], next }).
// moved: { ends: "wrong" } sends an old lesson's link (/learn/loop#ends, a lesson merged into another) to the lesson it's in now,
//   and { search: "/learn/vectors#search" } to a lesson that moved to another unit. The unit it moved to can say
//   carry: { from: "connect" }, so what you saved for it there comes along (carryOver, below).
// tool: { href: "/tools/rag", label: "Try it in the RAG simulator" } puts a row on the end screen once you've passed: a
//   free tool to play with the unit's idea, the last button, above Back to Learn (COURSE_SOP F32).
// Each step: { id, short: "🎲 Why answers vary", title, body: html or () => html, mount: (el) => {...},
//              lab: { kind, live, do, say, html, work },  <- the hands-on part, in a "Try it" frame (or a list of them; see LAB below).
//                say: { at, into, items } gives the words the Try it asks you to type, ready to use (see SAY below)
//                steps: ["…", "…"] numbers a Try it of a few presses, under its do line and above its say
//                work: { day } checks your own work there (see WORK below): the lesson's check
//                waits: true keeps a second Try it closed, its line and an Open it now, until the lesson's task is done (see unwait())
//              idea: "the one line to remember",  <- in bold at the top of the lesson's Takeaway, and listed on the
//                                                      unit's end screen under "What to remember"
//              note: "<li>…</li><li>…</li>",  <- under the idea in the Takeaway, after the Try it: up to three bullets,
//                                   what the Try it showed, why it holds, where it applies. It adds to the idea, never
//                                   says it again. On a laptop (1280) the idea keeps to two lines and the bullets to three,
//                                   with at most one link (a figure or table that teaches may sit with them, uncounted).
//              check: { q, options, answer, miss, why },  <- an optional quick check, +10 XP if right. `why` shows once
//                                                          you've answered, so it carries the step's takeaway
//              play: { tool: "rag", do: "Set Top-k to 1, …" },  <- an optional last card, Keep playing: the free tool that plays
//                this lesson's idea and one line on what to do there. It shows once the check is answered, so it never
//                pulls anyone out before it. One lesson per tool, the one that fits it best (COURSE_SOP D1; see PLAY below)
//              task: { goal, checks, hint, show }, mins }   <- an optional task: one quiet line at the foot of the last Try it, and the minutes it takes
//              builders: { what: "one line", html, open: (el) => {...} }  <- an optional "How it works (for builders)" fold
//                after the Try it: how the code does what the lesson just taught. It's optional: its words aren't timed (here
//                or in workshop/coach.py), Kai doesn't index them, and no check may ask about what only the fold says
//                (tests/test_folds.py). open(el) runs once, the first time someone opens it.
//                challenge: { text, day } puts a lesson's challenge in the fold, with its Your turn box: the brief for a
//                coding agent, its fix to read and the test's checks, all on the page (challengeHtml, workshop/challenges.py),
//                so the lesson keeps one Try it (COURSE_SOP I1, Units 16 to 24).
// A step is always the same few blocks, in the same order, each with one look: Read (the body: plain prose, no box,
// no emoji) → Try it (teal: you do), with a task's one quiet line at its foot → Takeaway (grey: the line to remember, then why) → Quick check (amber: you answer).
// Seven lessons end on a fifth, Keep playing (play:, above), after the check.
// The first time you open a lesson the Takeaway waits for the Try it: on a phone the blocks come one at a time, and on a
// wider screen it sits closed, "It opens once you've run the Try it", until you touch the Try it (see shut() below).
// A unit opens on its POV, pov: on the unit, drawn on the Intro under the title as <div class="ls-scene">, tagged POV like a Try it: a short moment
// at Copper Pot told to you, the person running Penny (customers like Riley stay "they"). The Goal after it says what
// the unit gives you. No lesson has the box, so Lesson 1 starts on the idea and reads fine without the Intro
// (tests/test_scenes.py).
// A Read keeps to four lines on a laptop (1280 wide), counting its words, not a box or figure under them.
// A lesson that picks up straight from the one before may open its Read on it: one sentence in <span class="ls-from">,
// saying what you just made, saw or found, in that lesson's words (no "Lesson 2", since lessons move). Most don't need
// one. It has no look of its own: it reads as the Read's first sentence. tests/test_lesson_bridges.py checks it.
// The Read stays short and leaves the finding to what comes after it: it sets the scene, asks the question and gives
// only the rules the Try it needs. It never gives away what its own Try it is there to show, what a later lesson teaches,
// or its check's answer word for word. Anything like that goes in the step's Takeaway (its note), which shows after the Try it.
// mount(el) gets the whole step, prose and Try it frames, so el.querySelector("#id") finds a widget in either.
// `miss` says, for each wrong option, why someone might pick it and why it's wrong ("" for the answer).
// The lessons show as titled pills on top, each with about how long it takes: click any one, in any order.
// The first pill is the Intro (#intro): what the unit teaches, not a menu. Its POV, the time, the Goal, the lines of
// Penny's spec it builds, and questions to ask Kai. A unit opens there (screen -1) unless the link names a lesson
// (#<id> or #<n>); the pills on top and the Intro's foot are the way in. lead: is the unit's one-line summary: not on
// the page, only in Kai's index (workshop/coach.py), so the Intro doesn't teach before the lessons do.
// A quick check you got wrong comes back once, before the final check ("Fix it"). Then the quiz is the final check,
// one question per card. Pass it (2 in 3 right) and the unit is done: a ✓ in the sidebar.
// Also on the unit: guide: { who: "kai", asks: [3 questions] } is Kai on the Intro (Kai is your coach: the only
// guide; a question chip asks Kai). can: ["...", ...] is the Goal
// on the Intro, what you'll be able to do: it answers the POV's question without giving the answer away; the end screen doesn't repeat it. A unit that builds lines of Penny's spec (web/learn/spec.js) names them in
// one line on its Intro, "Builds from Penny's spec", with a link to it.
// needs: "2 lessons need a terminal" is what a unit needs off the page, a grey pill beside its time, so no one finds out
// halfway through a lesson (rule C11).
// output: { id, html: () => html, mount: (el) => {...}, from: () => lesson id } is what the unit hands you, on its end
// screen under the score (Unit 0's spec). #<id> opens it there once the final check is done; before that, the lesson
// from() names (Unit 0: the next part to write).
// Every model call can show what happened behind the scenes: Lesson.peek(reply) is the request, the response and the tokens.
// XP and levels live in web/xp.js. Everything is saved in this browser only.
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const n = (x) => Number(x || 0).toLocaleString();
  const secs = (ms) => `${(ms / 1000).toFixed(1)} s`;
  // Models write a little Markdown (**bold**, lists, `code`, # headings). Show it as it's meant to look.
  // The text is escaped first, so a reply can never add its own HTML.
  const inline = (t) => t.replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/(^|[^*\w])\*([^*\s][^*]*?)\*(?!\*)/g, "$1<i>$2</i>");
  function md(s) {
    const out = [];
    let list = null;
    for (const line of esc(s).split("\n")) {
      if (!line.trim()) continue;
      const item = line.match(/^\s*(?:[-*•]|(\d+)[.)])\s+(.*)$/), head = line.match(/^#{1,6}\s+(.*)$/);
      const tag = item ? (item[1] ? "ol" : "ul") : null;
      if (list && list !== tag) { out.push(`</${list}>`); list = null; }
      if (item) { if (!list) out.push(`<${(list = tag)}>`); out.push(`<li>${inline(item[2])}</li>`); }
      else out.push(`<p${head ? ' class="md-h"' : ""}>${inline(head ? head[1] : line)}</p>`);
    }
    if (list) out.push(`</${list}>`);
    return out.join("");
  }
  // The same text with the Markdown marks taken out, on one line: for short previews.
  const plain = (s) => String(s ?? "").replace(/\*\*|`|^#+\s*|^\s*[-*•]\s+/gm, "").replace(/\s+/g, " ").trim();
  // A long reply, cut to a preview with "Show all" (the full text, Markdown and all, one click away).
  function clip(text, max = 150) {
    const flat = plain(text);
    if (flat.length <= max) return `<div class="ls-md">${md(text)}</div>`;
    return `<div class="ls-clip"><p class="ls-clip-short">${esc(flat.slice(0, max))}… <button type="button" class="ls-more" data-more>Show all ▾</button></p>
      <div class="ls-clip-full ls-md" hidden>${md(text)}<button type="button" class="ls-more" data-more>Show less ▴</button></div></div>`;
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-more]");
    if (!b) return;
    const box = b.closest(".ls-clip"), full = box.querySelector(".ls-clip-full");
    full.hidden = !full.hidden;
    box.querySelector(".ls-clip-short").hidden = !full.hidden;
  });
  // A fold (COURSE_SOP D18): a button that shows its details and hides them again, its label flipping from `show ▾` to
  // `hide ▴` and back. `target` is a selector for what it shows. A page's own click handler on the button runs before
  // this one, so it can fill the details on the first click.
  const foldText = (open, show, hide) => `${esc(open ? hide : show)} <span class="ls-chev" aria-hidden="true">${open ? "▴" : "▾"}</span>`;
  const foldBtn = (target, show, hide, { open = false, cls = "ls-btn main", attrs = "" } = {}) =>
    `<button type="button" class="${cls}" data-fold="${esc(target)}" data-label="${esc(show)}" data-hide="${esc(hide)}" aria-expanded="${open}"${attrs}>${foldText(open, show, hide)}</button>`;
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-fold]");
    if (!b || !b.isConnected) return;  // a page that drew itself again on this click has drawn the fold as it should be
    const open = b.getAttribute("aria-expanded") !== "true";
    document.querySelectorAll(b.dataset.fold).forEach((p) => { p.hidden = !open; });
    b.setAttribute("aria-expanded", String(open));
    b.innerHTML = foldText(open, b.dataset.label, b.dataset.hide);
  });
  const PHONE = "(max-width: 860px)";  // the phone layout: focus mode, the lessons sheet (style.css)
  const touch = () => matchMedia(PHONE).matches && matchMedia("(pointer: coarse)").matches;  // a phone, not a narrow window
  const POINTS = { check: 10, fix: 5, task: 15, shown: 5, done: 30 };  // shown: a task done after "Show me"

  // Every "Unit 4" in a unit's words is a link to that unit. Unit 0 plans the job, Unit 7 is the Agent page, 8 to 13 test it in a pilot,
  // 14 and 15 launch it and ask if it paid off, and 16 to 24 (Advanced, for builders) fix and prove it in code, put it on a host, connect real systems,
  // give it a voice, search by meaning, give it skills, send its traces to a tracing tool, and look past one agent: when to split, and frameworks.
  const LESSONS = { 0: ["plan", "Plan the job"], 1: ["prompt", "LLM & prompt"], 2: ["memory", "Memory"], 3: ["knowledge", "Knowledge"], 4: ["tools", "Tools"],
    5: ["loop", "Loop"], 6: ["guardrails", "Guardrails"], 7: ["agent", "Agent"], 8: ["trace", "Tracing"], 9: ["errors", "Error analysis"],
    10: ["tests", "Evals"], 11: ["judge", "LLM judge"], 12: ["watch", "Monitoring"], 13: ["change", "Releases"],
    14: ["launch", "Launch"], 15: ["value", "ROI"], 16: ["fix", "Penny's code"], 17: ["prove", "Tests and CI"],
    18: ["host", "Deploy"], 19: ["connect", "APIs and MCP"], 20: ["voice", "Voice"], 21: ["vectors", "Vector search"], 22: ["skills", "Skills"],
    23: ["observe", "Observability"], 24: ["beyond", "Beyond one agent"] };
  // link(6, "Unit 6", "approve") opens that unit at its lesson; a lesson's words link each "(Unit 6)" and "(lesson 3)" this way.
  const link = (k, text = `Unit ${k}`, lesson = "") => LESSONS[k]
    ? `<a class="ls-link" href="${k === 7 ? "/agent" : `/learn/${LESSONS[k][0]}${lesson ? `#${lesson}` : ""}`}" title="Unit ${k}: ${esc(LESSONS[k][1])}">${text}</a>` : text;
  // A chat from Penny's pilot week, by its id (w034): it opens the whole chat in Review, in a new tab, so the lesson stays put.
  // Lesson words say who and what first ("Maya's kettle chat"); an id they keep is always this link (COURSE_SOP H5).
  const chatLink = (id, text = id) => `<a class="ls-link ls-chat" href="/review?set=first_week&id=${encodeURIComponent(id)}" target="_blank" rel="noopener" title="Open chat ${esc(id)} in Review">${text}<span aria-hidden="true"> ↗</span></a>`;
  // Skips what's inside a tag or a link already, and the unit you're on.
  const linked = (html, self) => String(html ?? "").replace(/<a\b[\s\S]*?<\/a>|<[^>]+>|\bUnit (2[0-4]|1[0-9]|[0-9])\b/g, (m, k) => k && +k !== self ? link(+k, m) : m);

  // POST or GET JSON; a failed call throws its message ("The model call failed: ..."), its status, and words: true when
  // it's a 4xx the server wrote for people ("No such trace"), which oops() shows as it is.
  async function api(url, body) {
    const on = current?.step;  // the step you were on when you ran it
    const r = await fetch(url, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const data = await r.json().catch(() => ({}));
    const said = typeof data.detail === "string";
    if (!r.ok) throw Object.assign(new Error(said ? data.detail : `${r.status} ${r.statusText}`), { status: r.status, words: said && r.status < 500 });
    // Something you ran (a model call, a tool, a test case...): the step's task, if it has one, gets to check it.
    if (body !== undefined && url.startsWith("/api/learn/") && current?.step === on) tried(url.slice(11).split("?")[0], { request: body, reply: data });
    return data;
  }

  // A failed call, in words (COURSE_SOP D21). A 4xx brings words the server wrote for people, so they show as they are.
  // A 5xx, a dropped connection or a crash says it didn't finish and what to do, with the raw words in a fold for a
  // builder. inline: a span, for a table cell or a line of text. The caller puts the button back.
  function oops(err, lead = "That didn't finish, so there's no result", inline = false) {
    const msg = String(err?.message ?? err ?? ""), [box, line] = inline ? ["span", "span"] : ["div", "p"];
    if (err?.words) return `<${line} class="ls-err">${esc(msg)}</${line}>`;
    const fold = msg ? `<details class="ls-peek"><summary>What the server said</summary>${esc(msg)}</details>` : "";
    return `<${box} class="ls-oops"><${line} class="ls-err">${lead}. Try again in a moment.</${line}>${fold}</${box}>`;
  }

  // A row of boxes with arrows: the shape of a process. Each box: { label, sub, ring, id }.
  const flow = (boxes, active) => `<ol class="ls-flow">${boxes.map((b) => `<li class="${b.ring || ""} ${b.id && b.id === active ? "on" : ""}" ${b.id ? `data-id="${b.id}"` : ""}>
      <b>${b.label}</b>${b.sub ? `<small>${b.sub}</small>` : ""}</li>`).join("")}</ol>`;

  // The kinds of "Try it", so you know before you start what you'll do, and whether it calls the real model and waits.
  // A lab: { kind: one of these, live: true if it calls the model, do: "what to do, a verb first", html: the widget's mount point }.
  // "on the site" and "in your code" happen off this page (the store, the Agent page, your editor and terminal), and
  // end on lab.work: where your own work stands, checked. "read the numbers" is a figure with nothing to press (I6).
  const LAB = ["ask the model", "click to explore", "read the numbers", "compare", "step through", "edit and run", "read a trace", "on the site", "in your code"];
  const labs = (st) => [].concat((typeof st.lab === "function" ? st.lab() : st.lab) || []);
  // SAY: the words a Try it asks you to type, ready to use, under its do line: lab.say = { at, into, items }. Each item
  // is the words, or { label, text } with a short name before them. at: "/shop" or "/agent" (a #hash may follow): each
  // item gets an Open link that starts a fresh chat there, in its own tab, with the words typed in but not sent
  // (web/widget.js reads ?chat=), so each item stands on its own; Copy is for a chat that's already open. into: "#id"
  // of a box in this lesson: the button is "Add this line", which puts the words at the end of that box. With neither
  // it's Copy alone, for a value to paste in another page's form. Your own words (a review, a note, a name) get no chip.
  const SAY_AT = { "/shop": "Open in the store", "/agent": "Open on the Agent page" };
  const sayUrl = (at, text) => { const [path, hash] = at.split("#"); return `${path}?chat=${encodeURIComponent(text)}${hash ? `#${hash}` : ""}`; };
  // An item may also be { step, text }: step is HTML saying what to do with those words, and the items become a numbered
  // list, each step with its own words under it (Unit 6's "Human in the loop": ask for $40 off, then ask for a person).
  const sayOne = (sv, it) => {
    const { label, text } = typeof it === "string" ? { text: it } : it, page = sv.at && sv.at.split("#")[0];
    return `<div class="ls-say${page ? " chat" : ""}">${label ? `<small>${esc(label)}</small>` : ""}<span class="ls-say-t">${esc(text)}</span><span class="ls-say-b">${page
      ? `<a class="ls-say-open" href="${esc(sayUrl(sv.at, text))}" target="copperpot-${page.slice(1)}">${SAY_AT[page]} ↗</a>` : ""}${sv.into
      ? `<button type="button" class="ls-say-add" data-into="${esc(sv.into)}">Add this line</button>` : `<button type="button" class="ls-say-copy">Copy</button>`}</span></div>`;
  };
  const sayHtml = (sv, self) => sv.items.some((it) => it && it.step)
    ? `<ol class="ls-says ls-steps">${sv.items.map((it) => `<li><p>${linked(it.step || "", self)}</p>${sayOne(sv, it)}</li>`).join("")}</ol>`
    : `<div class="ls-says">${sv.items.map((it) => sayOne(sv, it)).join("")}</div>`;
  const flash = (b, words) => { b.dataset.was ??= b.textContent; b.textContent = words; clearTimeout(b._t); b._t = setTimeout(() => { b.textContent = b.dataset.was; }, 2200); };
  document.addEventListener("click", async (e) => {
    const b = e.target.closest(".ls-say-copy, .ls-say-add");
    if (!b) return;
    const t = b.closest(".ls-say").querySelector(".ls-say-t"), text = t.textContent;
    if (b.classList.contains("ls-say-add")) {
      const box = document.querySelector(b.dataset.into);
      if (!box) return;
      const v = box.value.replace(/\s+$/, "");
      if (v.includes(text)) return flash(b, "Already in ✓");
      box.value = `${v}${v ? "\n" : ""}${text}`;
      box.dispatchEvent(new Event("input", { bubbles: true }));
      box.focus(); box.scrollTop = box.scrollHeight;
      return flash(b, "Added ✓");
    }
    try { await navigator.clipboard.writeText(text); flash(b, "Copied ✓"); }
    catch {  // no clipboard here (an old browser, a page not on localhost): select the words, so a long press or ⌘C copies them
      const r = document.createRange(); r.selectNodeContents(t);
      getSelection().removeAllRanges(); getSelection().addRange(r);
      flash(b, "Selected: copy it");
    }
  });
  // The label on every block: a small icon, the block's name, and a detail after it.
  const tag = (icon, name, more) => `<span class="du-lbl"><i aria-hidden="true">${icon}</i>${name}${more ? `<em>${more}</em>` : ""}</span>`;

  // The four rings, as small tags: where a part lives.
  const RING = { model: "The model", context: "Sent to the model", code: "Runs in your code", around: "Around the agent" };
  const ring = (r) => `<span class="ag-ring ${r}">${RING[r]}</span>`;

  // A message, drawn as the model gets it: its role, then its words.
  const bubble = (m) => `<div class="ls-msg ${m.role}"><span>${esc(m.role)}</span>${m.tool_calls
    ? `asks for ${m.tool_calls.map((c) => `<code>${esc(c.function.name)}(${esc(c.function.arguments === "{}" ? "" : c.function.arguments)})</code>`).join(", ")}`
    : `<p>${esc(m.content)}</p>`}</div>`;

  // A chat between a customer and Penny, drawn like the store's chat (G10). say(side, who, html, opts): side "c" is the
  // customer (right, violet), "p" is Penny (left, gray); html is the words, already safe (<p>esc(...)</p>, clip(), md()).
  // opts.tool (a name or a list) goes in Penny's label as ⚙ tool; opts.cls adds a class ("err" for a failed turn).
  // talk(...bubbles) wraps them in one chat. A cut reply uses clip(), so it ends in … and Show all ▾ (F10).
  const say = (side, who, html, { tool = "", cls = "" } = {}) => {
    const tools = [].concat(tool || []).filter(Boolean);
    return `<div class="ls-bub ${side}${cls ? ` ${cls}` : ""}"><small>${esc(who)}${tools.length ? ` · ⚙ ${tools.map((x) => `<code>${esc(x)}</code>`).join(", ")}` : ""}</small>${html}</div>`;
  };
  const talk = (...bubs) => `<div class="ls-chat">${bubs.flat(Infinity).join("")}</div>`;  // turns may come as [[c, p], ...]

  // One model call from a lesson (/api/learn/chat). Nothing is saved. With tools: true the model sees the tool list
  // and may ask for one, but nothing runs it; with run_tools: true the tools that only read run for real, and the ones
  // that change data are only described. The step's task sees it as e.kind "chat", with e.request and e.reply.
  const chat = async (body) => {
    const r = await api("/api/learn/chat", body);
    // What you sent, kept on the reply (not as a field, so it never shows in Behind the scenes): Play the turn numbers it.
    if (r && typeof r === "object") Object.defineProperty(r, "_sent", { value: body.messages || [], enumerable: false });
    return r;
  };

  // Ask the model, here in the lesson. opts: { system, editSystem, message, messages, label, values, onReply }.
  // `messages` are sent before the new one (the chat so far). Shows the reply, the tokens, and the request.
  function askBox(el, opts = {}) {
    const id = Math.random().toString(36).slice(2, 7);
    el.innerHTML = `<div class="ls-ask">
      ${opts.system !== undefined ? `<label class="ls-lab">System prompt${opts.editSystem === false ? "" : " <i>(edit me)</i>"}
        <textarea rows="${opts.rows || 3}" id="sys-${id}" ${opts.editSystem === false ? "readonly" : ""}>${esc(opts.system)}</textarea></label>` : ""}
      ${(opts.messages || []).length ? `<div class="ls-lab">The chat so far</div><div class="ls-msgs">${opts.messages.map(bubble).join("")}</div>` : ""}
      <form class="ls-row" id="f-${id}"><textarea id="msg-${id}" class="ls-line" rows="1" aria-label="Your message" placeholder="Type a message">${esc(opts.message || "")}</textarea>
        <button>${esc(opts.label || "Ask the model")}</button></form>
      <div class="ls-out" id="out-${id}" aria-live="polite"></div></div>`;
    el.querySelector("form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const out = el.querySelector(`#out-${id}`), sys = el.querySelector(`#sys-${id}`);
      const msg = el.querySelector(`#msg-${id}`).value.trim();
      if (!msg) return;
      out.innerHTML = `<p class="ls-wait">Asking ${esc(opts.model || "the model")}…</p>`;
      try {
        const r = await chat({ system: sys ? sys.value : "", values: opts.values || {}, model: opts.model || "",
          messages: [...(opts.messages || []), { role: "user", content: msg }] });
        out.innerHTML = reply(r);
        opts.onReply?.(r, msg);
      } catch (err) { out.innerHTML = oops(err, "The model didn't answer, so there's no reply"); }
    });
  }
  // A model reply: its words (or the tool it asked for), the tokens, Play the turn when tools ran, and Behind the scenes.
  // `under` is HTML that goes right under the words, where the customer would see it (the buttons Penny leaves).
  const reply = (r, under = "") => `<div class="ls-reply">${r.tool_calls?.length && !r.stopped ? toolAsk(r) : ""}${r.content ? `<div class="ls-md">${md(r.content)}</div>` : ""}${under}
    ${r.finish_reason === "length" ? `<p class="ls-cut"><b>Cut off:</b> it reached <code>max_tokens</code>.${r.content ? "" : r.thought
      ? ` It spent all ${n(r.output_tokens)} tokens <b>thinking</b> (you don't see that part), so no words were left for the reply.`
      : " Not one word fit."}</p>` : ""}
    <small>${n(r.input_tokens)} tokens in · ${n(r.output_tokens)} out${r.thinking_tokens ? ` (${n(r.thinking_tokens)} of them thinking)` : ""} · ${secs(r.latency_ms)}</small>${turn(r)}${peek(r)}</div>`;
  const args = (a) => { try { return Object.entries(JSON.parse(a || "{}")).map(([k, v]) => `${k}=${JSON.stringify(v)}`).join(", "); } catch { return a; } };
  const toolAsk = (r) => `<p class="ls-toolask">It asked for ${r.tool_calls.map((c) => `<code>${esc(c.name)}(${esc(args(c.arguments))})</code>`).join(", ")}.
    <b>Nothing ran it</b>, so it has no facts yet. In the real agent, code runs the tool and sends the result back (${link(4)}).</p>`;

  // ---- Play the turn ------------------------------------------------------------------------------------------
  // One turn of the loop, played one step at a time: who asks, each model call, the code running tools, the reply.
  // A strip of the steps (click one, or use Back and Next step), a line saying what happens, and one chat that grows.
  // Each call rings what it sends the model; what joins the chat is highlighted; a step that failed is red. Messages
  // are numbered as in Behind the scenes: the system prompt goes with every call, but it isn't counted.
  // play(spec) returns HTML, so a reply stays one string; one click handler on the page runs every player.
  //   spec.steps: [{ label, sub, kind: "model" | "code" | "bad", title, cap, upto, rings, from }]. upto: how many chat
  //     entries the step shows; rings: how many of them its call sends; from: the first new one (default: the last step's upto).
  //   spec.chat: [{ m: a message, n: its number, tag, cls: "mt-bad" (it failed) | "mt-held" (held back), never: never sent, html }].
  //   spec.strip: "flow" for big cards (a few steps), or small pills that wrap (the default). spec.lead, spec.foot: HTML around it.
  const PLAYS = new Map();
  let plays = 0;
  const ptChat = (spec, s, was) => {
    const st = spec.steps[s], from = st.from ?? (s ? spec.steps[s - 1].upto : 0);
    return spec.chat.slice(0, st.upto).map((e, i) => {
      const fresh = i >= from, cls = [e.m?.role === "system" ? "mt-sys" : "", i < (st.rings || 0) && !e.never ? "mt-sent" : "",
        fresh ? "mem-new" : "", fresh && s === was + 1 ? "mt-pop" : "", e.cls || ""].filter(Boolean).join(" ");
      if (e.html) return `<div class="${cls}">${e.html}</div>`;
      const b = bubble(e.m).replace(/<span>(.*?)<\/span>/, (_, r) =>
        `<span>${e.n ? `<i class="rq-n">${e.n}</i>` : ""}${r}${e.tag ? `<em class="rq-tag">${e.tag}</em>` : ""}</span>`);
      return `<div class="${cls}">${b}</div>`;
    }).join("");
  };
  const ptCap = (spec, s) => `<b>${s + 1} of ${spec.steps.length} · ${spec.steps[s].title || spec.steps[s].label}.</b> ${spec.steps[s].cap}`;
  function play(spec) {
    const id = `pt${++plays}`, flowy = spec.strip === "flow";
    PLAYS.set(id, spec);
    const card = (s, i) => `<li class="${[s.kind, i ? "" : "on"].filter(Boolean).join(" ")}"><button type="button" class="mt-go" data-s="${i}"${i ? "" : " aria-current"}>${flowy
      ? `<b>${i + 1} · ${s.label}</b>${s.sub ? `<small>${s.sub}</small>` : ""}` : `<i class="mt-k">${i + 1}</i>${s.label}`}</button></li>`;
    return `<div class="mt-play" data-pt="${id}" data-at="0">${spec.lead || ""}
      <ol class="${flowy ? "ls-flow" : "mt-strip"} mem-turn">${spec.steps.map(card).join("")}</ol>
      <p class="mt-cap" aria-live="polite">${ptCap(spec, 0)}</p><div class="ls-msgs mt-chat">${ptChat(spec, 0, -1)}</div>
      <div class="mt-nav"><button type="button" class="ls-btn mt-back" disabled>← Back</button><button type="button" class="ls-btn main mt-next">${spec.steps.length > 1 ? "Next step →" : "Play again ↺"}</button></div>${spec.foot || ""}</div>`;
  }
  function ptShow(root, s) {
    const spec = PLAYS.get(root.dataset.pt), was = +root.dataset.at, last = spec.steps.length - 1;
    root.dataset.at = s;
    root.querySelectorAll(".mem-turn li").forEach((li, i) => { li.classList.toggle("on", i === s); li.querySelector("button").toggleAttribute("aria-current", i === s); });
    root.querySelector(".mt-cap").innerHTML = ptCap(spec, s);
    root.querySelector(".mt-chat").innerHTML = ptChat(spec, s, was);
    root.querySelector(".mt-back").disabled = s === 0;
    root.querySelector(".mt-next").textContent = s === last ? "Play again ↺" : "Next step →";
  }
  document.addEventListener("click", (e) => {
    const root = e.target.closest?.("[data-pt]"), spec = root && PLAYS.get(root.dataset.pt);
    if (!spec) return;
    const at = +root.dataset.at, last = spec.steps.length - 1, go = e.target.closest(".mt-go");
    const to = go ? +go.dataset.s : e.target.closest(".mt-next") ? (at === last ? 0 : at + 1) : e.target.closest(".mt-back") ? Math.max(0, at - 1) : -1;
    if (to >= 0) ptShow(root, to);
  });

  // Play the turn for a live run (run_tools), as you: built from what the code ran, round by round. A turn that used
  // no tool has nothing to play. A tool that changes data didn't run (the code sent a note instead); a review that gave
  // the assistant instructions was held back by the code (guardrails.drop_orders), so it's struck out and never ringed.
  const SHORT = 220;
  const shortly = (s) => { s = String(s ?? ""); return s.length > SHORT ? `${s.slice(0, SHORT)}…` : s; };
  const codes = (xs) => [...new Set(xs)].map((x) => `<code>${esc(x)}</code>`).join(" and ");
  const span = (a, b) => (a === b ? `message ${a}` : `messages ${a}–${b}`);
  const failed = (x) => !!x && typeof x === "object" && ("error" in x || "not_found" in x);
  function turn(r) {
    const st = r.steps || [];
    if (!r.model_calls || (!st.length && !r.stopped)) return "";
    const calls = Math.max(r.model_calls, ...st.map((x) => x.call + 1));  // a round of tools is always read by a next call
    const req = r.request?.messages || [], cut = req.findIndex((m) => m.tool_calls);
    const said = (r._sent || req.slice(0, cut < 0 ? req.length : cut)).filter((m) => ["user", "assistant"].includes(m.role) && String(m.content || "").trim());
    const sys = req[0]?.role === "system" ? req[0].content : "";
    const chat = [{ m: { role: "system", content: sys ? `(${n(sys.length)} characters of prompt)` : "(the system prompt)" }, tag: "sent with every call, not counted" }];
    let k = 0;
    said.forEach((m, i) => chat.push({ m: { role: m.role, content: shortly(m.content) }, n: ++k, tag: i === said.length - 1 ? "your message" : "the chat so far" }));
    const steps = [{ label: "You ask", from: chat.length - 1, upto: chat.length, rings: 0,
      cap: `Your message joins the chat as <b>message ${k}</b>${k > 1 ? `, after the ${k - 1} before it` : ", under the system prompt"}. Nothing has gone to the model yet.` }];
    const held = r.held_back || [];
    let heldShown = false;
    for (let c = 1; c <= calls; c++) {
      const round = st.filter((x) => x.call === c), end = c === calls, ring = chat.length, upto = k;
      const want = round.length ? round.map((x) => ({ name: x.name, arguments: JSON.stringify(x.arguments || {}) }))
        : end && r.stopped ? (r.tool_calls || []).map((x) => ({ name: x.name, arguments: x.arguments || "{}" })) : [];
      if (want.length) {
        chat.push({ m: { role: "assistant", content: null, tool_calls: want.map((f) => ({ function: f })) }, n: ++k, tag: `call ${c}'s answer` });
        steps.push({ label: `Call ${c}`, kind: "model", upto: chat.length, rings: ring,
          cap: `The code sends the model what's ringed: the prompt and <b>${span(1, upto)}</b>. It doesn't answer yet: it asks for ${codes(want.map((f) => f.name))}, and that joins the chat as <b>message ${k}</b>.` });
      } else {
        chat.push({ m: { role: "assistant", content: shortly(r.content || "") }, tag: "the reply to you" });
        steps.push({ label: `Call ${c}`, kind: "model", upto: chat.length, rings: ring,
          cap: `The code sends the model everything ringed: the prompt and <b>${span(1, upto)}</b>. With what the tools found in front of it, the model writes the reply.` });
        break;
      }
      if (end && r.stopped) {
        steps.push({ label: "The limit stops it", kind: "bad", upto: chat.length, rings: 0,
          cap: `It still wants ${codes(want.map((f) => f.name))}, but that was call ${c}, the most this run allows. The loop stops: the tool never runs, and no reply comes back.` });
        break;
      }
      const k0 = k + 1, ran = round.filter((x) => x.ran), off = round.filter((x) => !x.ran), bad = ran.filter((x) => failed(x.result));
      round.forEach((x) => chat.push({ m: { role: "tool", content: shortly(JSON.stringify(x.result)) }, n: ++k,
        tag: !x.ran ? "not run: it changes data" : failed(x.result) ? "an error, added by the code" : "added by the code", cls: x.ran && failed(x.result) ? "mt-bad" : "" }));
      const drop = held.length && !heldShown && round.some((x) => x.name === "search_products");
      if (drop) { heldShown = true; held.forEach((h) => chat.push({ m: { role: "tool", content: `“${shortly(h)}”` }, tag: "held back · never sent", cls: "mt-held", never: true })); }
      steps.push({ label: round.length > 1 ? `The code runs ${round.length}` : "The code runs it", kind: "code", upto: chat.length, rings: 0,
        cap: `No model in this step: ${ran.length ? `the code runs ${codes(ran.map((x) => x.name))}` : "the code runs nothing"} and adds ${round.length > 1 ? "what came back" : "it"} as <b>${span(k0, k)}</b>.${off.length
          ? ` ${codes(off.map((x) => x.name))} would change data, so it doesn't run here: the code sends back a note saying so.` : ""}${bad.length
          ? ` ${codes(bad.map((x) => x.name))} sent back an error, in red: the model reads it on the next call.` : ""}${drop
          ? ` ${held.length > 1 ? `${held.length} reviews` : "One review"} gave the assistant instructions, so the code took ${held.length > 1 ? "them" : "it"} out first: struck out here, and never sent.` : ""}` });
    }
    return play({ steps, chat, lead: `<div class="ls-lab mt-lab">Play the turn: ${calls} model call${calls > 1 ? "s" : ""}, ${st.length ? `${st.length} tool${st.length === 1 ? "" : "s"}` : "no tool ran"}</div>` });
  }

  // Why the model stopped writing.
  const FINISH = { stop: "it finished (or reached a stop word)", length: "it hit max_tokens, so it was cut off", tool_calls: "it stopped to ask for a tool" };
  const finish = (r) => `<code>${esc(r.finish_reason)}</code>: ${FINISH[r.finish_reason] || "see the API's docs"}`;
  const pre = (x) => `<pre class="ag-pre">${esc(JSON.stringify(x, null, 2))}</pre>`;
  // What you sent, with each message in a box of its chat colour and numbered 1, 2, 3 as you'd count them. The
  // system prompt goes first, greyed: the model gets it every turn, but it isn't one of the chat's messages.
  const ROLE_SAYS = { user: "user", assistant: "assistant", tool: "tool result" };
  function sent(q) {
    if (!Array.isArray(q?.messages) || !q.messages.length) return pre(q);
    const [head, tail] = JSON.stringify({ ...q, messages: "⁣" }, null, 2).split('"⁣"');
    let k = 0;
    const box = (m, i) => {
      const body = JSON.stringify(m, null, 2).replace(/^/gm, "    ") + (i < q.messages.length - 1 ? "," : "");
      const sys = m.role === "system", role = ROLE_SAYS[m.role] ? m.role : "user";
      const lb = sys ? `<i class="rq-n rq-sys">system prompt</i>sent every turn, not counted`
        : `<i class="rq-n">${++k}</i>${esc(ROLE_SAYS[m.role] || m.role)}${m.tool_calls?.length ? " asks for a tool" : ""}`;
      return `<span class="rq-m ${sys ? "system" : role}" data-n="${sys ? "" : k}"><span class="rq-lb">${lb}</span>${esc(body)}</span>`;
    };
    return `<pre class="ag-pre ls-req">${esc(head)}[\n${q.messages.map(box).join("")}  ]${esc(tail)}</pre>`;
  }
  const back = (r) => ({ model: r.model, finish_reason: r.finish_reason, content: r.content, tool_calls: r.tool_calls,
    usage: { input_tokens: r.input_tokens, output_tokens: r.output_tokens }, latency_ms: r.latency_ms });
  // Behind the scenes, folded away: exactly what was sent, what came back, and the numbers.
  const peek = (r) => `<details class="ls-peek"><summary>Behind the scenes</summary>
    <dl class="ls-facts"><div><dt>Model</dt><dd>${esc(r.model)}</dd></div><div><dt>Stopped because</dt><dd>${finish(r)}</dd></div>
      <div><dt>Tokens</dt><dd>${n(r.input_tokens)} in · ${n(r.output_tokens)} out</dd></div><div><dt>Time</dt><dd>${secs(r.latency_ms)}</dd></div></dl>
    ${r.request ? `<div class="ls-lab">You sent the model</div>${sent(r.request)}` : ""}<div class="ls-lab">The model sent back</div>${pre(back(r))}</details>`;
  // The same for a batch of calls (the dice): one row per try, the request once (it's the same every time).
  function peekMany(rs) {
    const ok = rs.filter(Boolean);
    if (!ok.length) return "";
    return `<details class="ls-peek"><summary>Behind the scenes: ${ok.length} calls</summary>
      <table class="ls-calls"><tr><th>Try</th><th>Stopped because</th><th>Tokens in</th><th>Out</th><th>Time</th></tr>
        ${rs.map((r, i) => r ? `<tr><td>${i + 1}</td><td><code>${esc(r.finish_reason)}</code></td><td>${n(r.input_tokens)}</td><td>${n(r.output_tokens)}</td><td>${secs(r.latency_ms)}</td></tr>` : "").join("")}</table>
      <div class="ls-lab">You sent the model (the same every try)</div>${sent(ok[0].request)}
      <div class="ls-lab">The model sent back, try by try</div>${pre(ok.map((r) => ({ finish_reason: r.finish_reason, content: r.content })))}</details>`;
  }

  // Show text appearing word by word, the way the model wrote it (one piece at a time).
  function typeOut(el, text, ms = 70) {
    const words = String(text).split(/(\s+)/);
    el.textContent = "";
    let i = 0;
    return new Promise((done) => {
      const tick = () => {
        if (i >= words.length) return done();
        const w = document.createElement("span");
        w.className = /^\s+$/.test(words[i]) ? "" : "ls-word";
        w.textContent = words[i++];
        el.append(w);
        setTimeout(tick, /^\s+$/.test(words[i - 1]) ? 0 : ms);
      };
      tick();
    });
  }

  // ---- tasks: a quiet line at the foot of the Try it ---------------------------------------------------
  // A step can have task: { goal, checks: [{ label, ok: (e) => true/false }], show } (`goal` and `hint` stay in the data
  // for authors and tests; the page shows neither: the Try it's own line already says what to do).
  // Every model call here calls tried("chat", { reply, request }); a playground that doesn't call the model
  // calls tried("<kind>", { ...what happened }). Each check looks at that one event: e.kind, e.reply, e.request, ...
  // The checks run unseen. Until they all pass on one event, the line reads "Stuck? Show me how" (it opens `show`);
  // then "✓ It worked · +15 XP" (+5 if you opened Show me first). Nothing waits on a task. A task whose right result is a
  // red one says so instead (done: "It failed, as d25 did"), so a FAIL above the line doesn't read as a broken lesson.
  // A task can have then: { ok }: what the waiting Try it below asks (the fix). Until an event after the task meets it,
  // the bottom bar points at that Try it, not at the quick check. An event with a job id counts once (one run, one event).
  let current = null;  // { L, at, step }: the lesson and the step on show, so an event is checked against its task
  const taskId = (L, st) => st.id || L.steps.indexOf(st);
  const taskKey = (L, st) => `learn.task.${L.id}.${taskId(L, st)}`;
  const taskState = (L, st) => { try { return JSON.parse(localStorage.getItem(taskKey(L, st))) || {}; } catch { return {}; } };
  function tried(kind = "try", data = {}) {
    const st = current?.step, task = st?.task;
    if (!task) return;
    const e = { kind, ...data }, state = taskState(current.L, st), meets = (c) => { try { return !!c.ok(e); } catch { return false; } };
    if (e.job && state.job === e.job) return;
    if (state.done) {
      if (task.then && !state.then && meets(task.then)) {
        state.then = true; state.job = e.job;
        localStorage.setItem(taskKey(current.L, st), JSON.stringify(state));
        document.dispatchEvent(new Event("du:task"));
      }
      return;
    }
    if (!task.checks.every(meets)) return;
    state.done = true; state.job = e.job;
    localStorage.setItem(taskKey(current.L, st), JSON.stringify(state));
    drawTask(current.L, st);
    unwait();
    document.dispatchEvent(new Event("du:task"));
    window.track?.("task", { u: current.L.id, l: current.at + 1, d: state.shown ? "shown" : "done" });
    const box = document.getElementById("du-task");
    award(`${current.L.id}:task:${taskId(current.L, st)}`, state.shown ? POINTS.shown : POINTS.task, box?.querySelector(".du-task-ok"));
    if (box) { burst(box, 24); sound("win"); }
  }
  // The line itself. Done stays done. Once the how has been shown, it's a fold: shut when you come back to the lesson.
  function drawTask(L, st, open = false) {
    const box = document.getElementById("du-task");
    if (!box || !st.task) return;
    const t = st.task, state = taskState(L, st);
    box.className = `du-task${state.done ? " done" : ""}`;
    box.innerHTML = state.done ? `<b class="du-task-ok">✓ ${esc(t.done || "It worked")} · +${state.shown ? POINTS.shown : POINTS.task} XP</b>`
      : state.shown ? `${foldBtn("#du-how", "Show me how", "Hide how", { open, cls: "du-task-link", attrs: ' aria-controls="du-how"' })}
          <p class="du-task-show" id="du-how"${open ? "" : " hidden"}><b>How:</b> ${linked(t.show, L.n)}</p>`
      : `<span>Stuck? <button type="button" class="du-task-link" data-show aria-expanded="false">${foldText(false, "Show me how", "")}</button></span>`;
  }
  // A Try it marked waits: true (the second of two) shows only its line until the task above it is done, so a phone
  // isn't two Try-its long at once. The task done, or Open it now, opens it; a task done before opens it on arrival.
  function unwait() {
    document.querySelectorAll(".du-card .du-try.du-wait").forEach((t) => { t.classList.remove("du-wait"); t.querySelector(".du-wait-bar")?.remove(); });
  }
  document.addEventListener("click", (e) => { if (e.target.closest(".du-card [data-unwait]")) unwait(); });
  document.addEventListener("click", (e) => {
    const b = e.target.closest("#du-task [data-show]");
    if (!b || !current?.step?.task) return;
    const state = taskState(current.L, current.step);
    state.shown = true;
    localStorage.setItem(taskKey(current.L, current.step), JSON.stringify(state));
    drawTask(current.L, current.step, true);
    document.querySelector("#du-task [data-fold]")?.focus();
  });

  // ---- XP: the "+10 XP" chip that flies to the counter, and a banner on a new level -------------
  // `from`: the button you clicked. The "+10 XP" flies from there to the counter, and the counter jumps when it lands.
  function award(key, points, from) {
    const { got, up } = window.XP.earn(key, points, true);
    if (!got) return 0;
    const land = (popUp) => {
      window.XP.draw(true);  // the sidebar card: the new total, and a glow
      const box = document.getElementById("du-xp");  // looked up again: the page may have moved on by now
      if (!box) return;
      window.XP.count(box.querySelector(".du-xpn") || box, window.XP.total());
      box.classList.remove("bump"); void box.offsetWidth; box.classList.add("bump");
      buzz(12);
      if (!popUp) return;
      const pop = document.createElement("span");
      pop.className = "du-pop"; pop.textContent = `+${got} XP`;
      box.append(pop); setTimeout(() => pop.remove(), 1200);
    };
    const trip = fly(from, `+${got} XP`);
    trip ? trip.then(() => land(false)) : land(true);
    if (up) setTimeout(() => { window.XP.levelUp(up, { burst: (el) => burst(el, 36) }); sound("win"); buzz([30, 40, 60]); }, trip ? 1000 : 300);
    return got;
  }

  // ---- the effects: confetti, the flying XP, and a little sound ----------------------------------
  // Quiet by default, so it suits an office or a shared screen: sound is off until you press the speaker on top
  // (saved in this browser). A right answer gets a small pop and the flying XP; confetti is kept for
  // three right in a row, a finished task, and a finished lesson. No files: the sounds are made by WebAudio.
  // With "reduce motion" set on your computer, nothing moves; the colours still say right or wrong.
  const calm = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const muted = () => localStorage.getItem("learn.sound") !== "1";
  let audio = null;
  const TUNES = {  // [frequency, start, length] in Hz and seconds
    ding: [[880, 0, .12], [1318.5, .08, .28]],
    bonk: [[196, 0, .18], [139, .12, .26]],
    win: [[523.3, 0, .14], [659.3, .11, .14], [784, .22, .14], [1046.5, .33, .42]],
  };
  function sound(kind) {
    if (muted()) return;
    try {
      audio ||= new (window.AudioContext || window.webkitAudioContext)();
      const t0 = audio.currentTime + .01;
      for (const [f, at, len] of TUNES[kind]) {
        const o = audio.createOscillator(), g = audio.createGain();
        o.type = kind === "bonk" ? "triangle" : "sine";
        o.frequency.setValueAtTime(f, t0 + at);
        if (kind === "bonk") o.frequency.exponentialRampToValueAtTime(f * .7, t0 + at + len);
        g.gain.setValueAtTime(.0001, t0 + at);
        g.gain.exponentialRampToValueAtTime(kind === "bonk" ? .3 : .18, t0 + at + .012);
        g.gain.exponentialRampToValueAtTime(.0001, t0 + at + len);
        o.connect(g).connect(audio.destination);
        o.start(t0 + at); o.stop(t0 + at + len + .05);
      }
    } catch { /* this browser can't play it: carry on without sound */ }
  }
  // A short buzz on an Android phone with sound on (iPhones have no vibrate in the browser): sound off means quiet.
  const buzz = (ms) => { if (!muted()) try { navigator.vibrate?.(ms); } catch {} };
  const middle = (el) => { const r = el.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
  function burst(el, count = 20) {  // confetti from the middle of el
    if (!el || calm()) return;
    const [x, y] = middle(el), bits = ["🎉", "⭐", "✨", "💚", "🎊", "🌟"];
    for (let i = 0; i < count; i++) {
      const s = document.createElement("span"), a = Math.PI * 2 * i / count + Math.random() * .4, d = 60 + Math.random() * 90;
      s.className = "du-bit"; s.textContent = bits[i % bits.length];
      s.style.left = `${x}px`; s.style.top = `${y}px`;
      document.body.append(s);
      const dx = Math.cos(a) * d, dy = Math.sin(a) * d;
      s.animate([{ transform: "translate(-50%, -50%) scale(.3)", opacity: 1 },
        { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px)) scale(1.1)`, opacity: 1, offset: .55 },
        { transform: `translate(calc(-50% + ${dx * 1.2}px), calc(-50% + ${dy + 70}px)) rotate(${Math.random() * 300 - 150}deg) scale(.8)`, opacity: 0 }],
        { duration: 900 + Math.random() * 400, easing: "cubic-bezier(.2, .8, .4, 1)" }).onfinish = () => s.remove();
    }
  }
  function fly(from, text) {  // a promise that ends when it lands, or null (nothing to fly from, or reduce motion)
    const card = document.querySelector("#side-xp b");
    const box = card?.offsetParent ? card : document.getElementById("du-xp");
    if (!from || !box || calm() || !Element.prototype.animate) return null;
    const [x, y] = middle(from), [bx, by] = middle(box), toY = Math.max(by, 14);  // the counter may be scrolled away: aim at the top
    const s = document.createElement("span");
    s.className = "du-fly xp-chip"; s.innerHTML = `${window.icon("bolt")} ${esc(text)}`;
    s.style.left = `${x}px`; s.style.top = `${y}px`;
    document.body.append(s);
    return s.animate([{ transform: "translate(-50%, -50%) scale(.5)", opacity: 0 },
      { transform: "translate(-50%, -150%) scale(1.35)", opacity: 1, offset: .3 },
      { transform: `translate(calc(-50% + ${bx - x}px), calc(-50% + ${toY - y}px)) scale(.7)`, opacity: .85 }],
      { duration: 950, easing: "cubic-bezier(.45, 0, .55, 1)" }).finished.then(() => s.remove(), () => s.remove());
  }

  // The options of a check, in a mixed-up order, so the right answer isn't always in the same place.
  // The order comes from the question's words, so it's the same every time you see that question.
  // `turn`: move every option along by that many places (the second go at a question looks different).
  function shuffled(q, turn = 0) {
    const order = q.options.map((_, j) => j);
    let h = 7;
    for (let i = 0; i < q.q.length; i++) h = (Math.imul(h, 31) + q.q.charCodeAt(i)) >>> 0;
    for (let k = order.length - 1; k > 0; k--) {
      h = (Math.imul(h, 1103515245) + 12345) >>> 0;
      const r = (h >>> 8) % (k + 1);
      [order[k], order[r]] = [order[r], order[k]];
    }
    return [...order.slice(turn % order.length), ...order.slice(0, turn % order.length)];
  }

  // ---- the lesson itself ---------------------------------------------------------------------
  // The two certificates: Basic needs the sidebar's units less the Grow ones (data-optional, Units 16 to 24),
  // Advanced needs every one.
  const doneAll = (sel) => [...document.querySelectorAll(sel)].every((a) => localStorage.getItem(`learn.done.${a.dataset.lesson}`));
  const basicDone = () => doneAll(".side [data-lesson]:not([data-optional])"), advancedDone = () => doneAll(".side [data-lesson]");
  // About how many minutes a step takes: its own `mins`, or its words at 200 a minute, plus 2 for a playground,
  // 2 for a task and half a minute for a quick check. The final check: half a minute a question.
  function mins(st) {
    if (st.mins) return st.mins;
    let html = "";
    try { html = typeof st.body === "function" ? st.body() : st.body || ""; } catch {}
    try { html += labs(st).map((lb) => ` ${lb.do || ""}`).join("") + ` ${st.note || ""}`; } catch {}
    const words = `${html.replace(/<[^>]+>/g, " ")} ${st.idea || ""}`.split(/\s+/).filter(Boolean).length;
    return Math.max(1, Math.round(words / 200 + (st.mount ? 2 : 0) + (st.task ? 2 : 0) + (st.check ? .5 : 0)));
  }

  // The first unit you open each day says hello in the bar on top for a few seconds, then it settles into the XP
  // chip as 🔥 and the days. A run of days: "Day 3 in a row". After a gap: "Welcome back", never "you lost your streak".
  const dayKey = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const learnDays = () => { try { return JSON.parse(localStorage.getItem("learn.days") || "[]"); } catch { return []; } };
  const dayRun = () => window.XP.streak?.() || 0;  // today counts: you're here (xp.js), so the hello and the 🔥 chip agree
  function greet() {
    const now = new Date(), today = dayKey(now), y = new Date(now); y.setDate(y.getDate() - 1);
    const days = learnDays();
    if (!days.length || localStorage.getItem("learn.hello") === today) return { until: 0 };
    localStorage.setItem("learn.hello", today);
    const ran = days.includes(today) || days.includes(dayKey(y));
    const html = ran ? `${window.icon("fire")} <b>Day ${dayRun()} in a row.</b><span class="du-hello-more"> Nice to see you.</span>` : '👋 <b>Welcome back.</b><span class="du-hello-more"> Pick up where you left off.</span>';
    const until = Date.now() + 4500;
    setTimeout(() => document.querySelector(".du-top.hello")?.classList.add("settle"), 4000);
    setTimeout(() => { document.querySelector(".du-top.hello")?.classList.remove("hello", "settle"); document.querySelector(".du-hello")?.remove(); }, 4500);
    return { until, html };
  }

  // Two fixes for whatever a lesson draws, its words, its Try it and its checks, whenever it draws it:
  // - an order number (CP-1006) never breaks at its hyphen, so "CP-" doesn't end one line and "1006" start the next;
  // - a prompt box grows to show its whole prompt, up to 12 lines, so a phone doesn't cut a line in half.
  // The nodes tidy() adds are its own, not news: the follow in start() never scrolls to them (UAT row 210). Nor are
  // the dotted words and step buttons ask.js adds a frame after a press: they share this set.
  const tidied = (window.__duTidied ||= new WeakSet());
  function tidy(root) {
    const ID = /CP-\d+/g;
    const fit = (t) => {
      if (!t.offsetParent) return;  // hidden: it's fitted when it shows
      const key = `${t.value.length}:${t.offsetWidth}`;
      if (t._fit === key) return;  // the same words at the same width: leave it, and the page, be
      t._fit = key;
      // Measuring starts from the box's own height, so for a moment the page is shorter: at the bottom of the page that
      // scrolls it up (plan#number, under its Markdown box), so put the scroll back.
      const y = scrollY;
      t.style.height = "";
      const lh = parseFloat(getComputedStyle(t).lineHeight) || 20, edge = t.offsetHeight - t.clientHeight;
      if (t.scrollHeight > t.clientHeight) t.style.height = `${Math.min(t.scrollHeight, lh * 12 + 24) + edge}px`;
      if (scrollY !== y) scrollTo(scrollX, y);
    };
    let queued = false;
    const run = () => {
      queued = false;
      const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT,
        { acceptNode: (n) => /CP-\d/.test(n.data) && !n.parentElement.closest("textarea, script, style, .nb")
          // In a flex or grid box a span is an item of its own, set apart from the words around it: leave that text be.
          && !/flex|grid/.test(getComputedStyle(n.parentElement).display) ? 1 : 2 });
      const found = []; for (let n; (n = w.nextNode());) found.push(n);
      for (const n of found) {
        const bits = []; let i = 0;
        for (const m of n.data.matchAll(ID)) {
          bits.push(document.createTextNode(n.data.slice(i, m.index)), Object.assign(document.createElement("span"), { className: "nb", textContent: m[0] }));
          i = m.index + m[0].length;
        }
        bits.push(document.createTextNode(n.data.slice(i)));
        bits.forEach((x) => tidied.add(x));
        n.replaceWith(...bits);
      }
      root.querySelectorAll("textarea").forEach(fit);
    };
    const soon = () => { if (!queued) { queued = true; requestAnimationFrame(run); } };
    new MutationObserver(soon).observe(root, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["class", "hidden"] });
    root.addEventListener("input", (e) => { if (e.target.matches?.("textarea")) fit(e.target); });
    // A one-line message box (textarea.ls-line) wraps, so a long message shows whole on a phone, and Enter still sends
    // it, as it did when it was an input. A pick button fills one without an input event: fit it after the click.
    root.addEventListener("keydown", (e) => {
      if (e.key !== "Enter" || e.shiftKey || e.isComposing || !e.target.matches?.("textarea.ls-line")) return;
      e.preventDefault(); e.target.form?.requestSubmit();
    });
    root.addEventListener("click", soon);
    addEventListener("resize", soon);
  }

  // carry: { from: "connect", steps: [...], quiz: { 4: 0 } }: lessons that moved here from another unit (steps:, or
  // every lesson here) bring what this browser saved for them there: the answers, the lessons opened and the tasks done,
  // and a final-check answer by its number there → here. Once only, while this unit has nothing saved. Finished there
  // with all the moved ones opened, and this unit counts as done too, so no certificate is lost to the move (Unit 24,
  // 2026-12-08); a lesson added here later can't have been opened there, so it isn't counted (2026-12-09).
  function carryOver(L) {
    const { from, quiz = {} } = L.carry, ls = localStorage;
    const get = (k) => { try { return JSON.parse(ls.getItem(k)); } catch { return null; } };
    if (ls.getItem(`learn.ans.${L.id}`) || ls.getItem(`learn.seen.${L.id}`) || ls.getItem(`learn.done.${L.id}`)) return;
    const ids = L.carry.steps || L.steps.map((st) => st.id).filter(Boolean), keys = new Set(ids.flatMap((id) => [`s:${id}`, `f:${id}`]));
    const was = get(`learn.ans.${from}`) || {}, wasSeen = get(`learn.seen.${from}`) || [];
    const ans = Object.fromEntries(Object.entries(was).filter(([k]) => keys.has(k)));
    for (const [there, here] of Object.entries(quiz)) if (was[`q${there}`] !== undefined) ans[`q${here}`] = was[`q${there}`];
    const seen = wasSeen.filter((k) => keys.has(k));
    if (!Object.keys(ans).length && !seen.length) return;
    ls.setItem(`learn.ans.${L.id}`, JSON.stringify(ans));
    ls.setItem(`learn.seen.${L.id}`, JSON.stringify(seen));
    for (const id of ids) { const t = ls.getItem(`learn.task.${from}.${id}`); if (t && !ls.getItem(`learn.task.${L.id}.${id}`)) ls.setItem(`learn.task.${L.id}.${id}`, t); }
    const opened = ids.every((id) => seen.includes(`s:${id}`) || ans[`s:${id}`] !== undefined);
    if (ls.getItem(`learn.done.${from}`) && opened) ls.setItem(`learn.done.${L.id}`, JSON.stringify({ got: null, of: L.quiz.length, from }));
  }

  function start(L) {
    const root = document.getElementById("lesson");
    tidy(root);
    if (L.carry) try { carryOver(L); } catch { /* storage blocked: start fresh */ }
    const S = L.steps.length, Q = L.quiz.length;
    const pass = Math.ceil(Q * 2 / 3);
    localStorage.setItem(`learn.checks.${L.id}`, L.steps.filter((st) => st.check).length);  // the sidebar's ring: quick checks answered, plus the final check
    const saved = (k, fallback) => { try { return JSON.parse(localStorage.getItem(`learn.${k}.${L.id}`)) ?? fallback; } catch { return fallback; } };
    const ans = saved("ans", {});          // { "s:dice": 1, "f:dice": 2, q0: 2 }: the option picked in each check
    const seen = new Set(saved("seen", [])); // the steps you've opened, in any order
    // Minutes per lesson: the server's count (window.UNIT_MINS, workshop/coach.py lesson_minutes), so the Intro and the
    // course map say the same; this browser's own count only if the two lists don't line up.
    const given = Array.isArray(window.UNIT_MINS) && window.UNIT_MINS.length === L.steps.length ? window.UNIT_MINS : null;
    const time = L.steps.map((st, i) => given ? given[i] : mins(st)), quizMins = Math.ceil(Q / 2), total = time.reduce((a, b) => a + b, 0) + quizMins;
    localStorage.setItem(`learn.mins.${L.id}`, total);  // for the path map and the Continue card
    // The ★ core path (workshop/learn.py's CORE, on the sidebar link): the lessons here a short-on-time reader takes.
    const coreOf = document.querySelector(`.side [data-lesson="${L.id}"]`)?.dataset.core || "";
    const core = new Set(coreOf === "all" ? L.steps.map((_, i) => i) : coreOf.split(" ").filter(Boolean).map((n) => n - 1));
    // The screens: the steps, then a "Fix it" for each quick check you got wrong, then the final check, then the end.
    // A fix is a step's check you answered wrong the first time; it stays on the list once it's there.
    let fixes = [], F = 0, last = S + Q;
    const tracked = new Set();  // the screens this page load has told telemetry about (draw)
    const refresh = () => {
      fixes = L.steps.map((st, i) => i).filter((i) => L.steps[i].check && ans[`s:${L.steps[i].id || i}`] !== undefined && ans[`s:${L.steps[i].id || i}`] !== L.steps[i].check.answer);
      F = fixes.length; last = S + F + Q;
    };
    refresh();
    const hashId = () => { const x = decodeURIComponent(location.hash.slice(1)); return (L.moved || {})[x] || x; };  // an old lesson's id: where it is now
    if (hashId().startsWith("/")) { location.replace(hashId()); return; }  // moved to another unit: /learn/connect#search
    const h = hashId(), named = L.steps.findIndex((st) => st.id && st.id === h);  // #playground or #8
    const toOut = !!L.output && h === L.output.id;  // #spec on Unit 0: its end screen, or the lesson to do first
    let at = h === "intro" || !h ? -1 : named >= 0 ? named : Math.min(Math.max(parseInt(h, 10) || 1, 1), last + 1) - 1;
    let pick = null;                       // the option chosen but not checked yet
    let just = false;                      // a check was just answered: play its effect once
    let streak = 0;                        // right answers in a row, this visit
    const hello = greet();                 // the first lesson of the day: a kind word on top, for a few seconds
    let back = window.Account?.back?.() || "";  // the hosted site, back on a later day and signed out: sign in to keep it (once)
    if (back) hello.until = 0;             // it says Welcome back itself
    const done = () => localStorage.getItem(`learn.done.${L.id}`);
    const save = () => { localStorage.setItem(`learn.ans.${L.id}`, JSON.stringify(ans)); localStorage.setItem(`learn.seen.${L.id}`, JSON.stringify([...seen])); saveWrong(); };
    const sid = (i) => L.steps[i].id || i;
    const kind = (i) => i < 0 ? "intro" : i < S ? "step" : i < S + F ? "fix" : i < last ? "quiz" : "end";
    const stepOf = (i) => i < S ? i : i < S + F ? fixes[i - S] : -1;  // the step a screen is about (a fix is about its step)
    const keyOf = (i) => i < S ? `s:${sid(i)}` : i < S + F ? `f:${sid(fixes[i - S])}` : `q${i - S - F}`;  // by the step's id, so adding a step keeps your answers
    const checkOf = (i) => i < S + F ? L.steps[stepOf(i)].check : L.quiz[i - S - F];
    const right = (i) => ans[keyOf(i)] !== undefined && ans[keyOf(i)] === checkOf(i).answer;
    const quizGot = () => L.quiz.filter((_, j) => right(S + F + j)).length;
    const quizDone = () => L.quiz.filter((_, j) => ans[`q${j}`] !== undefined).length;
    const fixed = () => fixes.filter((_, k) => right(S + k)).length;
    const open = (from, to) => { for (let i = from; i < to; i++) if (ans[keyOf(i)] === undefined) return i; return -1; };
    if (toOut) at = quizDone() === Q ? last : Math.max(0, L.steps.findIndex((st) => st.id === L.output.from?.()));
    // Minutes left: the lessons not done yet (stepDone, the Intro foot's rule), plus the final check if it isn't done.
    const left = () => L.steps.reduce((a, st, i) => a + (stepDone(i) ? 0 : time[i]), 0) + (quizDone() < Q ? quizMins : 0);
    // The address of the screen on show: #intro, a lesson's id (#playground), or its number.
    const hashOf = () => at < 0 ? "intro" : at < S && L.steps[at].id ? L.steps[at].id : at + 1;
    // Where you are, for the Continue card in the sidebar (web/xp.js).
    const remember = () => localStorage.setItem("learn.last", JSON.stringify({ id: L.id, n: L.n, name: L.name || L.title,
      href: `${location.pathname}#${hashOf()}`,
      where: { intro: "Intro", step: `Lesson ${at + 1} of ${S}`, fix: "Fixing mistakes", quiz: "Quiz", end: "The end" }[kind(at)],
      left: left(), done: !!done(), when: Date.now() }));
    const remembered = () => { remember(); window.XP.cont?.(); };

    // The pills on top, in one row: one per step, with its name and minutes, then the fixes (if any), then the final check.
    // A step is done when its quick check is answered (or, with no check, once you've opened it): it turns light teal with a ✓.
    // The emoji stay in the step's title; the pills drop them so all of them fit on one row.
    const bare = (s) => s.replace(/^[\p{Extended_Pictographic}\u200d\ufe0f\s]+/u, "");
    // A step: its title, then Read (the body), the Try it frames with the task at the foot of the last one, then the Takeaway.
    // The title's emoji stays in the lesson file; the screen shows the words only.
    // A short Read (under 60 words) leaves half a phone screen empty: its bold words, with their meanings from
    // GLOSSARY.md (server.py puts this unit's in window.UNIT_WORDS), fill it as a Key words card. Phones only (style.css).
    // A word the Read defines where it stands (“<b>BM25</b>, a ranking formula”, “a review: <b>indirect prompt
    // injection</b>”) isn't repeated on the card; an example (“a <b>tool</b>, like finding an order”) isn't a definition (UAT row 361).
    const defined = (html, m) => /^(, (?!like )|: | \((?!<))/.test(html.slice(m.index + m[0].length)) || html.slice(0, m.index).endsWith(": ");
    const keyWords = (html) => {
      html = String(html);
      const text = html.replace(/<[^>]+>/g, " ");
      if (text.split(/\s+/).filter(Boolean).length >= 60) return "";
      const W = window.UNIT_WORDS || {}, seen = new Set(), rows = [];
      for (const m of html.matchAll(/<b>([^<]{2,40})<\/b>/g)) {
        if (defined(html, m)) continue;
        const b = m[1], w = b.trim().toLowerCase(), key = W[w] ? w : W[w.replace(/s$/, "")] ? w.replace(/s$/, "") : "";
        if (key && !seen.has(key)) { seen.add(key); rows.push(`<dt>${esc(b.trim())}</dt><dd>${esc(W[key])}</dd>`); }
      }
      return rows.length >= 2 ? `<aside class="du-keys"><h3>${window.icon ? window.icon("book") : ""}Key words</h3><dl>${rows.join("")}</dl></aside>` : "";
    };
    // The fold for builders: closed, and labelled optional so nobody thinks the certificate needs it.
    const buildersHtml = (b) => `<details class="ls-peek ls-build" data-blk="For builders"><summary>▸ How it works (for builders)
        <em>Optional · not needed for the certificate</em></summary>${b.what ? `<p class="ls-build-what">${linked(b.what, L.n)}</p>` : ""}${linked(b.html || "", L.n)}${b.challenge
        ? `<p class="du-do ls-build-ch">${linked(b.challenge.text, L.n)}</p>${challengeHtml(b.challenge.day)}` : ""}</details>`;
    // CHALLENGE: a builder doesn't type the fix, a coding agent does; what you need is to know what each line is for.
    // So the box is three steps, all on the page: the brief to give a coding agent, its change to read (tap the line
    // that does the job: each line you tap says what it's for, and the right one earns the badge), and what the test
    // checks before and after. The words, the fix and the checks are workshop/challenges.py (window.CHALLENGES).
    const challengeHtml = (day) => {
      const c = (window.CHALLENGES || {})[day];
      if (!c) return "";
      const tap = (k, t, cls) => k === null ? esc(t) : `<button type="button" class="${cls}" data-k="${k}">${esc(t)}</button>`;
      const row = (r) => r.s === "@" ? `<div class="ch-file">${esc(r.t)}</div>` : r.s === "…" ? `<div class="ch-skip">⋯</div>`
        : Array.isArray(r.t) ? `<div class="ch-add">+ ${r.t.map((p) => tap(p.k, p.t, "ch-part")).join("")}</div>`
        : r.k !== null && r.k !== undefined ? `<button type="button" class="ch-add ch-tap" data-k="${r.k}">+ ${esc(r.t)}</button>`
        : `<div class="${{ "+": "ch-add", "-": "ch-del" }[r.s] || "ch-keep"}">${r.s === " " ? " " : r.s} ${esc(r.t)}</div>`;
      const mark = (ok) => ok ? `<td class="yes"><span aria-hidden="true">✓</span><span class="sr">passes</span></td>`
        : `<td class="no"><span aria-hidden="true">✗</span><span class="sr">fails</span></td>`;
      return `<div class="ch-box" data-ch="${day}">
        <p class="du-work-h">Your turn<span class="ch-found" data-found hidden>✓ Found it</span></p>
        <ol class="ch-steps">
          <li><p class="ch-step-h"><b>1</b>Ask for it</p><p>A brief a coding agent can't get wrong says three things:</p>
            <ul class="ch-brief"><li><span>Where</span><span>${c.where}</span></li><li><span>What</span><span>${c.what}</span></li>
              <li><span>Done when</span><span>The test <code>${esc(c.test)}</code> passes, and the test is unchanged.</span></li></ul>
            <p class="ch-copy"><button type="button" class="ch-copybtn" data-copy><svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><rect x="5.5" y="5.5" width="8" height="8" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M10.5 3.5v-.5A1.5 1.5 0 0 0 9 1.5H4A1.5 1.5 0 0 0 2.5 3v5A1.5 1.5 0 0 0 4 9.5h.5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg><svg class="ch-tick" viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M3 8.5l3.2 3.2L13 4.8" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg><span data-copylabel>Copy the brief</span></button><small data-copied>for Claude Code, Cursor or Copilot, in your own copy of the code</small></p>
            <textarea class="ch-copytext" readonly rows="6" aria-label="The brief, to copy" hidden>${esc(c.copy)}</textarea></li>
          <li><p class="ch-step-h"><b>2</b>Read its change</p><p>Here's one coding agent's fix: green lines are new, red ones are gone. <b>${esc(c.ask)}</b></p>
            <div class="ch-diff">${c.rows.map(row).join("")}</div><p class="ch-gloss" data-gloss aria-live="polite" hidden></p></li>
          <li><p class="ch-step-h"><b>3</b>Know it works</p><p>What the test checks, before the fix and after it:</p>
            <div class="ch-scroll"><table class="ch-tests"><thead><tr><th scope="col">The test checks</th><th scope="col">Before</th><th scope="col">After</th></tr></thead>
              <tbody>${c.checks.map((t) => `<tr><td>${esc(t.text)}</td>${mark(t.before)}${mark(true)}</tr>`).join("")}</tbody></table></div>
            <small class="ch-why">${c.why}</small></li></ol></div>`;
    };
    // A challenge's box when its fold opens: whether its badge is earned already, the taps on its lines, and Copy.
    function wireChallenge(box) {
      const day = box.dataset.ch, c = window.CHALLENGES[day], gloss = box.querySelector("[data-gloss]");
      const found = (yes) => { box.querySelector("[data-found]").hidden = !yes; box.classList.toggle("found", yes); };
      fetch(`/api/progress/challenge/${day}`).then((r) => r.ok ? r.json() : null).then((x) => x && found(x.found)).catch(() => {});
      box.addEventListener("click", (e) => {
        const b = e.target.closest("button");
        if (!b) return;
        if (b.dataset.copy !== undefined) return copyBrief(box, c.copy);
        if (b.dataset.k === undefined) return;
        const g = c.glosses[+b.dataset.k];
        box.querySelectorAll("[data-k]").forEach((x) => x.classList.toggle("on", x.dataset.k === b.dataset.k));
        gloss.textContent = g.g;
        gloss.classList.toggle("right", g.right);
        gloss.hidden = false;
        if (!g.right || box.classList.contains("found")) return;
        found(true);
        fetch(`/api/progress/challenge/${day}`, { method: "POST" }).then((r) => r.ok ? r.json() : null).then((x) => {
          if (x?.new_badges?.length) window.XP?.badgeUp?.(x.new_badges, { earned: x.badges_earned, total: x.badges_total,
            cheer: () => { sound("win"); buzz([30, 40, 60]); } });
        }).catch(() => {});
      });
    }
    // The brief goes on the clipboard; where the browser won't allow it, it shows in a box, selected, to copy by hand.
    function copyBrief(box, text) {
      const said = box.querySelector("[data-copied]"), area = box.querySelector(".ch-copytext");
      const by_hand = () => { area.hidden = false; area.focus(); area.select(); said.textContent = "Select it all and copy it:"; };
      if (!navigator.clipboard?.writeText) return by_hand();
      navigator.clipboard.writeText(text).then(() => {
        said.textContent = "Copied. Paste it to your coding agent.";
        // the pill says so too, for two seconds, then is ready to copy again
        const b = box.querySelector("[data-copy]"), lab = b.querySelector("[data-copylabel]");
        b.classList.add("done"); lab.textContent = "Copied";
        clearTimeout(b._t); b._t = setTimeout(() => { b.classList.remove("done"); lab.textContent = "Copy the brief"; }, 2000);
      }, by_hand);
    }
    // WORK: the foot of a Try it you do outside the page, in the store or on another page. It says where your work stands
    // (checkWork fills it in). The course is hosted and for people who don't code, so it shows no command to type; a
    // challenge has its own box (challengeHtml, above).
    const workHtml = (w) => `<div class="du-work" data-day="${w.day}" data-part="mission" aria-live="polite">
        <p class="du-work-h">Your work</p>
        <p class="du-work-st"><span class="du-mstate" data-state>…</span><span data-now>Checking your work…</span></p>
        <p class="du-work-foot"><button type="button" class="du-go ghost" data-recheck>Check my work</button></p></div>`;
    // A Try it that calls the model says so in its tag, unless its button already counts the calls (Unit 1's .ls-cost
    // line): then style.css hides the tag's "asks the real model" (.du-try:has(.ls-cost)), so it isn't said twice.
    const liveTag = (lb) => !lb.live ? esc(lb.kind) : lb.kind === "ask the model" ? `<span class="du-live du-alone">asks the real model</span>`
      : `${esc(lb.kind)}<span class="du-live"> · asks the real model</span>`;
    const stepHtml = (s) => {
      const ls = labs(s), task = `<section class="du-task" id="du-task" aria-live="polite"></section>`;
      // The task sits under the Try it it checks: the one marked taskHere, else the last one with a widget, so a code or
      // site Try it after it doesn't take it.
      const marked = ls.findIndex((lb) => lb.taskHere);
      const taskAt = marked >= 0 ? marked : ls.reduce((k, lb, i) => lb.html ? i : k, ls.length - 1);
      const body = typeof s.body === "function" ? s.body() : s.body, wait = (lb) => lb.waits && s.task && !taskState(L, s).done;
      // A hyphenated word (Long-term, top-k) stays whole: a phone broke "Long-" from "term memory".
      return `<h2><span class="du-num">Lesson ${L.steps.indexOf(s) + 1}:</span> ${esc(bare(s.title)).replace(/\S+-\S+/g, (w) => `<span class="nb">${w}</span>`)}</h2><div class="ls-step"><div class="ls-body" data-blk="Read">${linked(body, L.n)}${keyWords(body)}</div>
        ${ls.map((lb, i) => `<section class="du-try${wait(lb) ? " du-wait" : ""}"${lb.waits ? " data-waits" : ""} data-blk="Try it">${tag(window.icon("play"), "Try it", liveTag(lb))}
          ${lb.do ? `<p class="du-do">${linked(lb.do, L.n)}</p>` : ""}${lb.steps ? `<ol class="du-do-steps">${lb.steps.map((x) => `<li>${linked(x, L.n)}</li>`).join("")}</ol>` : ""}${lb.say ? sayHtml(lb.say, L.n) : ""}${linked(lb.html || "", L.n)}${lb.work ? workHtml(lb.work) : ""}${s.task && i === taskAt ? task : ""}${wait(lb)
            ? `<p class="du-shut-bar du-wait-bar"><span>It opens once the Try it above is done.</span><button type="button" class="du-unshut" data-unwait>Open it now</button></p>` : ""}</section>`).join("")}
        ${s.task && !ls.length ? task : ""}</div>
        ${s.builders ? buildersHtml(s.builders) : ""}
        ${s.note || s.idea ? `<aside class="du-note" data-blk="Takeaway">${tag(window.icon("pin"), "Takeaway")}${s.idea ? `<p class="du-idea">${linked(s.idea, L.n)}</p>` : ""}${s.note ? `<div class="du-why">${pts(linked(s.note, L.n))}</div>` : ""}${swLine(s)}</aside>` : ""}`;
    };
    // A Takeaway's note is up to three bullets, written as top-level <li>s (tests/test_takeaway_fit.py): each run of
    // them becomes one list, and a figure or table between them stays as it is.
    const pts = (html) => {
      const t = document.createElement("template"); t.innerHTML = html;
      let ul = null;
      [...t.content.childNodes].forEach((n) => {
        if (n.nodeName === "LI") { if (!ul) { ul = document.createElement("ul"); ul.className = "du-pts"; n.before(ul); } ul.append(n); }
        else if (n.nodeType !== 3 || n.textContent.trim()) ul = null;
      });
      return t.innerHTML;
    };
    // A lesson that teaches a switch (workshop/learn.py SWITCH_LESSONS, via window.UNIT_SWITCHES) ends its Takeaway with
    // a link to that switch on the Agent page, which lights its row. It's in the Takeaway, so the Read gives nothing away.
    // The Model switch has no picker (web/switches.js): it names the model, and models are compared with the evals.
    const swLine = (s) => { const w = (window.UNIT_SWITCHES || {})[s.id];
      return w ? `<p class="du-sw">${window.icon("agent")}<span><b>On the Agent page:</b> the <a href="/agent#sw-${esc(w.key)}">${esc(w.name)} switch</a>
        ${w.key === "model" ? "names the model that answers the real agent. It has no picker: you compare models with the evals, as the Run above did."
          : "does this to the real agent. Change it, ask the same thing on the test bench, and compare."}</span></p>` : ""; };
    // Focus mode, on a phone: a lesson you open for the first time shows one block at a time. Continue at the bottom
    // shows the next one (Read → Try it → Takeaway → Quick check), so there's one thing to do on the screen, not a long
    // page. A lesson you've seen before, or a wider screen, shows all of it at once.
    let shown = Infinity;  // how many of this lesson's blocks are on screen
    const blocks = () => [...root.querySelectorAll(".du-card [data-blk]")];
    const folded = () => shown < blocks().length;
    function fold() { blocks().forEach((el, i) => el.classList.toggle("du-later", i >= shown)); }
    // A wider screen shows the whole lesson at once, so the Takeaway, which says what the Try it shows, waits closed
    // under it the first time you open the lesson: "It opens once you've run the Try it", with Show it now. Touching
    // a Try it (tryTouched), answering the quick check or Show it now opens it, and a lesson you've seen opens with it
    // open. A lesson with no Try it has nothing to wait for.
    function shut() {
      const note = root.querySelector(".du-card .du-note");
      if (!note || !root.querySelector(".du-card .du-try")) return;
      note.classList.add("du-shut");
      note.tabIndex = -1;
      note.insertAdjacentHTML("beforeend", `<p class="du-shut-bar"><span>It opens once you've run the Try it.</span><button type="button" class="du-unshut" data-unshut>Show it now</button></p>`);
    }
    function unshut(focus) {
      const note = root.querySelector(".du-card .du-note.du-shut");
      if (!note) return;
      note.classList.remove("du-shut");
      note.querySelector(".du-shut-bar")?.remove();
      if (focus) note.focus({ preventScroll: true });
    }
    function reveal() {
      const b = blocks();
      if (shown >= b.length) return;
      const el = b[shown++];
      el.classList.remove("du-later");
      el.classList.add("du-shown");
      foot();
      el.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
    }
    matchMedia(PHONE).addEventListener("change", (e) => { if (!e.matches && folded()) { shown = Infinity; fold(); foot(); } });
    const stepDone = (i) => L.steps[i].check ? ans[keyOf(i)] !== undefined : seen.has(keyOf(i));
    const pills = () => `${pillList()}
        <button type="button" class="du-scroll l" data-scroll="-1" aria-label="Earlier lessons" hidden>‹</button><button type="button" class="du-scroll r" data-scroll="1" aria-label="More lessons" hidden>›</button>`;
    // On a phone the row of pills gives way to a thin bar, one piece per lesson and one for the final check.
    const bar = () => `<div class="du-prog" aria-hidden="true">${L.steps.map((_, i) => `<i class="${i === at && kind(at) === "step" ? "on" : stepDone(i) ? "done" : ""}"></i>`).join("")}
        <i class="quiz ${kind(at) === "quiz" || kind(at) === "end" ? "on" : quizDone() === Q ? "done" : ""}"></i></div>`;
    const pillList = () => `<ol class="du-steps"><li class="intro ${at < 0 ? "on" : ""}"><button type="button" data-at="-1" title="What's in this unit, and how Kai can help" ${at < 0 ? 'aria-current="step"' : ""}>
          <span class="du-n">${window.icon("book")}</span><span class="du-pl">Intro</span></button></li>${L.steps.map((st, i) => {
        const on = i === at && kind(at) === "step", ok = stepDone(i);
        return `<li class="${on ? "on" : ok ? "done" : ""}"><button type="button" data-at="${i}" title="${esc(st.title)} · about ${time[i]} min${core.has(i) ? " · on the ★ core path" : ""}${ok ? " · done" : ""}" ${on ? 'aria-current="step"' : ""}>
          <span class="du-n">${ok && !on ? "✓" : i + 1}</span><span class="du-pl">${esc(bare(st.short || st.title))}<small>${core.has(i) ? '<b class="du-star" aria-label="core path">★</b> ' : ""}${time[i]} min</small></span></button></li>`; }).join("")}
        ${F ? `<li class="fix ${kind(at) === "fix" ? "on" : fixed() === F ? "done" : ""}"><button type="button" data-fixes ${kind(at) === "fix" ? 'aria-current="step"' : ""} title="Quick checks you got wrong, once more">
          <span class="du-n">${kind(at) !== "fix" && fixed() === F ? "✓" : window.icon("retry")}</span><span class="du-pl">Fix mistakes<small>${fixed()}/${F}</small></span></button></li>` : ""}
        <li class="quiz ${kind(at) === "quiz" ? "on" : quizDone() === Q ? "done" : ""}"><button type="button" data-final ${kind(at) === "quiz" ? 'aria-current="step"' : ""} title="Quiz · about ${quizMins} min${quizDone() === Q ? " · done" : ""}">
          <span class="du-n">${kind(at) !== "quiz" && quizDone() === Q ? "✓" : window.icon("flag")}</span><span class="du-pl">Quiz<small>${quizMins} min · ${quizDone()}/${Q}</small></span></button></li></ol>`;

    // When the pills don't fit, the row scrolls sideways. ‹ and › show there's more, on the side where there is.
    function edges() {
      const bar = root.querySelector(".du-steps"), [l, r] = root.querySelectorAll(".du-scroll");
      if (!bar || !l) return;
      l.hidden = bar.scrollLeft < 4;
      r.hidden = bar.scrollLeft + bar.clientWidth > bar.scrollWidth - 4;
      bar.classList.toggle("at-start", l.hidden); bar.classList.toggle("at-end", r.hidden);  // the pills fade only where an arrow is (style.css)
    }
    addEventListener("resize", edges);
    // The row stays where you left it (it's drawn again on every move). Only a current pill that is cut off scrolls,
    // and only as far as it takes to show it whole, clear of the ‹ › arrows. The end screen has no pill of its own: it
    // shows the Final check's, so the row ends where the unit does. The page itself never moves.
    function inView(keep) {
      const bar = root.querySelector(".du-steps"), cur = bar?.querySelector(".on") || (kind(at) === "end" ? bar?.querySelector("li.quiz") : null);
      if (!bar) return;
      if (keep) bar.scrollLeft = keep;
      if (cur && bar.scrollWidth > bar.clientWidth) {
        const arrow = parseFloat(getComputedStyle(root.querySelector(".du-scroll")).width) || 48;  // 34px on a laptop, 64 on a phone
        const b = bar.getBoundingClientRect(), c = cur.getBoundingClientRect(), pad = arrow + 6;
        if (c.left < b.left + pad) bar.scrollLeft -= b.left + pad - c.left;
        else if (c.right > b.right - pad) bar.scrollLeft += c.right - (b.right - pad);
      }
      bar.addEventListener("scroll", edges, { passive: true });
      edges();
    }

    // On a phone the bar at the bottom only stays on screen once the quick check is in view (and after you answer).
    // Before that it waits at the end of the lesson, so it doesn't cover the screen while you read. (style.css: .near)
    let near = false, watch = null, fixNear = false, watchFix = null;
    document.addEventListener("du:task", () => foot());  // a task done, or its fix: the bar's pointer moves on
    function watchCheck() {
      watch?.disconnect(); watchFix?.disconnect();
      near = false; fixNear = false;
      // The fix's Try it (task.then): once it's well on screen the bar says what to do there, not that it's below.
      const fx = kind(at) === "step" && L.steps[at].task?.then ? root.querySelector(".du-try[data-waits]") : null;
      if (fx && window.IntersectionObserver) {
        watchFix = new IntersectionObserver(([e]) => {
          const was = fixNear;
          fixNear = e.isIntersecting || e.boundingClientRect.top < 0;
          if (fixNear !== was) foot();
        }, { rootMargin: "0px 0px -40% 0px" });  // in the top 60% of the screen, not just peeking over the bar
        watchFix.observe(fx);
      }
      const c = root.querySelector("#du-check");
      if (!c || !window.IntersectionObserver) return;
      near = c.getBoundingClientRect().top < innerHeight;  // already on screen: no "Go to the check" first
      watch = new IntersectionObserver(([e]) => {
        const was = near;
        near = e.isIntersecting || e.boundingClientRect.top < 0;  // on screen, or scrolled past
        root.querySelector("#du-foot")?.classList.toggle("near", near);
        if (near !== was && pick === null && ans[keyOf(at)] === undefined) foot();  // "Go to the check ↓" becomes "Pick an answer."
      });
      watch.observe(c);
    }

    // Continue past a Try it you haven't touched, in a lesson you're opening for the first time: the bar asks once,
    // "Skip the Try it?", with Skip anyway and a way back to it. A tap, a key or typing in it counts as trying it;
    // scrolling past it doesn't (a drag fires no click).
    let fresh = false, nudged = false, after = null, target = null;
    root.addEventListener("click", tryTouched, true);
    root.addEventListener("keydown", tryTouched);
    root.addEventListener("input", tryTouched);
    function tryTouched(e) {
      const t = e.target.closest?.(".du-try");
      if (!t || e.target.closest?.("[data-unwait]")) return;  // opening a waiting Try it isn't running it
      t.dataset.tried = ""; lastTouch = Date.now(); presses++;
      unshut();
      // What this click or key draws straight away (a pick's ✓ line, a redrawn list) is beside what you touched:
      // the page stays still. Only what comes in later, like a model's answer, is followed (below). And when what's
      // above it changes height (New chat clears the chat over its button), the page moves with it, so what you
      // pressed stays under your finger. A Try it that draws itself again (Loop's Next →) has a new button with the
      // same words: that one is kept where yours was.
      const el = e.target.closest("button, input, textarea, select, a, label") || e.target, was = el.getBoundingClientRect().top;
      pressed = el; pressedIn = t; own = true; pressedAt = [twins(el).indexOf(el), twins(el).length];
      // On a phone a lesson is often only a little taller than the screen: a shorter card in place of a taller one
      // would shorten the page, the browser would pull the scroll back, and what you pressed would drop under your
      // finger with no room left to move the page back (UAT row 216). So the page keeps the height it had until the
      // next lesson draws.
      hold();
      setTimeout(() => {
        own = false;
        if (pressed !== el) return;
        pressed = still();
        if (!pressed?.offsetParent) return;
        const moved = pressed.getBoundingClientRect().top - was;
        if (Math.abs(moved) > 2) scrollBy(0, moved);
      });
    }
    // A quick check's pick or Check redraws the bar under it, often shorter: they hold the height too (UAT row 210).
    function hold() { root.style.minHeight = `${Math.max(root.offsetHeight, parseFloat(root.style.minHeight) || 0)}px`; }
    // What you pressed, or, if its Try it drew itself again (now or when an answer came in), the new button there with
    // the same words: the one in the same place among them, when there are as many as before (a sorter redraws every
    // card, each with its own "Give it").
    const twins = (b) => [...pressedIn.querySelectorAll(b.tagName)].filter((x) => x.textContent === b.textContent);
    function still() {
      if (!pressed || pressed.isConnected) return pressed;
      const same = twins(pressed);
      return same.length === 1 ? same[0] : same.length === pressedAt[1] ? same[pressedAt[0]] : null;
    }
    function nudge(then, lastOnly) {
      const s = kind(at) === "step" ? L.steps[at] : null;
      if (!s || !fresh || nudged || (s.task && taskState(L, s).done)) return false;
      const tries = lastOnly ? [blocks()[shown - 1]].filter((el) => el?.classList.contains("du-try")) : [...root.querySelectorAll(".du-card .du-try")];
      target = tries.find((t) => t.dataset.tried === undefined);
      if (!target) return false;
      nudged = true;
      after = then;
      const el = root.querySelector("#du-foot");
      el.classList.remove("ok", "bad", "just");
      el.classList.add("nudge");
      el.innerHTML = `<span class="du-hint"><b>Skip the Try it?</b> Trying it is what makes the idea stick.</span>
        <span class="du-nudge"><button type="button" class="du-go ghost" data-skip>Skip anyway</button><button type="button" class="du-go" data-tryit>Try it</button></span>`;
      el.querySelector("[data-tryit]").focus({ preventScroll: true });
      return true;
    }
    // A Try it's answer arrives while you look at it: when what it adds lands under the bar at the bottom, the page
    // moves up just enough to show it, but never so far that the start of what came in, or what you pressed, goes off
    // the top: search results show from the first one, under the search. Only after you've touched that Try it, and
    // never for what your own click draws at once: a pick that redraws its list would otherwise jump the page to the
    // list's last line (UAT row 210).
    // A bold A or B anywhere in a lesson (a task line, a Read, a comparison's summary) names one of two sides: it becomes
    // the teal A or violet B chip that side is headed with, kept on one line with the word after it, so a chip never ends
    // a line alone (UAT row 299). The nodes it adds are its own, so the follow below doesn't scroll to them.
    const mine = new WeakSet();
    new MutationObserver(() => {
      for (const b of root.querySelectorAll("b")) {
        const k = b.textContent;
        if ((k !== "A" && k !== "B") || b.children.length) continue;
        const wrap = document.createElement("span"), chip = document.createElement("span"), t = b.nextSibling;
        wrap.className = "du-ab"; chip.className = k === "B" ? "ab ab-b" : "ab"; chip.textContent = k; wrap.append(chip);
        const glue = t?.nodeType === 3 ? t.data.match(/^\S*(?:\s+\S+)?/)[0] : "";
        if (glue) wrap.append(glue);
        mine.add(wrap); b.replaceWith(wrap);
        if (glue) { const rest = document.createTextNode(t.data.slice(glue.length)); mine.add(rest); t.replaceWith(rest); }
      }
    }).observe(root, { childList: true, subtree: true });
    let lastTouch = 0, follow = 0, own = false, pressed = null, pressedIn = null, pressedAt = [];
    // Only what your latest press asked for is followed. A press that fetched nothing (a tab, a pick) keeps the page
    // still even while an older fetch (the lesson's own load, a press before) lands: followed, that late content
    // scrolled a laptop's page 250px under a press that drew nothing new (UAT row 210). A fetch counts as the press's
    // when it starts within 1.5s of it; when one from before lands, the next 1.5s (its JSON, its drawing) are its.
    let presses = 0, asked = -1, staleUntil = 0;
    if (!window.__duFetch) {
      const f0 = (window.__duFetch = window.fetch);
      window.fetch = function (...a) {
        const p = presses, ours = Date.now() - lastTouch < 1500;
        if (ours) asked = p;
        const r = f0.apply(this, a), done = () => { if (!ours || p !== presses) staleUntil = Date.now() + 1500; };
        r.then(done, done);
        return r;
      };
    }
    new MutationObserver((all) => {
      if (own || Date.now() - lastTouch > 30000) return;
      if (asked !== presses && Date.now() < staleUntil) return;
      // What came in last and shows (not a closed "behind the scenes" box), inside a Try it you've touched. Code isn't
      // news: a frame after your click, code.js turns a redrawn card's <code> back into its chip, and splits the words
      // of the code you read into no-wrap spans. Followed, the chips scrolled a laptop's page 108 to 218px down to a
      // lower card, and the spans a phone's 128 to 224px, past a Least access pick (UAT row 210).
      const els = all.flatMap((m) => m.type === "characterData" ? (tidied.has(m.target) ? [] : [m.target.parentElement]) : [...m.addedNodes].filter((x) => !mine.has(x) && !tidied.has(x)).map((x) => x.nodeType === 1 ? x : x.parentElement));
      const node = els.reverse().find((x) => x?.isConnected && x.offsetParent && !x.closest(".cp-chip, code") && x.closest(".du-try[data-tried]"));
      if (!node) return;
      cancelAnimationFrame(follow);
      follow = requestAnimationFrame(() => {
        const bar = root.querySelector("#du-foot");
        if (!bar || bar.hidden) return;
        const b = bar.getBoundingClientRect(), r = node.getBoundingClientRect(), under = r.bottom - Math.min(b.top, innerHeight) + 12;
        pressed = still();  // Connect's tools/call redraws its box, button and all, when the result comes in
        const keep = pressed?.offsetParent ? pressed.getBoundingClientRect().top - 72 : Infinity;
        const by = Math.min(under, r.top - 72, keep);
        if (by > 0) scrollBy(0, by);
      });
    }).observe(root, { childList: true, subtree: true, characterData: true });

    // The Intro: the unit at a glance, before Lesson 1, and not a menu. The title, the lead and the time; what you'll
    // be able to do; the lines of Penny's spec it builds; and questions to ask Kai. No lesson chips or Start buttons:
    // the pills on top are the lessons, and the foot starts the next one (then the final check, then the next unit).
    // How a lesson works is on the landing page, once for the whole course.
    const introHtml = () => {
      const g = L.guide, mins = left();
      // The ★ core path as one amber pill beside the unit's time: the whole unit, or which lessons.
      const corePill = () => !core.size ? "" : `<a class="du-core" href="/glossary#core-path" title="${coreOf === "all"
        ? "This whole unit is on the core path: the course's big ideas in about 2 hours"
        : "Short on time? The core path takes the starred lessons here, then moves on"}"><b>★</b> Core path${coreOf === "all" ? ""
        : `: ${core.size === 1 ? `Lesson ${[...core][0] + 1}` : `${core.size} lessons`}`}</a>`;
      return `<h1 class="du-title">${esc(L.title)}</h1>${L.pov ? `<div class="ls-scene">${tag(window.icon("eye"), '<abbr title="Point of view">POV</abbr>')}<p>${linked(L.pov, L.n)}</p></div>` : ""}
        <p class="du-facts"><span${mins > 0 && mins < total ? ' class="left"' : ""}>${window.icon("clock")} ${mins > 0 && mins < total ? `${mins} min left` : `${total} min`}</span><span>${S} lessons</span>${L.needs ? `<span class="du-needs">${esc(L.needs)}</span>` : ""}${corePill()}</p>
        ${L.map ? mapHtml() : L.can?.length ? `<section class="du-intro">${tag(window.icon("cap"), "Goal")}<ul class="du-goals">${L.can.map((c) => `<li>${linked(c, L.n)}</li>`).join("")}</ul></section>` : ""}
        ${specLine()}
        ${g?.asks?.length ? `<aside class="du-kai">${window.face ? window.face("Kai", { size: "sm" }) : ""}<div><h2>Ask Kai about this unit</h2>
          <div class="du-asks">${g.asks.map((q) => `<button type="button" data-kai="${esc(q)}">${esc(q)}</button>`).join("")}<button type="button" class="other" data-kai>Ask something else</button></div></div></aside>` : ""}`;
    };

    // The unit's concept map, in place of the Goal when the unit has one (L.map, COURSE_SOP B9): its terms as boxes,
    // the verbs that join them as arrows, and each box opens the lesson that teaches it (a button, like the pills) or
    // the other unit it comes from (a link). No lesson numbers: a done lesson's box has a ✓ on its corner, and a term from
    // another unit carries its unit's number in front of its name. A box shows its name only: what it is goes in the line
    // under the map when you point at it (trace(), below). Two layouts, one per screen:
    // the boxes are HTML over an SVG of the arrows, both placed in the layout's viewBox, so they scale together. A lane
    // (M.lanes) is a tinted frame behind a few boxes with its name on top, to set two ways apart: keywords vs vectors.
    const mapHtml = () => {
      const M = L.map, nodes = M.nodes;
      const box = (dev) => {
        const D = M[dev], [W, H] = D.size, B = D.box;
        const mid = (k) => [B[k][0] + B[k][2] / 2, B[k][1] + B[k][3] / 2];
        const out = (k, [tx, ty]) => {  // where the line from k's middle toward (tx, ty) leaves k's box
          const [, , w, h] = B[k], [cx, cy] = mid(k), dx = tx - cx, dy = ty - cy;
          const s = Math.min(dx ? w / 2 / Math.abs(dx) : Infinity, dy ? h / 2 / Math.abs(dy) : Infinity);
          return [cx + dx * s, cy + dy * s];
        };
        const edge = ([a, b, say, via = []]) => {
          const pts = [out(a, via[0] || mid(b)), ...via, out(b, via.at(-1) || mid(a))];
          const [px, py] = pts.at(-2), [ex, ey] = pts.at(-1), n = Math.hypot(ex - px, ey - py) || 1;
          pts[pts.length - 1] = [ex - (ex - px) / n * 3, ey - (ey - py) / n * 3];  // stop short, so the arrowhead's tip meets the edge
          const [mx, my] = via.length ? via[0].map((v, i) => (v + pts[0][i]) / 2) : [(pts[0][0] + ex) / 2, (pts[0][1] + ey) / 2], lw = say.length * 6.4 + 12;
          return `<g class="mp-ed" data-a="${a}" data-b="${b}"><path d="M${pts.map((p) => p.map((v) => +v.toFixed(1)).join(",")).join(" L")}"/>${say ? `<g class="mp-say"><rect x="${(mx - lw / 2).toFixed(1)}" y="${(my - 9).toFixed(1)}" width="${lw.toFixed(1)}" height="18" rx="9"/><text x="${mx.toFixed(1)}" y="${(my + 4).toFixed(1)}">${esc(say)}</text></g>` : ""}</g>`;
        };
        const pc = (v, of) => `${+(v / of * 100).toFixed(3)}%`;
        // its name sits in the corner no arrow crosses: "top" or "bottom", and "end" for the right
        const lane = ([k, [x, y, w, h, at = "top"]]) => `<div class="mp-lane ${k} ${at}" style="left:${pc(x, W)};top:${pc(y, H)};width:${pc(w, W)};height:${pc(h, H)}"><b>${esc(M.lanes[k].t)}</b> <span>${esc(M.lanes[k].s)}</span></div>`;
        const node = (k) => {
          const c = nodes[k], [x, y, w, h] = B[k], i = c.at ? L.steps.findIndex((st) => st.id === c.at) : -1, ok = i >= 0 && stepDone(i);
          const pos = `left:${pc(x, W)};top:${pc(y, H)};width:${pc(w, W)};height:${pc(h, H)}`;
          const cls = `mp-n${c.kind ? ` ${c.kind}` : ""}${c.unit ? " away" : ""}${ok ? " done" : ""}`;
          const inner = (pill) => `<span class="mp-t">${pill ? `<i class="mp-pill">${pill}</i>` : ""}<b>${esc(c.t)}</b></span>${ok ? '<i class="mp-ok" aria-hidden="true">✓</i>' : ""}`;
          if (c.unit) {
            const [u, lesson] = c.unit, [file, name] = LESSONS[u];
            return `<a class="${cls}" style="${pos}" data-node="${k}" href="/learn/${file}${lesson ? `#${lesson}` : ""}" title="Unit ${u}: ${esc(name)}">${inner(`Unit ${u}`)}</a>`;
          }
          const st = L.steps[i];
          return `<button type="button" class="${cls}" style="${pos}" data-node="${k}" data-at="${i}" title="${esc(bare(st.short || st.title))}${ok ? " · done" : ""}">${inner("")}</button>`;
        };
        return `<div class="mp-box ${dev}" style="aspect-ratio:${W} / ${H};--w:${W}">${Object.entries(D.lanes || {}).map(lane).join("")}
          <svg viewBox="0 0 ${W} ${H}" aria-hidden="true"><defs><marker id="mp-ar-${dev}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z"/></marker><marker id="mp-arh-${dev}" class="hot" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z"/></marker></defs>
          <g class="mp-e" style="--mk:url(#mp-ar-${dev});--mkh:url(#mp-arh-${dev})">${D.edges.map(edge).join("")}</g></svg>${Object.keys(nodes).filter((k) => B[k]).map(node).join("")}</div>`;
      };
      return `<section class="du-intro du-map" aria-label="Map of this unit: each box opens the lesson that teaches it">${tag(window.icon("map"), "Map")}
        ${box("laptop")}${box("phone")}<p class="mp-def" aria-live="polite">${mapHint()}</p>${M.can ? `<div class="mp-can">${tag(window.icon("cap"), "Goal")}<p>${linked(esc(M.can), L.n)}</p></div>` : ""}</section>`;
    };

    // Trace a box on the map: pointing at it (or a keyboard's focus) lights it, its arrows and the boxes they join, fades
    // the rest, and puts what it is in the line under the map. A touch screen has no pointing, so there the first tap
    // traces and the second opens the box, and a tap off the boxes clears it.
    const touchUI = () => matchMedia("(hover: none)").matches;
    const mapHint = () => touchUI() ? "Tap a box to see what it is, and again to open it." : "Point at a box to see what it is.";
    let traced = null; let footSize = null;
    const trace = (n) => {
      const m = root.querySelector(".du-map"), k = n?.dataset.node || null;
      if (!m || k === traced) return;
      traced = k;
      m.querySelectorAll(".mp-box").forEach((bx) => {
        const near = new Set(k ? [k] : []);
        bx.classList.toggle("tracing", !!k);
        bx.querySelectorAll(".mp-ed").forEach((g) => {
          const on = !!k && (g.dataset.a === k || g.dataset.b === k);
          g.classList.toggle("hot", on);
          if (on) near.add(g.dataset.a).add(g.dataset.b);
        });
        bx.querySelectorAll(".mp-n").forEach((x) => { x.classList.toggle("hot", x.dataset.node === k); x.classList.toggle("near", near.has(x.dataset.node)); });
      });
      const c = k && L.map.nodes[k], s = c ? c.s.replace(/[^?.!]$/, "$&.") : "";
      m.querySelector(".mp-def").innerHTML = c ? `<b>${esc(c.t)}</b>: ${esc(s)}` : mapHint();
    };
    // into a box traces it; out of a box to anywhere but another box clears it, even off the page's main column
    root.addEventListener("mouseover", (e) => { const n = !touchUI() && e.target.closest?.(".du-map .mp-n"); if (n) trace(n); });
    root.addEventListener("mouseout", (e) => { if (!touchUI() && e.target.closest?.(".du-map .mp-n") && !e.relatedTarget?.closest?.(".du-map .mp-n")) trace(null); });
    root.addEventListener("focusin", (e) => { const n = e.target.closest?.(".du-map .mp-n"); if (n?.matches(":focus-visible")) trace(n); });
    root.addEventListener("focusout", (e) => { if (e.target.closest?.(".du-map .mp-n") && !e.relatedTarget?.closest?.(".du-map .mp-n")) trace(null); });
    root.addEventListener("click", (e) => {
      if (!touchUI() || !root.querySelector(".du-map")) return;
      const n = e.target.closest(".du-map .mp-n");
      if (n && n.dataset.node !== traced) { e.preventDefault(); e.stopPropagation(); trace(n); }
      else if (!n) trace(null);
    }, true);

    // "Builds from Penny's spec": one line naming the parts of the spec written in Unit 0 (web/learn/spec.js) that
    // this unit builds, and a link to the whole spec.
    const specLine = () => {
      const names = [...new Set((window.SPEC && L.n ? window.SPEC.forUnit(L.n) : []).map((l) => l.short))];
      if (!names.length) return "";
      const list = names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0];
      return `<p class="du-specline"><span aria-hidden="true">📄</span><span>Builds from Penny's spec: ${esc(list)}.
        <a class="du-specopen" href="/learn/plan#spec">Open the spec →</a></span></p>`;
    };

    function draw() {
      refresh();
      traced = null;  // a redrawn map starts with no box traced
      at = Math.min(at, last);
      const k = kind(at), s = k === "step" ? L.steps[at] : null, q = k !== "intro" && at < last ? checkOf(at) : null;
      current = { L, at, step: s };
      // Once a page load, each screen opened: the Intro is lesson 0 (web/telemetry.js, the hosted site only).
      const opened = `${k}:${k === "step" ? at : ""}`;
      if (window.track && !tracked.has(opened)) { tracked.add(opened); window.track("open", { u: L.id, l: k === "step" ? at + 1 : 0, d: k }); }
      fresh = !!s && !seen.has(keyOf(at)) && ans[keyOf(at)] === undefined;
      nudged = false;
      shown = fresh && matchMedia(PHONE).matches ? 1 : Infinity;  // focus mode
      if (s) { seen.add(keyOf(at)); save(); }
      const won = k === "end" && finish();
      remembered();
      pick = null;
      const label = k === "intro" ? "Intro" : k === "step" ? `Lesson ${at + 1} of ${S}`
        : k === "fix" ? `Fix it · ${at - S + 1} of ${F}` : k === "quiz" ? `Quiz · <span class="du-q">question </span>${at - S - F + 1} of ${Q}` : "The end";
      // The phone's label has room for one thing: in the final check that's the count (the card says "Quiz").
      const pickLabel = k === "quiz" ? `Question ${at - S - F + 1} of ${Q}` : label;
      const keep = root.querySelector(".du-steps")?.scrollLeft;
      const run = dayRun();  // the same number the hello said
      root.style.minHeight = "";  // a press in the last lesson held its height (tryTouched)
      root.innerHTML = `<header class="du-top${Date.now() < hello.until ? " hello" : ""}">
          <a class="du-x" href="/units" aria-label="Roadmap" title="Roadmap">✕</a>
          <button type="button" class="du-back" data-go="-1" ${at < 0 ? "disabled" : ""} aria-label="Back">←</button>
          <p class="du-kicker">Unit ${L.n} · ${esc(L.name || L.title)}${done() ? ' · <span class="ls-done">✓ done</span>' : ""}</p>
          <span class="du-where"><span class="du-unitn">Unit ${L.n}${done() ? " ✓" : ""} · </span>${label}</span>
          <button type="button" class="du-where du-pick" data-sheet aria-haspopup="dialog" aria-expanded="false" title="All the lessons in this unit"><span><span class="du-pick-u">Unit ${L.n}${done() ? " ✓" : ""} · </span>${pickLabel}</span><i aria-hidden="true">▾</i></button>
          ${Date.now() < hello.until ? `<span class="du-hello" role="status">${hello.html}</span>` : ""}
          <span class="du-xp" id="du-xp" title="Your XP${run > 1 ? ` · ${run} days in a row` : ""}">${run > 1 ? `<span class="du-run">${window.icon("fire")}${run}<span class="sr"> days in a row</span></span>` : ""}${window.icon("bolt")}<span class="du-xpn">${window.XP.total()}</span><span class="sr"> XP</span></span>
          ${document.getElementById("kai-open") ? `<button type="button" class="du-coach" data-kai-open aria-label="Ask Kai, your coach" title="Ask Kai, your coach">${window.face ? window.face("Kai", { size: "sm" }) : "K"}</button>` : ""}
          <button type="button" class="du-mute${muted() ? "" : " on"}" data-mute aria-label="Sound effects" aria-pressed="${!muted()}" title="${muted() ? "Sound is off. Click to turn it on" : "Sound is on"}">${window.icon("sound")}</button></header>
        <nav class="du-stepbar" aria-label="Lessons in this unit">${pills()}</nav>${bar()}${back}
        <article class="du-card ${s ? "" : k === "intro" ? "du-introcard" : "du-quizcard"}">
          ${k === "intro" ? introHtml() : ""}
          ${s ? stepHtml(s) : ""}
          ${k === "fix" ? `<p class="du-fixnote">${window.icon("retry")} <b>Fix it</b> · from lesson ${stepOf(at) + 1}, <button type="button" class="ls-link du-linkbtn" data-at="${stepOf(at)}">${esc(bare(L.steps[stepOf(at)].title))}</button>. You got this one wrong. Have another go: the options are in a new order.</p>` : ""}
          ${q ? `<section class="du-check" id="du-check"${k === "step" ? ' data-blk="Quick check"' : ""}>${checkHtml(q, k)}</section>` : ""}
          ${k === "end" ? endHtml() : ""}</article>
        <footer class="du-foot" id="du-foot"></footer>
        <div class="du-shade" data-sheet-x hidden></div><section class="du-sheet" id="du-sheet" role="dialog" aria-label="Lessons in this unit" hidden></section>`;
      back = "";  // your next lesson goes on without it
      inView(keep);
      // the map's line sticks above the sticky footer, whose height changes with its words (style.css .mp-def); each draw makes a new footer
      footSize?.disconnect();
      const fbar = root.querySelector("#du-foot");
      footSize = new ResizeObserver(() => root.style.setProperty("--du-foot-h", `${fbar.hidden ? 0 : fbar.offsetHeight}px`)); footSize.observe(fbar);
      fold();
      if (s && fresh && shown === Infinity && !(s.task && taskState(L, s).done)) shut();
      if (s) { s.mount?.(root.querySelector(".ls-step")); if (s.task) drawTask(L, s); }
      if (k === "end" && L.output) L.output.mount?.(root.querySelector(".du-output"));
      const fb = s?.builders && root.querySelector(".ls-build");
      if (fb) fb.addEventListener("toggle", () => { if (fb.open && !fb.dataset.ready) {
        fb.dataset.ready = "1"; s.builders.open?.(fb); fb.querySelectorAll(".ch-box").forEach(wireChallenge); } });
      if (won && !window.XP.has(`${L.id}:done`)) {  // the bonus, once: it flies from the trophy, with confetti
        const trophy = root.querySelector(".du-trophy"), got = award(`${L.id}:done`, POINTS.done, trophy);
        const tile = root.querySelector("#du-mine");
        if (tile) window.XP.count(tile.querySelector(".du-xpn") || tile, window.XP.total(`${L.id}:`));
        const lvl = root.querySelector(".du-lvl");
        if (lvl) lvl.innerHTML = levelHtml(window.XP.level());
        if (got) requestAnimationFrame(() => { burst(trophy, 36); sound("win"); });
      }
      if (won && quizGot() === Q) window.XP.rainOnce?.(`perfect.${L.id}`);  // a perfect final check: the shower, the first time
      if (q && ans[keyOf(at)] !== undefined) markCheck();
      if (s && root.querySelector(".du-work")) checkWork();
      watchCheck();
      foot();
    }

    // An option's outer span is a grid, so its "why" goes under it once you answer. Its words get their own span: on
    // their own, a badge in them (the <b>B</b> in "the label in B") would be a grid row of its own.
    // A fix shows its options moved along one place, so it isn't the same picture as the first time.
    const order = (q) => shuffled(q, kind(at) === "fix" ? 1 : 0);
    // data-a is the option's place in the lesson file; the letter on the key is where it shows up after the shuffle.
    const checkHtml = (q, k) => `<p class="du-q">${tag("?", k === "step" ? "Quick check" : k === "fix" ? "Fix it" : "Quiz", `+${k === "fix" ? POINTS.fix : POINTS.check} XP`)}${q.q}</p>
      <div class="du-opts">${order(q).map((j, n) => `<button type="button" data-a="${j}"><kbd>${"ABCD"[n]}</kbd><span><span>${q.options[j]}</span></span></button>`).join("")}</div>`;

    // Keep playing: a lesson's free tool, once its check is answered. The whole card is the link, with the tile and the
    // name the tool has in the Tools menu (tests/test_free_tools.py keeps the names the same as workshop/free_tools.py).
    const PLAY = { rag: "RAG simulator", trace: "Trace simulator", redteam: "Red-team simulator", decide: "Decision model simulator",
      roi: "ROI calculator", detective: "Trace Detective", chef: "Context Chef" };
    const playHtml = (p) => `<section class="du-play">${tag(window.icon("play"), "Keep playing", "optional")}
      <a class="du-play-go" href="/tools/${p.tool}"><img src="/static/art/tools-${p.tool}-thumb.webp" alt="" width="48" height="48"><span><b>${PLAY[p.tool]}</b>${esc(p.do)}</span><i aria-hidden="true">→</i></a></section>`;

    function markCheck() {
      const q = checkOf(at), j = ans[keyOf(at)];
      root.querySelectorAll("#du-check [data-a]").forEach((b) => {
        const a = +b.dataset.a;
        b.disabled = true;
        b.classList.remove("sel");
        b.classList.toggle("right", a === q.answer);
        b.classList.toggle("wrong", a === j && j !== q.answer);
        b.classList.toggle("just", just && a === j);  // the one you picked: a small pop, or a shake
        b.classList.toggle("reveal", just && j !== q.answer && a === q.answer);  // wrong: the right one pulses
        // Answered: every option says why, under its words. The right one, why it's right (the why); each wrong
        // one, why it's tempting and why it's wrong (its miss). Yours is marked, so you see your own mistake first.
        const why = a === q.answer ? q.why : q.miss?.[a], words = b.querySelector("span");
        if (why && words && !b.querySelector(".du-why, .du-miss")) words.insertAdjacentHTML("beforeend",
          `<small class="${a === q.answer ? "du-why" : "du-miss"}">${a === j ? `<em>${a === q.answer ? "Your answer, and right." : "Your answer."}</em> ` : ""}${a === q.answer ? "✓ " : "✗ "}${linked(why, L.n)}</small>`);
      });
      const play = kind(at) === "step" && L.steps[at].play;
      if (play && !root.querySelector(".du-play")) root.querySelector("#du-check").insertAdjacentHTML("afterend", playHtml(play));
    }

    // Every check you've answered in this unit, in order: the lessons' quick checks, then the final check.
    // first: your first pick; now: your pick after the fix (a quick check you got wrong gets a second go).
    function answered() {
      const rows = [];
      L.steps.forEach((st, i) => {
        const first = ans[`s:${sid(i)}`];
        if (!st.check || first === undefined) return;
        rows.push({ q: st.check, first, now: first === st.check.answer ? first : ans[`f:${sid(i)}`], where: `Lesson ${i + 1} · ${bare(st.short || st.title)}`, at: i, hash: st.id || i + 1 });
      });
      L.quiz.forEach((q, j) => { if (ans[`q${j}`] !== undefined) rows.push({ q, first: ans[`q${j}`], now: ans[`q${j}`], where: `Quiz · question ${j + 1}`, at: -1, hash: "" }); });
      return rows;
    }
    // Your mistakes, for the list on Learn (web/units.html): every check whose first pick was wrong, and
    // whether the fix got it. The words are the lesson file's own, so Learn can show them without this page.
    function saveWrong() {
      const items = answered().filter((r) => r.first !== r.q.answer).map((r) => ({ where: r.where, hash: r.hash, q: r.q.q,
        picked: r.q.options[r.first], miss: r.q.miss?.[r.first] || "", answer: r.q.options[r.q.answer], why: r.q.why || "", fixed: r.now === r.q.answer }));
      try { localStorage.setItem(`learn.wrong.${L.id}`, JSON.stringify({ n: L.n, name: L.name || L.title, href: location.pathname, items })); } catch {}
    }
    // The end screen's "Your answers": a row of dots for the lessons' quick checks and one for the final check's
    // questions, each with its count, so the two scores are one picture (green: right first time, amber: right on the second go, red: still wrong). It starts
    // folded, so the score and Next stay together at the top; See each opens every check, your pick, the answer and why.
    function reviewHtml() {
      const rows = answered();
      if (!rows.length) return "";
      const kind = (r) => r.first === r.q.answer ? "y" : r.now === r.q.answer ? "fixed" : "n";
      const said = { y: "right first time", fixed: "right on the second go", n: "still wrong" };
      const les = rows.filter((r) => r.at >= 0), fin = rows.filter((r) => r.at < 0);
      const dots = (list) => list.map((r) => `<i class="${kind(r)}" title="${esc(r.where)}: ${said[kind(r)]}">${kind(r) === "n" ? "✗" : "✓"}</i>`).join("");
      const seen = new Set(rows.map(kind));
      const key = ["Green: right first time", seen.has("fixed") && "amber: right on the second go", seen.has("n") && "red: still wrong"].filter(Boolean);
      // A row each for the lessons' checks and the final check: its name, its dots, and how many were right first time
      const row = (name, list) => !list.length ? "" : `<span class="du-ar"><span class="du-al">${name}</span><span class="du-adots" role="img"
        aria-label="${name}: ${list.length} checks, ${list.filter((r) => kind(r) === "y").length} right first time">${dots(list)}</span><b>${list.filter((r) => kind(r) === "y").length} of ${list.length}</b></span>`;
      return `<details class="du-answers"><summary>${tag("?", "Your answers")}
        <span class="du-arows">${row("Lessons", les)}${row("Quiz", fin)}</span>
        <span class="du-arow"><small>${key.join(" · ")}</small><span class="du-see"><span>See each ▾</span><span>Hide ▴</span></span></span></summary>
        <ol>${rows.map((r) => {
          const ok = r.first === r.q.answer, fixed = !ok && r.now === r.q.answer;
          return `<li class="${ok ? "y" : fixed ? "fixed" : "n"}"><small>${esc(r.where)}${fixed ? " · fixed on the second go" : ""}</small>
            <p class="du-rq">${r.q.q}</p>
            <p class="du-ra ${ok ? "y" : "n"}">${ok ? "✓" : "✗"} You picked: <b>${r.q.options[r.first]}</b>${!ok && r.q.miss?.[r.first] ? `<br><span>${linked(r.q.miss[r.first], L.n)}</span>` : ""}</p>
            ${ok ? "" : `<p class="du-ra y">✓ The answer: <b>${r.q.options[r.q.answer]}</b></p>`}
            <p class="du-rwhy">${linked(r.q.why, L.n)}</p>
            ${!ok && r.at >= 0 ? `<button type="button" class="ls-link du-linkbtn" data-at="${r.at}">Read the lesson again</button>` : ""}
            ${!ok && r.at < 0 && lessonFor(r.q) >= 0 ? `<button type="button" class="ls-link du-linkbtn" data-at="${lessonFor(r.q)}">Read ${esc(bare(L.steps[lessonFor(r.q)].short || L.steps[lessonFor(r.q)].title))} again</button>` : ""}</li>`;
        }).join("")}</ol></details>`;
    }

    // Where "Continue" goes: the next screen. From the last step, past the fixes you've done and the questions you've answered.
    const next = () => {
      if (at < S - 1) return at + 1;
      if (at >= S + F) return Math.min(at + 1, last);  // the final check: question by question
      const i = open(at + 1, last);  // the last step, or a fix: the next fix or question you haven't answered
      return i < 0 ? last : i;
    };
    const nextLabel = () => {
      const i = next(), todo = fixes.filter((_, n) => ans[keyOf(S + n)] === undefined).length;
      if (at === S - 1 && todo) return `Fix ${todo} mistake${todo > 1 ? "s" : ""} first`;
      if (i === last) return "See how you did";
      if (at < S + F && kind(i) === "quiz") return "Start the quiz";
      return "Continue";
    };

    // Under the why, quietly: how many lessons are done and the minutes after this one, so stopping here feels safe.
    const savedLine = () => {
      const n = L.steps.filter((_, i) => stepDone(i)).length, m = left() - (kind(at) === "step" && !stepDone(at) ? time[at] : 0);
      return `<small class="du-saved">${n} of ${S} done${m > 0 ? ` · ${m} min left` : ""}</small>`;
    };
    // The ★ core path's way on, from a starred lesson whose next one isn't starred: the next starred lesson here, or
    // the next unit on the path (from the sidebar's data-core). A link under the why; Continue stays the main button.
    const coreNext = () => {
      if (kind(at) !== "step" || !core.has(at) || coreOf === "all") return "";
      const later = [...core].filter((i) => i > at).sort((a, b) => a - b)[0];
      if (later === at + 1) return "";
      const say = (t) => `<span class="du-star" aria-hidden="true">★</span> Core path: ${t} →`;
      if (later !== undefined) return `<button type="button" class="du-corenext" data-at="${later}">${say(`skip to Lesson ${later + 1}`)}</button>`;
      const links = [...document.querySelectorAll(".side [data-lesson]")], me = links.findIndex((a) => a.dataset.lesson === L.id);
      const nx = links.slice(me + 1).find((a) => a.dataset.core);
      if (!nx) return "";
      const c = nx.dataset.core, name = [...nx.childNodes].filter((x) => x.nodeType === 3).map((x) => x.textContent).join("").trim();
      return `<a class="du-corenext" href="${nx.getAttribute("href")}${c === "all" ? "" : `#${c.split(" ")[0]}`}">${say(`next is Unit ${esc(nx.querySelector(".side-n")?.textContent || "")} · ${esc(name)}`)}</a>`;
    };

    const introFoot = () => {
      const i = L.steps.findIndex((_, k) => !stepDone(k));
      const hint = (what, more = "") => `<span class="du-hint">Next: <b>${what}</b>${more}</span>`;
      if (i >= 0) return `${hint(esc(bare(L.steps[i].short || L.steps[i].title)), ` · ${time[i]}&nbsp;min`)}<button type="button" class="du-go" data-at="${i}">Start lesson ${i + 1}</button>`;
      if (!done() || !L.next) return `${hint("Quiz", ` · ${quizMins}&nbsp;min`)}<button type="button" class="du-go" data-final>Take the quiz</button>`;
      return `${hint(esc(L.next.label))}<a class="du-go" href="${esc(L.next.href)}">Next unit →</a>`;
    };

    // The bottom bar: Continue; or Check (once you've picked); then green or red, with why.
    function foot() {
      const el = root.querySelector("#du-foot"), q = at >= 0 && at < last ? checkOf(at) : null;
      el.className = near ? "du-foot near" : "du-foot";
      if (at >= last) { el.hidden = true; return; }
      // On the intro the bar stays at the bottom of the screen, as in a lesson, so the way on is in view from the top.
      // It points where you are: the first lesson you haven't done, then the final check, then the next unit.
      if (at < 0) { el.classList.add("intro"); el.innerHTML = introFoot(); return; }
      // On a phone ✕ on top leaves the unit, so back a lesson is a small ‹ here (style.css hides it on a wide screen).
      const prev = `<button type="button" class="du-prev" data-go="-1" aria-label="Back a lesson" title="Back a lesson">‹</button>`;
      const b = blocks();
      if (shown < b.length) {  // focus mode: Continue shows the next block
        el.className = "du-foot focus";
        el.innerHTML = `${prev}<span class="du-hint"><span class="du-dots" aria-hidden="true">${b.map((_, i) => `<i class="${i < shown ? "on" : ""}"></i>`).join("")}</span>
          Next: <b>${b[shown].dataset.blk === b[shown - 1]?.dataset.blk ? `one more ${esc(b[shown].dataset.blk)}` : esc(b[shown].dataset.blk)}</b></span><button type="button" class="du-go" data-reveal>Continue</button>`;
        return;
      }
      const cont = `<button type="button" class="du-go" data-next>${nextLabel()}</button>`;
      if (!q) { el.innerHTML = `${prev}<span class="du-hint">${at < S ? "Try it out, then carry on." : ""}${coreNext() ? `<br>${coreNext()}` : ""}</span>${cont}`; return; }
      const j = ans[keyOf(at)];
      // A task done with a fix still to do in the Try it below it (task.then): the bar points at the fix first.
      const st = kind(at) === "step" ? L.steps[at] : null;
      if (j === undefined && pick === null && st?.task?.then && !near) {
        const ts = taskState(L, st);
        if (ts.done && !ts.then) {
          el.innerHTML = fixNear ? `${prev}<span class="du-hint">${esc(st.task.then.bar)}</span>`
            : `${prev}<span class="du-hint">The fix is below</span><button type="button" class="du-go ghost" data-tofix>Go to the fix ↓</button>`;
          return;
        }
      }
      // A long lesson: until its quick check is on screen, the bar says where it is instead of "Pick an answer."
      if (j === undefined && pick === null && kind(at) === "step" && !near) {
        el.innerHTML = `${prev}<span class="du-hint">The quick check is below</span><button type="button" class="du-go ghost" data-tocheck>Go to the check ↓</button>`;
        return;
      }
      if (j === undefined) {
        el.innerHTML = `${prev}<span class="du-hint">${pick === null ? "Pick an answer." : ""}</span><button type="button" class="du-go" data-check ${pick === null ? "disabled" : ""}>Check</button>`;
        return;
      }
      const ok = j === q.answer, fix = kind(at) === "fix", pts = fix ? POINTS.fix : POINTS.check;
      el.classList.add(ok ? "ok" : "bad");
      if (just) el.classList.add("just");
      // Two short lines, so the bar hides little of the lesson: the verdict (on a miss, the right option's letter: that
      // option is green just above, with its why), then Ask Kai and what's left. No picture, no card in the bar.
      const ask = document.getElementById("kai-open") ? `<button type="button" class="du-ask" data-why>Ask Kai →</button>` : "";
      const letter = "ABCD"[order(q).indexOf(q.answer)];
      el.innerHTML = `<div class="du-fb"><b>${ok ? `✓ ${fix ? "Fixed!" : ["Nice!", "Right!", "Spot on!", "Yes!"][at % 4]}${window.XP.has(`${L.id}:${keyOf(at)}`) ? ` <span class="xp-chip${just ? " pop" : ""}">⚡ +${pts} XP</span>` : ""}` : `✗ Not quite. It's ${letter}.`}</b>
        <p class="du-fbline">${ask}${savedLine()}</p>${coreNext()}</div>
        ${fix && !ok ? `<button type="button" class="du-go ghost" data-again>Try again</button>` : ""}
        ${cont}`;
    }

    // The lesson a final-check question comes from: its `from` (a lesson's id) when the unit says, else the lesson
    // whose words it shares most (the question, its answer and its why), so a miss can point somewhere to read.
    const wordsOf = (h) => new Set(String(h || "").replace(/<[^>]+>/g, " ").toLowerCase().match(/[a-z][a-z'-]{3,}/g) || []);
    const COMMON = new Set("that this with what when from your have does they them then than there their which would could should about into only just more most also been were will each every some it's it's".split(" "));
    const stepWords = L.steps.map((st) => { let b = ""; try { b = typeof st.body === "function" ? st.body() : st.body || ""; } catch {}
      return wordsOf(`${st.title} ${st.short || ""} ${st.idea || ""} ${b} ${st.note || ""} ${st.check?.q || ""} ${st.check?.why || ""}`); });
    function lessonFor(q) {
      if (q.from) { const i = L.steps.findIndex((st) => st.id === q.from); if (i >= 0) return i; }
      const want = [...wordsOf(`${q.q} ${q.options[q.answer]} ${q.why}`)].filter((w) => !COMMON.has(w));
      let best = -1, most = 1;  // two words in common at least
      stepWords.forEach((have, i) => { const n = want.filter((w) => have.has(w)).length; if (n > most) { most = n; best = i; } });
      return best;
    }

    function finish() {  // pass the final check: the unit is done and a ✓ in the sidebar. draw() then pays the bonus.
      if (!Q || quizGot() < pass) return false;
      if (!done()) {
        localStorage.setItem(`learn.done.${L.id}`, JSON.stringify({ got: quizGot(), of: Q }));
        window.track?.("unit_done", { u: L.id, d: `${quizGot()}/${Q}` });
      }
      window.XP.lessons();
      return true;
    }
    // The end: the score, and right under it the next unit, so the way on is in view without scrolling; then what the
    // unit hands you (L.output: Unit 0's spec), what you can do now, what to read again, and the certificate after the last one. On a phone,
    // Back to Learn too: a place to stop for the day.
    // Your level on the end screen: its name, a bar and what's left to the next one. Drawn again once the unit's bonus lands.
    function levelHtml(lv) {
      return `<b>Level ${lv.n} · ${esc(lv.name)}</b><i class="du-lv"><i style="width:${lv.pct}%"></i></i><small>${lv.next
        ? `${lv.next - lv.xp} XP to ${esc(window.XP.LEVELS?.[lv.n]?.[1] || `level ${lv.n + 1}`)}` : "Top level!"}</small>`;
    }
    // How was this unit? Under the way on: three faces, and a tap saves it (POST /api/learn/feedback, workshop/feedback.py,
    // data/feedback.json on this laptop; the Unit feedback page lists it). Then the chips for that face, a line and
    // Send, which folds it to a Thanks line with Change. This browser keeps its own copy in learn.fb.<unit>.
    const FB = window.UNIT_FEEDBACK || { faces: { 1: "Not really", 2: "It was OK", 3: "Loved it" }, emoji: { 1: "👎", 2: "👌", 3: "❤️" }, good: [], bad: [], prompts: {} };
    const FACE = FB.emoji;  // 👎 👌 ❤️, from workshop/feedback.py
    const fbKey = `learn.fb.${L.id}`;
    const fbRead = () => { try { return JSON.parse(localStorage.getItem(fbKey)) || {}; } catch { return {}; } };
    const fbWrite = (f) => localStorage.setItem(fbKey, JSON.stringify(f));
    let fbOpen = false;  // Change, pressed: the card again, with what you said
    const fbHint = (f) => f.face !== 3 && f.chips?.length ? "Which lesson, and what happened?" : "Anything else? (optional)";
    // What do you do? Unit 0's card only (FB.roles is empty elsewhere): an even grid, one pick, a tap saves it
    // (POST /api/learn/role). Something else opens a box for a few words, with its own Save. Kept in learn.role;
    // a pick no longer on the list (an older label) reads as none. A short tile (FDE) says its full name on hover
    // and to a screen reader (FB.roleSay). Each tile has a line icon in the home page's hand (a 24 grid, a 1.8 stroke;
    // Developer, FDE, Architect and Founder or owner are its own icons), muted; the pick shows a check in its place.
    const ROLES = FB.roles || [], OTHER = FB.other || "Something else", SAY = FB.roleSay || {};
    const WHO_ICON = {
      "Developer": '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/>',
      "FDE": '<path d="M14.5 6.5a4 4 0 0 0-5.3 5.3L4 17l3 3 5.2-5.2a4 4 0 0 0 5.3-5.3l-2.6 2.6-2.4-.6-.6-2.4z"/>',
      "Architect": '<rect x="3" y="3" width="8" height="8" rx="1.5"/><rect x="13" y="13" width="8" height="8" rx="1.5"/><path d="M13 7h5a3 3 0 0 1 3 3M11 17H6a3 3 0 0 1-3-3"/>',
      "Presales": '<rect x="3" y="4" width="18" height="12" rx="1.5"/><path d="M12 16v4M8 20h8M7 12.5l3-3 2 2 4-4"/>',
      "Product manager": '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
      "UX designer": '<rect x="3" y="3" width="13" height="13" rx="2"/><path d="M11.5 11.5l9 3.4-3.8 1.3-1.3 3.8z"/>',
      "Researcher": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.3 15.3L21 21"/>',
      "Customer support": '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="13" width="4" height="6" rx="1.5"/><rect x="17" y="13" width="4" height="6" rx="1.5"/><path d="M19 19a3 3 0 0 1-3 3h-3"/>',
      "Marketing": '<path d="M4 10v4h3l8 5V5l-8 5z"/><path d="M18.5 9a4 4 0 0 1 0 6M7.5 14.5l1.5 5h2.5l-1-4"/>',
      "Founder or owner": '<path d="M12 2.5c3.2 2.2 5 5.8 5 9.5l-1.8 4.5H8.8L7 12c0-3.7 1.8-7.3 5-9.5z"/><circle cx="12" cy="9.5" r="1.8"/><path d="M8.6 14.5L5.5 17v3l3.6-2.2M15.4 14.5l3.1 2.5v3l-3.6-2.2M12 19v2.5"/>',
      "Student": '<path d="M2.5 9.5L12 5l9.5 4.5L12 14z"/><path d="M6.5 11.5V16c3 2.4 8 2.4 11 0v-4.5M21.5 9.5v5"/>',
      "Something else": '<path d="M4 5h16v11H9.5L4 20.5z"/><path d="M8.5 10.5h.01M12 10.5h.01M15.5 10.5h.01"/>',
    }, WHO_CHECK = '<path d="m5 12 4 4L19 6"/>';
    const whoIco = (inner) => inner ? `<svg class="du-who-ico" viewBox="0 0 24 24" aria-hidden="true" focusable="false">${inner}</svg>` : "";
    const whoRead = () => { try { const w = JSON.parse(localStorage.getItem("learn.role")) || {}; return ROLES.includes(w.role) ? w : {}; } catch { return {}; } };
    let whoNote = "";
    function whoHtml() {
      if (!ROLES.length) return "";
      const w = whoRead();
      return `<div class="du-who"><h3 id="du-who-h">What do you do?</h3><p class="du-who-sub">Optional, one tap. It helps shape the course.</p>
        <div class="du-who-grid" role="group" aria-labelledby="du-who-h">${ROLES.map((r) => `<button type="button" data-who-role="${esc(r)}" aria-pressed="${w.role === r}"${SAY[r] ? ` title="${esc(SAY[r])}" aria-label="${esc(SAY[r])}"` : ""}>${whoIco(w.role === r ? WHO_CHECK : WHO_ICON[r])}<span>${esc(r)}</span></button>`).join("")}</div>
        ${w.role === OTHER ? `<div class="du-who-other"><input id="du-who-text" type="text" maxlength="${FB.roleMax || 40}" autocomplete="off" value="${esc(w.text || "")}"
          aria-label="Your role, in a few words (optional)" placeholder="Your role, in a few words"><button type="button" class="du-go" data-who-save>Save</button></div>` : ""}
        <small class="du-who-note" id="du-who-note" role="status">${whoNote || (w.role ? "Saved. Tap another to change it." : "")}</small></div>`;
    }
    function whoPost(w) {
      return fetch("/api/learn/role", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ role: w.role, text: w.text || "" }) })
        .then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); });
    }
    function whoSave(w, focus) {
      localStorage.setItem("learn.role", JSON.stringify(w));
      whoNote = "Saving…"; whoRedraw(focus);
      whoPost(w).then((got) => {
        const t = root.querySelector("#du-who-text"), more = t && t.value.trim() !== (w.text || "") ? t.value : null;  // typed on since: keep it
        localStorage.setItem("learn.role", JSON.stringify({ role: got.role, text: got.text }));  // the words as kept, any email masked
        whoNote = "Saved. Thanks!"; whoRedraw(null, more);
      }).catch(() => { whoNote = "Couldn't save it. Is the site still running? Try again."; whoRedraw(); });
    }
    // Redraw the grid alone, focus back where it was (a keyboard keeps its place once the save comes back)
    function whoRedraw(focus, typed) {
      const el = root.querySelector(".du-who");
      if (!el) return;
      const a = el.contains(document.activeElement) ? document.activeElement : null, at = a?.id === "du-who-text" ? a.selectionStart : null;
      const back = focus || (a?.id === "du-who-text" ? "#du-who-text" : a?.dataset.whoSave !== undefined ? "[data-who-save]"
        : a?.dataset.whoRole ? `[data-who-role="${CSS.escape(a.dataset.whoRole)}"]` : "");
      el.outerHTML = whoHtml();
      const t = root.querySelector("#du-who-text");
      if (t && typed != null) t.value = typed;
      const n = back && root.querySelector(`.du-who ${back}`);
      if (n) { n.focus({ preventScroll: true }); if (n === t && at != null) t.setSelectionRange(at, at); }
    }
    function feedbackHtml() {
      const f = fbRead();
      if (f.sent && !fbOpen) return `<section class="du-fb sent" aria-label="Your feedback"><p><span aria-hidden="true">${FACE[f.face]}</span>
        <span>Thanks! Your feedback on this unit is saved.</span></p><button type="button" class="ls-link du-linkbtn" data-fb-change>Change</button>${whoHtml()}</section>`;
      const set = f.face === 3 ? FB.good : f.face ? FB.bad : [], picked = new Set(f.chips || []);
      return `<section class="du-fb" aria-labelledby="du-fb-h"><h3 id="du-fb-h">How was this unit?</h3>
        <div class="du-faces" role="group" aria-labelledby="du-fb-h">${[1, 2, 3].map((n) => `<button type="button" data-fb-face="${n}" aria-pressed="${f.face === n}">
          <span aria-hidden="true">${FACE[n]}</span>${esc(FB.faces[n])}</button>`).join("")}</div>
        ${f.face ? `<p class="du-fb-q" id="du-fb-q">${esc(f.face === 3 ? FB.prompts.good : FB.prompts.bad)}</p>
        <div class="du-fb-chips" role="group" aria-labelledby="du-fb-q">${set.map((c) => `<button type="button" class="du-chip" data-fb-chip="${esc(c)}" aria-pressed="${picked.has(c)}">${esc(c)}</button>`).join("")}</div>
        <textarea id="du-fb-text" rows="2" maxlength="500" aria-label="Say more (optional)" placeholder="${fbHint(f)}">${esc(f.text || "")}</textarea>
        <div class="du-fb-row"><small id="du-fb-note" role="status"></small><button type="button" class="du-go" data-fb-send>Send</button></div>` : ""}${whoHtml()}</section>`;
    }
    function fbPost(f) {
      return fetch("/api/learn/feedback", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ unit: L.id, face: f.face, chips: f.chips || [], text: f.text || "" }) }).then((r) => { if (!r.ok) throw new Error(r.status); });
    }
    function fbRedraw(focus) {
      const el = root.querySelector("section.du-fb");
      if (!el) return;
      el.outerHTML = feedbackHtml();
      if (focus) root.querySelector(`section.du-fb ${focus}`)?.focus({ preventScroll: true });
    }
    function fbAct(b) {
      const f = fbRead();
      if (b.dataset.whoRole) {
        const role = b.dataset.whoRole, w = whoRead();
        const typed = root.querySelector("#du-who-text")?.value.trim() ?? (w.role === OTHER ? w.text || "" : "");
        whoSave({ role, text: role === OTHER ? typed : "" }, role === OTHER ? "#du-who-text" : `[data-who-role="${CSS.escape(role)}"]`);
      } else if (b.dataset.whoSave !== undefined) {
        whoSave({ role: OTHER, text: root.querySelector("#du-who-text")?.value.trim() || "" }, "[data-who-save]");
      } else if (b.dataset.fbFace) {
        const face = +b.dataset.fbFace, same = (face === 3) === (f.face === 3);
        const next = { face, chips: same ? f.chips || [] : [], text: root.querySelector("#du-fb-text")?.value ?? f.text ?? "", sent: false };
        fbWrite(next);
        fbPost(next).catch(() => {});  // a tap is an answer already; Send adds the rest
        fbRedraw(`[data-fb-face="${face}"]`);
      } else if (b.dataset.fbChip) {
        const on = b.getAttribute("aria-pressed") !== "true", c = b.dataset.fbChip;
        b.setAttribute("aria-pressed", on);
        f.chips = on ? [...new Set([...(f.chips || []), c])] : (f.chips || []).filter((x) => x !== c);
        fbWrite(f);
        const t = root.querySelector("#du-fb-text"); if (t) t.placeholder = fbHint(f);
      } else if (b.dataset.fbSend !== undefined) {
        f.text = root.querySelector("#du-fb-text")?.value.trim() || "";
        b.disabled = true;
        fbPost(f).then(() => { fbWrite({ ...f, sent: true }); fbOpen = false; fbRedraw("[data-fb-change]"); })
          .catch(() => { b.disabled = false; const n = root.querySelector("#du-fb-note"); if (n) n.textContent = "Couldn't save it. Is the site still running? Try again."; });
      } else if (b.dataset.fbChange !== undefined) {
        fbOpen = true;
        fbRedraw('[aria-pressed="true"][data-fb-face]');
      }
    }
    // The certificate link on a passed end screen: only until you've opened that certificate (the certificate page saves
    // its date the first time), so it's news once, not a banner on every unit after. The sidebar's Certificate link and
    // the Continue card still lead there. It goes first, a row of its own, so Share and the retake stay one row of halves.
    function certHtml() {
      const seen = (k) => { try { return !!localStorage.getItem(k); } catch { return true; } };
      if (advancedDone()) return seen("learn.cert.adv.date") ? ""
        : `<a class="du-go big gold" href="/certificate?tier=advanced">${window.icon("trophy")} Every unit done: get your Advanced certificate →</a>`;
      if (basicDone()) return seen("learn.cert.date") ? ""
        : `<a class="du-go big gold" href="/certificate">${window.icon("cap")} Units 0 to 15 done: get your Basic certificate →</a>`;
      return "";
    }
    function endHtml() {
      const got = quizGot(), passed = got >= pass;
      const lv = window.XP.level(), mine = window.XP.total(`${L.id}:`);
      const again = fixes.map((i, n) => right(S + n) ? -1 : i).filter((i) => i >= 0);  // still wrong after the fix, or not fixed yet
      const missed = L.quiz.filter((_, j) => ans[`q${j}`] !== undefined && !right(S + F + j));
      // The lessons to look at again: the quick checks still wrong, and the lessons behind the final-check misses.
      const all = [...new Set([...again, ...missed.map(lessonFor).filter((i) => i >= 0)])].sort((a, b) => a - b), look = all.slice(0, 3);
      // Every final-check miss has its lesson, and none was cut by the three-chip cap (Unit 11's 0 of 6 named three of four).
      const named = missed.every((q) => lessonFor(q) >= 0) && all.length === look.length;
      // The title goes with the score: all right, a pass, one short of a pass, or further off. Never "So close!" at 0.
      const [cheer, title] = got === Q ? ["🏆", "Perfect!"] : passed ? ["🎉", "Unit complete!"] : got === pass - 1 ? ["", "So close!"] : ["", "Let's go again"];  // a miss: Penny reading is the picture
      const plan = look.map((i) => `<button type="button" class="du-chip go" data-at="${i}">Lesson ${i + 1} · ${esc(bare(L.steps[i].short || L.steps[i].title))} →</button>`).join("");
      return `<div class="du-end ${passed ? "won" : "again"}">${passed ? `<div class="du-trophy">${cheer}</div>`
          : `<img class="du-trophy du-reading" src="/static/art/penny/reading.webp" alt="" width="96" height="96">`}
        <h2>${title}</h2>
        <p>${passed ? `You got ${got} of ${Q} in the quiz.` : `You got ${got} of ${Q}. You need ${pass} to finish the unit.${look.length
          ? ` ${look.length === 1 ? "This lesson covers" : "These lessons cover"} ${named ? "the ones you missed" : "some of the ones you missed"}:` : " Read the answers again, then have another go."}`}</p>
        ${passed && L.next ? `<a class="du-go big du-next" href="${L.next.href}">Next: ${esc(L.next.label)} →</a>` : ""}
        ${!passed && look.length ? `<div class="du-plan">${plan}</div>` : ""}
        ${feedbackHtml()}
        ${L.output ? `<section class="du-output" id="${esc(L.output.id)}">${L.output.html()}</section>` : ""}
        ${L.steps.some((st) => st.idea) ? `<section class="du-keep">${tag(window.icon("pin"), "What to remember")}<ol>${L.steps.map((st, i) => st.idea ? `<li>${linked(st.idea, L.n)}
          <button type="button" class="ls-link du-linkbtn" data-at="${i}">${esc(bare(st.short || st.title))}</button></li>` : "").join("")}</ol></section>` : ""}
        ${reviewHtml()}
        <div class="du-stats"><b id="du-mine" title="XP from this unit">${window.icon("bolt")} +<span class="du-xpn">${mine}</span> XP</b><span class="du-lvl">${levelHtml(lv)}</span></div>
        <div class="du-endnav">${passed ? certHtml() : ""}${passed ? `<button type="button" class="du-go ghost" data-share${window.Share && !window.Share.sys() ? ' aria-haspopup="menu" aria-expanded="false"' : ""}>Share</button>` : ""}
          ${!passed && look.length ? `<button type="button" class="du-go" data-at="${look[0]}">Review Lesson ${look[0] + 1}</button>` : ""}
          <button type="button" class="du-go ghost" data-retry>${passed ? "Take the quiz again" : "Try the quiz again"}</button>
          ${passed && L.tool ? `<a class="du-go ghost du-tool" href="${esc(L.tool.href)}">${esc(L.tool.label)} →</a>` : ""}
          <a class="du-out" href="/units">Back to Learn</a></div></div>`;
    }
    // Your work, checked: a Try it you do in the site or the terminal (lab.work) ends on where it stands now, from
    // /api/progress/day/N: the same checks as scripts/check.py N, which read what you did and never call a model. The N
    // is the story's day the check belongs to (code names keep it: check.py N, the badges).
    // The pages a Your work line sends you to, by the name the sidebar and the lessons give them.
    const WORK_PAGE = { "/shop": "the store", "/desk": "the Help desk", "/review": "Review", "/agent": "the Agent page", "/traces": "Traces", "/monitor": "Monitor", "/crm": "the CRM" };
    function checkWork(b) {
      if (b) b.textContent = "Checking…";
      const els = [...root.querySelectorAll(".du-work")];
      const before = els.map((el) => el.querySelector("[data-now]").textContent);
      // One call per day. It never runs the challenge tests: a challenge's box is checked on the page (challengeHtml).
      const days = [...new Set(els.map((el) => el.dataset.day))];
      // The task counts what you do from the first time you see it here (learn.since.N, the site's clock), not every chat
      // or run this machine kept: old tries and tests would say Done before you did a thing.
      const since = (d) => { try { return localStorage.getItem(`learn.since.${d}`); } catch { return null; } };
      const url = (d) => `/api/progress/day/${d}?tests=0&since=${encodeURIComponent(since(d) || "now")}`;
      Promise.all(days.map((d) => fetch(url(d)).then((r) => r.ok ? r.json() : Promise.reject(r))
        .then((x) => { if (x.since && !since(d)) try { localStorage.setItem(`learn.since.${d}`, x.since); } catch {} return x; }))).then((all) => {
        els.forEach((el) => {
          const m = all.find((x) => String(x.day) === el.dataset.day)?.mission;
          if (!m) return;
          const st = el.querySelector("[data-state]");
          st.textContent = m.done ? "✓ Done" : "To do";
          st.className = `du-mstate ${m.done ? "ok" : "todo"}`;
          // The detail is plain text from workshop/progress.py (scripts/check.py prints it in the terminal too): its localhost
          // links become links named by their page, and "Run: …" a command. The cold read stopped on a raw
          // /review?set=first_week (Unit 9, 2026-12-08).
          el.querySelector("[data-now]").innerHTML = esc(m.detail)
            .replace(/http:\/\/localhost:\d+(\/[^\s&<)]*[^\s&<).,])/g, (_, path) => { let shown = path; try { shown = decodeURIComponent(path); } catch {} return `<a href="${path}">${WORK_PAGE[path.split(/[?#]/)[0]] || shown}</a>`; })
            .replace(/(Run|run): (uv run .+)$/, (_, w, cmd) => `${w}: <code>${cmd}</code>`);
        });
        if (b) b.textContent = "Check again";
        // A press of Check again says it ran, even when nothing changed: the cold read took a silent one for a broken
        // button (Unit 16, 2026-12-06).
        if (b) {
          let note = b.parentElement.querySelector(".du-checked");
          if (!note) { note = document.createElement("small"); note.className = "du-checked"; note.setAttribute("aria-live", "polite"); b.after(note); }
          const same = els.every((el, i) => el.querySelector("[data-now]").textContent === before[i]);
          const at = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
          // It says the result, not whether anything changed: after an edit that left the check passing, "no change yet"
          // read as if the edit went unseen (Unit 16, Page search in code, 2026-12-09).
          const st = els.every((el) => el.querySelector("[data-state]").classList.contains("ok")) ? "done" : "to do";
          note.textContent = same ? `Checked at ${at}: still ${st}, the same result as before.` : `Checked at ${at}: updated, now ${st}.`;
        }
        // A check that just passed earns its badge here, before Learn ever sees it: so the badge's card opens here.
        const fresh = all.flatMap((x) => x.new_badges || []);
        if (fresh.length) window.XP?.badgeUp?.(fresh, { earned: Math.max(...all.map((x) => x.badges_earned || 0)), total: all[0].badges_total,
          cheer: () => { sound("win"); buzz([30, 40, 60]); } });
      }).catch(() => { if (b) b.textContent = "Couldn't check: is the server running?"; });
    }

    // Share a finished unit (web/share.js): the phone's share sheet on a touch screen, else the certificate's set in a
    // menu: Copy link, then a post on LinkedIn, X or Bluesky with the words drafted and the unit's link.
    function share(b) {
      const text = `I finished Unit ${L.n} · ${L.name || L.title} of the Agent Classroom, with ${quizGot()} of ${Q} in the quiz. 🏆`;
      const opt = { title: "Agent Classroom", text, url: location.origin + location.pathname };
      if (window.Share) { window.Share.press(b, opt); return; }
      navigator.clipboard?.writeText(`${text} ${opt.url}`).then(() => { b.textContent = "✓ Copied: paste it anywhere"; },
        () => { b.textContent = "Couldn't share from this browser"; });
    }

    function choose(j) {
      if (at >= last || ans[keyOf(at)] !== undefined) return;
      pick = j; hold();
      root.querySelectorAll("#du-check [data-a]").forEach((b) => b.classList.toggle("sel", +b.dataset.a === j));
      foot();
    }
    function check() {
      if (pick === null || ans[keyOf(at)] !== undefined) return;
      const fix = kind(at) === "fix"; hold();
      ans[keyOf(at)] = pick;
      save();
      unshut();
      window.XP.lessons();  // the ring in the sidebar: one more check answered
      const ok = pick === checkOf(at).answer, picked = root.querySelector(`#du-check [data-a="${pick}"]`);
      // The hosted site's usage events (web/telemetry.js; no track on a laptop): which check, right or wrong, which pick.
      window.track?.("check", { u: L.id, l: kind(at) === "quiz" ? at - S - F + 1 : (kind(at) === "fix" ? fixes[at - S] : at) + 1, d: `${kind(at)} ${ok ? "right" : "wrong"} ${pick}` });
      if (ok) award(`${L.id}:${keyOf(at)}`, fix ? POINTS.fix : POINTS.check, picked);
      if (kind(at) === "step") { refresh(); const keep = root.querySelector(".du-steps")?.scrollLeft; root.querySelector("nav").innerHTML = pills(); inView(keep); }  // a wrong one adds a fix, and the step gets its ✓
      just = true;
      markCheck();
      foot();
      just = false;
      if (ok) window.Account?.ask?.(root.querySelector("#du-check"));  // the hosted site, signed out: save this XP? (once)
      streak = ok ? streak + 1 : 0;
      // A lesson is done once its quick check is answered: say so, and how many are left. Three right in a row adds 🔥.
      const doneN = kind(at) === "step" ? L.steps.filter((_, i) => ans[keyOf(i)] !== undefined).length : 0;
      const lesson = doneN ? `✓ <b>Lesson ${at + 1} done</b> · ${doneN < S ? `${S - doneN}&nbsp;to&nbsp;go` : "the quiz is next"}` : "";
      // Nothing covers the lesson: the bar on top is where it shows. The lesson's piece pops, the +10 flies into the
      // XP chip (award), the last lesson makes the whole bar shimmer gold once, and three in a row pops by the chip.
      // A screen reader hears the same news from a status line.
      if (kind(at) === "step") celebrate(at, doneN === S);
      say(`${ok && streak % 3 === 0 ? `${streak} in a row! ` : ""}${lesson.replace(/<[^>]+>/g, "").replace(/&nbsp;/g, " ")}`);
      if (ok && streak % 3 === 0) { burst(picked, 24); chipPop(`${window.icon("fire")} ${streak} in a row`); sound("win"); }
      else { if (lesson && ok) burst(picked, 12); sound(ok ? "ding" : "bonk"); }
      buzz(ok ? 15 : [40, 50, 40]);
      pick = null;  // so Enter now presses Continue, not Check again
      root.querySelector("#du-foot [data-next]")?.focus();
    }

    // The celebrations in the bar on top (style.css: .pop, .gold): the lesson's piece of the phone's bar and its pill.
    function celebrate(i, all) {
      const seg = root.querySelectorAll(".du-prog i")[i], pill = root.querySelector(`.du-steps [data-at="${i}"]`)?.closest("li");
      for (const el of [seg, pill]) if (el) { el.classList.remove("pop"); void el.offsetWidth; el.classList.add("pop"); }
      if (all) for (const el of root.querySelectorAll(".du-prog, .du-steps")) { el.classList.remove("gold"); void el.offsetWidth; el.classList.add("gold"); }
    }
    function chipPop(html) {  // a short line that floats up from the XP chip
      const box = root.querySelector("#du-xp");
      if (!box) return;
      const pop = document.createElement("span");
      pop.className = "du-pop du-pop-wide"; pop.innerHTML = html;
      box.append(pop); setTimeout(() => pop.remove(), 1600);
    }
    function say(text) {  // for screen readers: the news the bar on top shows
      let el = document.getElementById("du-say");
      if (!el) { el = document.createElement("p"); el.id = "du-say"; el.className = "sr"; el.setAttribute("role", "status"); document.body.append(el); }
      el.textContent = ""; requestAnimationFrame(() => { el.textContent = text; });
    }

    // The lessons sheet, on a phone: "Lesson 3 of 8 ▾" on top opens every lesson in a list that rises from the
    // bottom (web/sheet.js: Back closes it). Picking one closes the sheet first, then moves, so the address keeps
    // the lesson you picked. At the foot, Roadmap goes back to Learn: on a phone a unit hides the tab bar.
    const sheetEl = () => root.querySelector("#du-sheet");
    function openSheet() {
      const el = sheetEl();
      el.innerHTML = `<div class="du-sheet-head"><b>Unit ${L.n} · ${esc(L.name || L.title)}</b><button type="button" data-sheet-x>Done</button></div>${pillList()}
        <a class="du-sheet-out" href="/units">Roadmap</a>`;
      el.hidden = root.querySelector(".du-shade").hidden = false;
      root.querySelector("[data-sheet]").setAttribute("aria-expanded", "true");
      Sheet.open({ name: "lessons", el, close: hideSheet, media: PHONE, full: false });
      el.querySelector('[aria-current]')?.scrollIntoView({ block: "nearest" });
      el.querySelector('[aria-current], button')?.focus({ preventScroll: true });
    }
    function hideSheet() {
      const el = sheetEl();
      if (!el || el.hidden) return;
      el.hidden = root.querySelector(".du-shade").hidden = true;
      root.querySelector("[data-sheet]")?.setAttribute("aria-expanded", "false");
    }
    function closeSheet(then) {
      hideSheet();
      const ours = history.state?.sheet === "lessons";
      if (ours && then) addEventListener("popstate", then, { once: true });
      Sheet.shut("lessons");
      if (!ours) then?.();
    }
    // "Ask Kai why" (wrong) or "Ask Kai for more" (right), at the end of the why: Kai's panel opens (web/kai.js)
    // with the question, your pick and the answer.
    function whyKai() {
      const q = checkOf(at), j = ans[keyOf(at)], k = kind(at);
      const txt = (h) => new DOMParser().parseFromString(String(h), "text/html").body.textContent.replace(/\s+/g, " ").trim();
      const where = k === "step" ? `lesson ${at + 1}` : k === "fix" ? `the fix for lesson ${stepOf(at) + 1}` : `the quiz`;
      const was = `In Unit ${L.n} (${L.name || L.title}), ${where}, the question was: "${txt(q.q)}"`;
      window.Kai?.ask(j === q.answer ? `${was} I got it right: "${txt(q.options[j])}". Tell me more about why.`
        : `${was} I picked "${txt(q.options[j])}", but the answer is "${txt(q.options[q.answer])}". Why?`);
    }

    root.addEventListener("click", (e) => {
      if (e.target.closest(".du-shade")) return closeSheet();
      const b = e.target.closest("button");
      // A playground's own buttons are its own. One its widget just redrew has left the page, so closest() can't see
      // the lesson around it any more: without isConnected, a widget's data-next or data-go would turn the lesson.
      // Your work sits in the Try it too, but its Check again is the lesson's (a Save or a Run on the page clicks it).
      if (!b || !b.isConnected || (b.closest(".ls-step") && !b.closest(".du-work"))) return;
      if (b.closest("#du-sheet")) return closeSheet(b.dataset.sheetX !== undefined ? null : () => act(b));
      act(b);
    });
    function act(b) {
      if (b.closest("section.du-fb")) return fbAct(b);  // the unit-end card; the answer bar's verdict is a div.du-fb (Ask Kai → in it)
      if (b.dataset.go) go(at + +b.dataset.go);
      else if (b.dataset.next !== undefined) { if (!nudge(() => go(next()))) go(next()); }
      else if (b.dataset.skip !== undefined) { const then = after; after = null; then?.(); }
      else if (b.dataset.unshut !== undefined) unshut(true);
      else if (b.dataset.tryit !== undefined) {
        foot();
        target?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
        target?.classList.remove("du-look"); void target?.offsetWidth; target?.classList.add("du-look");
      }
      // a box on the unit's map is a way out of the Intro, like a link: Back comes back to the map (the tabs and the foot
      // only turn the page, so they replace the history entry instead)
      else if (b.dataset.at && b.dataset.node !== undefined) { history.pushState(null, "", location.href); go(+b.dataset.at); }
      else if (b.dataset.at) go(+b.dataset.at);
      else if (b.dataset.scroll) {
        const bar = root.querySelector(".du-steps"), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
        bar.scrollBy({ left: +b.dataset.scroll * bar.clientWidth * 0.7, behavior: calm ? "auto" : "smooth" });
      }
      else if (b.dataset.fixes !== undefined) { const i = open(S, S + F); go(i < 0 ? S : i); }
      else if (b.dataset.recheck !== undefined) checkWork(b);
      else if (b.dataset.final !== undefined) { const i = open(S + F, last); go(i < 0 ? last : i); }
      else if (b.dataset.check !== undefined) check();
      else if (b.dataset.again !== undefined) { delete ans[keyOf(at)]; save(); draw(); }
      else if (b.dataset.a !== undefined && b.closest("#du-check")) choose(+b.dataset.a);
      else if (b.dataset.mute !== undefined) {
        localStorage.setItem("learn.sound", muted() ? "1" : "");
        b.classList.toggle("on", !muted()); b.title = muted() ? "Sound is off. Click to turn it on" : "Sound is on"; b.setAttribute("aria-pressed", !muted());
        sound("ding");  // only plays when you turn it on
      }
      else if (b.dataset.retry !== undefined) { L.quiz.forEach((_, j) => delete ans[`q${j}`]); save(); go(S + F); }
      else if (b.dataset.share !== undefined) share(b);
      else if (b.dataset.reveal !== undefined) { if (!nudge(reveal, true)) reveal(); }
      else if (b.dataset.sheet !== undefined) openSheet();
      else if (b.dataset.why !== undefined) whyKai();
      else if (b.dataset.tocheck !== undefined) root.querySelector("#du-check")?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "center" });
      else if (b.dataset.tofix !== undefined) root.querySelector(".du-try[data-waits]")?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
      else if (b.dataset.kaiOpen !== undefined) document.getElementById("kai-open")?.click();
    }
    // Keys A-D (or 1-4) pick an answer, Enter checks it (when you're not typing in a box).
    // In What do you do?'s box, Enter saves the words, as Save does, and the caret stays in the box.
    root.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.isComposing && e.target.id === "du-who-text") { e.preventDefault(); whoSave({ role: OTHER, text: e.target.value.trim() }, "#du-who-text"); }
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && sheetEl() && !sheetEl().hidden) return closeSheet();
      if (e.target.closest("input, textarea, select") || e.metaKey || e.ctrlKey || e.altKey || at < 0 || at >= last || folded()) return;
      const key = "abcd".indexOf(e.key.toLowerCase()) + 1 || (/^[1-4]$/.test(e.key) ? +e.key : 0);
      if (key && checkOf(at) && key <= checkOf(at).options.length) choose(order(checkOf(at))[key - 1]);
      else if (e.key === "Enter" && pick !== null) { e.preventDefault(); check(); }
    });
    function go(i) {
      at = Math.min(Math.max(i, -1), last);
      history.replaceState(null, "", `#${hashOf()}`);
      draw();
      root.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    // A link to another lesson of this unit (loop#limit, on loop#cycle) or Back only changes the hash, so turn to the lesson
    // it names. Not on click: a link in an answered option sits in a disabled button, and the page never hears that click.
    addEventListener("hashchange", () => {
      if (hashId().startsWith("/")) { location.replace(hashId()); return; }
      const h = hashId(), intro = h === "intro" || !h;  // Back from a map box lands on the Intro, #intro or no hash at all
      const j = intro ? -1 : L.steps.findIndex((st) => st.id && st.id === h);
      if ((j >= 0 || intro) && j !== at) go(j);
    });
    saveWrong();  // answers from before the Mistakes list existed reach Learn's Mistakes list too
    draw();
    if (toOut && at === last) requestAnimationFrame(() => root.querySelector(".du-output")?.scrollIntoView({ block: "start" }));
  }

  const spec = (id) => PLAYS.get(id);  // a player's steps and chat, by its data-pt: for tests and the UAT
  window.Lesson = { start, mins, api, oops, chat, flow, ring, bubble, say, talk, askBox, reply, play, turn, spec, peek, peekMany, finish, clip, foldBtn, foldText, plain, typeOut, tried, esc, md, n, secs, link, chatLink, units: LESSONS };
})();
