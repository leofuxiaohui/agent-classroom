// Paste your own trace (/tools/trace): turns the JSON someone pastes into the run shape trace.js draws, so their own
// agent's trace plays, compares and splits like Penny's. It reads OpenTelemetry's JSON (resourceSpans, as Phoenix,
// Langfuse, Jaeger and the Collector export it, one request or one per line), a flat list of spans (this page's Copy as
// JSON, or Jaeger's spans) and Penny's own trace rows (traces/*.jsonl). It runs in the browser only: nothing pasted is
// sent anywhere or kept. readTrace(text) gives { run, read } or throws an Error whose message the page shows as it is.
(() => {
  const MAX_TEXT = 5e6, MAX_SPANS = 300, TEXT = 300, RESULT = 420, ARGS = 160, ATTR = 300;
  const cut = (v, n) => {
    const s = typeof v === "string" ? v : v == null ? "" : JSON.stringify(v);
    return s.length <= n ? s : `${s.slice(0, n - 1)}…`;
  };
  const parse = (s) => { try { return JSON.parse(s); } catch { return undefined; } };
  const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

  // ---- attributes and times, whichever way the exporter wrote them --------------------------------------------
  function val(v) {  // an OTLP AnyValue: {stringValue}, {intValue: "12"}, {doubleValue}, {boolValue}, {arrayValue}, {kvlistValue}
    if (v == null || typeof v !== "object" || Array.isArray(v)) return v;
    if ("stringValue" in v) return v.stringValue;
    if ("intValue" in v) return Number(v.intValue);
    if ("doubleValue" in v) return Number(v.doubleValue);
    if ("boolValue" in v) return Boolean(v.boolValue);
    if ("arrayValue" in v) return ((v.arrayValue || {}).values || []).map(val);
    if ("kvlistValue" in v) return attrs((v.kvlistValue || {}).values);
    return v;
  }
  function attrs(a) {  // OTLP's [{key, value}] (Jaeger's tags too) or a plain object
    if (Array.isArray(a)) {
      const o = {};
      for (const x of a) if (x && x.key != null) o[x.key] = "value" in x ? val(x.value) : x.v;
      return o;
    }
    return a && typeof a === "object" ? { ...a } : {};
  }
  // A time as BigInt nanoseconds: OTLP's 19-digit strings lose digits as plain numbers. A bare number is read by its
  // size (ns, µs or ms since 1970), and a small one as ms from the turn's start, as this page writes them.
  function ns(v, unit) {
    if (v == null || v === "") return null;
    if (typeof v === "string" && !/^-?\d+(\.\d+)?$/.test(v.trim())) {
      const t = Date.parse(v);
      return Number.isNaN(t) ? null : BigInt(t) * 1000000n;
    }
    if (unit === "ns" && /^\d+$/.test(String(v).trim())) return BigInt(String(v).trim());
    const n = Number(v);
    if (!Number.isFinite(n)) return null;
    const u = unit !== "auto" ? unit : n > 1e17 ? "ns" : n > 1e14 ? "us" : "ms";
    return u === "ns" ? BigInt(Math.round(n)) : BigInt(Math.round(n * (u === "us" ? 1e3 : 1e6)));
  }
  const first = (o, keys) => { for (const k of keys) if (o[k] != null && o[k] !== "") return o[k]; return undefined; };

  // The words in a message attribute: plain text, or the JSON of a chat (the last message from `role`, or any).
  function words(v, role) {
    if (v == null) return "";
    if (typeof v === "string") {
      const t = v.trim();
      if (/^[[{]/.test(t)) { const j = parse(t); if (j !== undefined) return words(j, role); }
      return v;
    }
    if (typeof v !== "object") return String(v);
    if (Array.isArray(v)) {
      const msgs = v.filter((m) => m && typeof m === "object" && m.role);
      if (msgs.length) {
        const m = (role && msgs.filter((x) => x.role === role).pop()) || msgs[msgs.length - 1];
        return words(m.content ?? m.parts ?? m.text, null);
      }
      return v.map((x) => words(x, role)).filter(Boolean).join(" ");
    }
    if (v.messages) return words(v.messages, role);
    for (const k of ["content", "text", "input", "output", "value", "query", "question", "answer"]) if (v[k] != null) return words(v[k], role);
    return "";
  }
  // OpenInference flattens a chat into llm.input_messages.0.message.content, ...: the last one from `role`, or the last.
  function flat(a, side, role) {
    const by = {};
    for (const [k, v] of Object.entries(a)) {
      const m = k.match(new RegExp(`^llm\\.${side}_messages\\.(\\d+)\\.message\\.(role|content)$`));
      if (m) (by[m[1]] = by[m[1]] || {})[m[2]] = v;
    }
    const all = Object.keys(by).sort((x, y) => x - y).map((i) => by[i]).filter((m) => m.content);
    const m = (role && all.filter((x) => x.role === role).pop()) || all[all.length - 1];
    return m ? String(m.content) : "";
  }
  const said = (a, side, role) => words(first(a, side === "input"
    ? ["input.value", "gen_ai.input.messages", "gen_ai.prompt", "input"]
    : ["output.value", "gen_ai.output.messages", "gen_ai.completion", "output"]), role) || flat(a, side, role);

  // ---- what a span is ------------------------------------------------------------------------------------------
  function kindOf(name, a) {
    const oi = String(a["openinference.span.kind"] || "").toUpperCase(), op = String(a["gen_ai.operation.name"] || "").toLowerCase();
    if (oi === "LLM" || /^(chat|text_completion|generate_content|completion)$/.test(op)) return "llm";
    if (oi === "TOOL" || op === "execute_tool") return "tool";
    if (oi === "GUARDRAIL") return "guardrail";
    if (oi === "AGENT" || op === "invoke_agent" || op === "create_agent") return "agent";
    if (oi || op) return "step";  // CHAIN, RETRIEVER, EMBEDDING, RERANKER, embeddings, ...
    if (a["tool.name"] || a["gen_ai.tool.name"]) return "tool";
    if (a["llm.model_name"] || a["gen_ai.request.model"] || a["gen_ai.response.model"]) return "llm";
    if (/(^|[\s._/-])(chat|completions?|llm|generate|messages\.create)\b/i.test(name)) return "llm";
    return "step";
  }
  function failed(s, a) {
    const st = s.status, code = st && typeof st === "object" ? st.code ?? st.status_code : st ?? s.status_code;
    if (code === 2 || /error/i.test(String(code ?? ""))) return true;
    return /error/i.test(String(a["otel.status_code"] || "")) || a.error === true || a.error === "true";
  }
  function why(s, a) {  // an error's own words: the status message, an exception event, or the attribute
    const st = s.status && typeof s.status === "object" ? s.status : {};
    const ev = (s.events || s.logs || []).map((e) => attrs(e.attributes || e.fields)).find((x) => x["exception.message"]);
    return String(st.message || st.description || (ev && ev["exception.message"]) || a["exception.message"] ||
      a["otel.status_description"] || a["error.message"] || a["error.type"] || "");
  }

  // One span of any shape, as { id, parent, trace, name, start, end, err, msg, a }; times stay BigInt ns until the turn's start is known.
  function norm(s, i) {
    const a = attrs(s.attributes || s.tags || s.attrs);
    const ctxt = s.context && typeof s.context === "object" ? s.context : {};
    const start = ns(first(s, ["startTimeUnixNano", "start_time_unix_nano"]), "ns") ?? ns(s.start_ms, "ms") ??
      ns(first(s, ["startTime", "start_time", "timestamp", "start"]), "auto");
    let end = ns(first(s, ["endTimeUnixNano", "end_time_unix_nano"]), "ns") ?? ns(s.end_ms, "ms") ?? ns(first(s, ["endTime", "end_time", "end"]), "auto");
    if (end == null && start != null) {
      const ms = first(s, ["duration_ms", "ms", "latency_ms"]);
      if (ms != null) end = start + ns(ms, "ms");
      else if (s.duration != null) end = start + ns(s.duration, typeof s.duration === "string" ? "ns" : "us");  // Jaeger: µs
    }
    const ref = (s.references || []).find((r) => /child_of/i.test(r.refType || r.ref_type || ""));
    let parent = first(s, ["parentSpanId", "parent_span_id", "parentSpanID", "parent_id", "parentId"]) ?? (ref && (ref.spanID || ref.span_id));
    if (parent == null && s.parent != null) parent = typeof s.parent === "number" ? `#${s.parent}` : typeof s.parent === "object" ? s.parent.span_id : s.parent;
    if (parent == null && ctxt.parent_id) parent = ctxt.parent_id;
    const name = String(first(s, ["name", "operationName", "operation_name", "span_name"]) ?? `span ${i + 1}`);
    return { id: String(first(s, ["spanId", "span_id", "spanID", "id"]) ?? ctxt.span_id ?? `#${i}`), parent: parent == null || parent === "" ? null : String(parent),
      trace: String(first(s, ["traceId", "trace_id", "traceID"]) ?? ctxt.trace_id ?? ""), name, start, end, err: failed(s, a), msg: why(s, a), a, raw: s };
  }

  // ---- the shapes people paste --------------------------------------------------------------------------------
  function otlpSpans(doc) {  // ExportTraceServiceRequest: resourceSpans → scopeSpans (or instrumentationLibrarySpans) → spans
    if (Array.isArray(doc)) return doc.flatMap((d) => (d && typeof d === "object" && !Array.isArray(d) ? otlpSpans(d) : []));  // a list of exports
    const out = [];
    for (const rs of doc.resourceSpans || doc.resource_spans || [])
      for (const ss of rs.scopeSpans || rs.scope_spans || rs.instrumentationLibrarySpans || [])
        for (const s of ss.spans || []) out.push(s);
    return out;
  }
  const isPenny = (o) => o && typeof o === "object" && !Array.isArray(o) && Array.isArray(o.spans) && o.spans.length > 0 &&
    o.spans.every((s) => s && typeof s.kind === "string" && "start_ms" in s && "ms" in s) && ("input" in o || "message" in o);
  const spanLike = (s) => s && typeof s === "object" && ("startTimeUnixNano" in s || "start_ms" in s || "startTime" in s || "start_time" in s);

  function shapes(text) {  // → { kind: "otlp" | "list" | "penny", items }
    const whole = parse(text);
    const docs = whole !== undefined ? [whole] : text.split(/\r?\n/).filter((l) => l.trim()).map((l, n) => {
      const j = parse(l);
      if (j === undefined) {
        const e = (() => { try { JSON.parse(text); } catch (x) { return x.message; } return ""; })();
        throw new Error(`That isn't JSON${n ? `: line ${n + 1} doesn't read` : ""}. ${e}`.trim());
      }
      return j;
    });
    const pennies = docs.filter(isPenny);
    if (pennies.length) return { kind: "penny", items: pennies };
    const otlp = docs.flatMap((d) => (d && typeof d === "object" ? otlpSpans(d) : []));
    if (otlp.length) return { kind: "otlp", items: otlp };
    const list = docs.flatMap((d) => (Array.isArray(d) ? d : d && Array.isArray(d.spans) ? d.spans
      : d && Array.isArray(d.data) ? d.data.flatMap((t) => t.spans || []) : d && Array.isArray(d.batch) ? d.batch : spanLike(d) ? [d] : []));
    if (list.filter(spanLike).length) return { kind: "list", items: list.filter(spanLike) };
    return null;
  }

  // ---- Penny's own rows: the run shape already, once cut short like workshop/trace_sim.py's trim() -----------
  function summary(res) {
    if (!res || typeof res !== "object") return "";
    if ("error" in res) return String(res.error).split(";")[0];
    for (const [k, one, many] of [["orders", "order", "orders"], ["results", "help section", "help sections"], ["products", "product", "products"], ["items", "item in the cart", "items in the cart"]])
      if (Array.isArray(res[k])) return plural(res[k].length, one, many);
    if (res.credited) return `$${res.amount || 0} credited`;
    if (res.waiting_for_a_person) return "waiting for a person";
    return "shown" in res ? "page opened" : "";
  }
  const KIND = { llm: "LLM", tool: "TOOL", guardrail: "GUARDRAIL", context: "CHAIN", error: "LLM" };
  function fromPenny(o) {
    const spans = o.spans.slice(0, MAX_SPANS).map((s) => {
      const out = { kind: s.kind, name: String(s.name ?? ""), start_ms: Number(s.start_ms) || 0, ms: Math.max(0, Number(s.ms) || 0) };
      if (s.kind === "llm") {
        Object.assign(out, { step: s.step, model: s.model || "", input_tokens: Number(s.input_tokens) || 0, output_tokens: Number(s.output_tokens) || 0,
          finish_reason: s.finish_reason || "", text: cut(s.text || "", TEXT),
          tool_requests: (s.tool_requests || []).map((c) => ({ name: String(c.name), arguments: cut(c.arguments || "{}", ARGS) })) });
      } else if (s.kind === "tool") {
        const res = typeof s.result === "string" ? parse(s.result) : s.result;
        Object.assign(out, { step: s.step, arguments: cut(s.arguments ?? {}, ARGS), result: cut(s.result ?? "", RESULT),
          error: s.error ?? Boolean(res && typeof res === "object" && "error" in res), summary: s.summary ?? summary(res) });
      } else if (s.kind === "context") {
        for (const k of ["system_prompt_chars", "history_messages", "tools_offered", "skills", "added_chars"]) if (k in s) out[k] = s[k];
      } else if (s.kind === "error") out.error = "the model call failed";
      else for (const [k, v] of Object.entries(s)) if (!["kind", "name", "start_ms", "ms", "at_ms"].includes(k)) out[k] = typeof v === "string" ? cut(v, 200) : v;
      return out;
    });
    const llm = spans.filter((s) => s.kind === "llm"), end = Math.max(Number(o.duration_ms) || 0, ...spans.map((s) => s.start_ms + s.ms), 1);
    const run = { trace_id: String(o.trace_id || ""), message: cut(o.input ?? o.message ?? "", TEXT), answer: cut(o.answer || "", 1200), model: o.model || "",
      outcome: o.outcome || "", duration_ms: end, input_tokens: Number(o.input_tokens) || llm.reduce((x, s) => x + s.input_tokens, 0),
      output_tokens: Number(o.output_tokens) || llm.reduce((x, s) => x + s.output_tokens, 0),
      tools_called: spans.filter((s) => s.kind === "tool").map((s) => s.name), spans, pasted: true, penny: true };
    run.otel = Array.isArray(o.otel) && o.otel.length === spans.length + 1 ? o.otel : [
      { name: "penny.turn", kind: "AGENT", parent: null, start_ms: 0, end_ms: end, status: run.outcome === "llm_error" ? "ERROR" : "OK",
        attributes: { "openinference.span.kind": "AGENT", "input.value": run.message, "output.value": cut(run.answer, ATTR),
          "llm.token_count.prompt": run.input_tokens, "llm.token_count.completion": run.output_tokens } },
      ...spans.map((s) => ({ name: `${s.kind} ${s.name}`.trim(), kind: KIND[s.kind] || "CHAIN", parent: 0, start_ms: s.start_ms, end_ms: s.start_ms + s.ms,
        status: s.kind === "error" || s.error === true ? "ERROR" : "OK", attributes: { "openinference.span.kind": KIND[s.kind] || "CHAIN",
          ...(s.kind === "llm" ? { "llm.model_name": s.model, "llm.token_count.prompt": s.input_tokens, "llm.token_count.completion": s.output_tokens } : {}),
          ...(s.kind === "tool" ? { "tool.name": s.name, "input.value": s.arguments, "output.value": s.result } : {}) } }))];
    return run;
  }

  // ---- any other agent's spans: one turn, its root first ----------------------------------------------------
  const num = (a, keys) => Number(first(a, keys)) || 0;
  const IN = ["llm.token_count.prompt", "gen_ai.usage.input_tokens", "gen_ai.usage.prompt_tokens", "llm.usage.prompt_tokens"];
  const OUT = ["llm.token_count.completion", "gen_ai.usage.output_tokens", "gen_ai.usage.completion_tokens", "llm.usage.completion_tokens"];
  function fromSpans(raw, notes) {
    let all = raw.map(norm).filter((s) => s.start != null);
    if (!all.length) throw new Error("Those spans have no start times, so there's nothing to draw. Each span needs startTimeUnixNano and endTimeUnixNano (or start_ms and end_ms).");
    const traces = [...new Set(all.map((s) => s.trace))];
    if (traces.length > 1) {
      all = all.filter((s) => s.trace === traces[0]);
      notes.push(`Your JSON holds ${traces.length} traces; this is the first. Paste one alone to see another.`);
    }
    for (const s of all) if (s.end == null || s.end < s.start) s.end = s.start;
    if (all.length > MAX_SPANS + 1) { notes.push(`It has ${all.length} spans; this shows the first ${MAX_SPANS + 1}.`); }
    // by start; at the same start a parent goes before its child, and siblings keep the order they were written in
    const pos = new Map(all.map((s, i) => [s, i])), byIdAll = new Map(all.map((s) => [s.id, s]));
    const under = (c, p) => { for (let x = c, n = 0; x && n < 50; x = byIdAll.get(x.parent), n++) if (x.parent === p.id) return true; return false; };
    all.sort((x, y) => (x.start < y.start ? -1 : x.start > y.start ? 1 : under(y, x) ? -1 : under(x, y) ? 1 : pos.get(x) - pos.get(y)));
    all = all.slice(0, MAX_SPANS + 1);
    const ids = new Set(all.map((s) => s.id));
    let roots = all.filter((s) => !s.parent || !ids.has(s.parent) || s.parent === s.id);
    const t0 = all.reduce((m, s) => (s.start < m ? s.start : m), all[0].start), t1 = all.reduce((m, s) => (s.end > m ? s.end : m), all[0].end);
    let root;
    if (roots.length === 1 && roots[0].start === t0 && roots[0].end === t1) root = roots[0];
    else {  // several roots, or one that doesn't hold them all: a turn around everything, which the trace didn't record
      root = { id: "#turn", parent: null, name: roots.length === 1 ? roots[0].name : "turn", start: t0, end: t1, err: false, msg: "", a: {}, made: true };
      for (const s of roots) s.parent = "#turn";
      ids.add("#turn");
    }
    roots = null;
    const kids = all.filter((s) => s !== root);
    const ms = (x) => Number((x - t0) / 1000n) / 1000;
    const byId = new Map(all.map((s) => [s.id, s]));
    const depth = (s) => { let d = 0, p = s; while (p && p !== root && d < 8) { p = byId.get(p.parent) || (p.parent === "#turn" ? root : null); d++; } return Math.max(1, d); };
    // the words of the turn: the root's own, else the first model call's question and the last one's answer
    const llmRaw = kids.filter((s) => kindOf(s.name, s.a) === "llm");
    const message = cut(said(root.a, "input", "user") || (llmRaw[0] ? said(llmRaw[0].a, "input", "user") : ""), TEXT);
    const answer = cut(said(root.a, "output", "assistant") || (llmRaw.length ? said(llmRaw[llmRaw.length - 1].a, "output", "assistant") : ""), 1200);
    let call = 0;
    const index = new Map([[root.id, 0]]);
    kids.forEach((s, i) => index.set(s.id, i + 1));
    const spans = kids.map((s) => {
      const a = s.a, k = kindOf(s.name, a), start_ms = ms(s.start), len = Math.max(0, ms(s.end) - start_ms);
      const out = { kind: k === "agent" ? "step" : k, name: s.name, start_ms, ms: len, depth: depth(s), parent_i: (index.get(s.parent) ?? 0) - 1,
        span_kind: String(a["openinference.span.kind"] || a["gen_ai.operation.name"] || (k === "agent" ? "agent" : "")).toLowerCase() };
      if (k === "llm" && s.err) Object.assign(out, { kind: "error", error: cut(s.msg || "the model call failed", 200) });
      else if (k === "llm") {
        const fin = first(a, ["gen_ai.response.finish_reasons", "llm.finish_reason", "gen_ai.response.finish_reason"]);
        Object.assign(out, { call: ++call, label: s.name, model: String(first(a, ["llm.model_name", "gen_ai.response.model", "gen_ai.request.model"]) || ""),
          input_tokens: num(a, IN), output_tokens: num(a, OUT), finish_reason: Array.isArray(fin) ? fin.join(", ") : String(fin || ""),
          text: cut(said(a, "output", "assistant"), TEXT), tool_requests: [] });
      } else if (k === "tool") {
        Object.assign(out, { name: String(first(a, ["tool.name", "gen_ai.tool.name"]) || s.name), arguments: cut(first(a, ["input.value", "gen_ai.tool.call.arguments", "tool.parameters", "input"]) ?? "", ARGS),
          result: cut(first(a, ["output.value", "gen_ai.tool.call.result", "output"]) ?? "", RESULT), error: s.err, summary: s.err ? cut(s.msg || "it failed", 80) : "" });
      } else if (k === "guardrail") {
        const o = parse(String(a["output.value"] || "")) || {};
        Object.assign(out, typeof o === "object" && !Array.isArray(o) ? o : {}, { error: s.err });
        if (out.verdict == null) out.verdict = s.err ? "blocked" : "passed";
      } else {
        const o = s.name === "context build" ? parse(String(a["output.value"] || "")) : undefined;
        if (o && typeof o === "object" && "system_prompt_chars" in o) { out.kind = "context"; Object.assign(out, o); }  // Penny's own spans, pasted back
        else Object.assign(out, { error: s.err, summary: s.err ? cut(s.msg || "it failed", 80) : "",
          attrs: Object.entries(a).slice(0, 14).map(([key, v]) => [key, cut(v, 160)]) });
      }
      return out;
    });
    const llm = spans.filter((s) => s.kind === "llm"), sumOf = (f) => llm.reduce((x, s) => x + s[f], 0);
    const end = ms(root.end);
    const otelOf = (s, parent) => ({ name: s.name, kind: String(s.a["openinference.span.kind"] || s.a["gen_ai.operation.name"] || (s.made ? "AGENT" : "INTERNAL")).toUpperCase(),
      parent, start_ms: ms(s.start), end_ms: ms(s.end), status: s.err ? "ERROR" : "OK",
      attributes: Object.fromEntries(Object.entries(s.a).slice(0, 24).map(([key, v]) => [key, typeof v === "string" ? cut(v, ATTR) : v])) });
    return { trace_id: String(root.trace || (kids[0] && kids[0].trace) || ""), message, answer, model: (llm[0] && llm[0].model) || "",
      outcome: root.err ? "error" : "answered", duration_ms: end, input_tokens: sumOf("input_tokens") || num(root.a, IN), output_tokens: sumOf("output_tokens") || num(root.a, OUT),
      tools_called: spans.filter((s) => s.kind === "tool").map((s) => s.name), spans, pasted: true, made_root: Boolean(root.made),
      otel: [otelOf(root, null), ...kids.map((s) => otelOf(s, index.get(s.parent) ?? 0))] };
  }

  const NAMES = { otlp: "OpenTelemetry JSON", list: "a list of spans", penny: "one of Penny's traces" };
  function readTrace(text) {
    text = String(text || "").trim();
    if (!text) throw new Error("Paste a trace first, or press Try an example.");
    if (text.length > MAX_TEXT) throw new Error("That's over 5 MB. Paste one trace.");
    const got = shapes(text);
    if (!got) throw new Error("No spans in that JSON. Paste OpenTelemetry JSON (it starts with \"resourceSpans\"), a list of spans, or one of Penny's traces.");
    const notes = [];
    let run;
    if (got.kind === "penny") {
      if (got.items.length > 1) notes.push(`It holds ${got.items.length} of Penny's traces; this is the last, the newest.`);
      run = fromPenny(got.items[got.items.length - 1]);
    } else run = fromSpans(got.items, notes);
    const n = run.spans.length + (run.made_root ? 0 : 1), calls = run.spans.filter((s) => s.kind === "llm").length;
    const tools = run.spans.filter((s) => s.kind === "tool").length, bad = run.spans.filter((s) => s.kind === "error" || s.error === true).length;
    const read = `Read ${plural(n, "span")} of ${NAMES[got.kind]}: ${plural(calls, "model call")}, ${plural(tools, "tool")}` +
      `${bad ? `, ${bad} failed` : ""}.${notes.length ? ` ${notes.join(" ")}` : ""}`;
    return { run, read };
  }

  // The example: a made-up trip agent's turn in OpenTelemetry's own JSON, with the GenAI attributes. Its first flight
  // search fails, and a second wait, which no span covers, sits before the retry.
  const t = (ms) => String(1765900800000000000n + BigInt(ms) * 1000000n);
  const sv = (k, v) => ({ key: k, value: typeof v === "number" ? { intValue: String(v) } : { stringValue: v } });
  const sp = (id, name, a, b, at, err) => ({ traceId: "5b8efff798038103d269b633813fc60c", spanId: id, ...(id === "a1" ? {} : { parentSpanId: "a1" }), name,
    startTimeUnixNano: t(a), endTimeUnixNano: t(b), attributes: at, status: err ? { code: 2, message: err } : { code: 1 } });
  readTrace.example = JSON.stringify({ resourceSpans: [{ resource: { attributes: [sv("service.name", "trip-agent")] }, scopeSpans: [{ scope: { name: "trip-agent" }, spans: [
    sp("a1", "invoke_agent trip_agent", 0, 5310, [sv("gen_ai.operation.name", "invoke_agent"), sv("gen_ai.agent.name", "trip_agent"),
      sv("input.value", "Find me a flight to Lisbon on Friday"), sv("output.value", "There's a 9:40 flight to Lisbon on Friday for $212. Want me to hold a seat?")]),
    sp("b2", "chat gpt-6-luna", 10, 1250, [sv("gen_ai.operation.name", "chat"), sv("gen_ai.request.model", "gpt-6-luna"),
      sv("gen_ai.usage.input_tokens", 1840), sv("gen_ai.usage.output_tokens", 22)]),
    sp("c3", "execute_tool search_flights", 1260, 1640, [sv("gen_ai.operation.name", "execute_tool"), sv("gen_ai.tool.name", "search_flights"),
      sv("input.value", "{\"to\": \"LIS\", \"day\": \"Friday\"}")], "429 Too Many Requests"),
    sp("d4", "execute_tool search_flights", 2650, 2900, [sv("gen_ai.operation.name", "execute_tool"), sv("gen_ai.tool.name", "search_flights"),
      sv("input.value", "{\"to\": \"LIS\", \"day\": \"Friday\"}"), sv("output.value", "{\"flights\": 3, \"cheapest\": \"9:40, $212\"}")]),
    sp("e5", "chat gpt-6-luna", 2910, 5300, [sv("gen_ai.operation.name", "chat"), sv("gen_ai.request.model", "gpt-6-luna"),
      sv("gen_ai.usage.input_tokens", 2310), sv("gen_ai.usage.output_tokens", 64),
      sv("output.value", "There's a 9:40 flight to Lisbon on Friday for $212. Want me to hold a seat?")]),
  ] }] }] }, null, 2);

  globalThis.readTrace = readTrace;
})();
