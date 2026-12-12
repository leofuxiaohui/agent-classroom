// A trace as a waterfall: one row per span, each bar placed where the step started and as long as it took.
// The same drawing on the Traces page and in Unit 8. Waterfall.html(trace) returns the HTML;
// a row has data-span="<index in trace.spans>", so a page can open that span's details on click.
// Spans carry start_ms (when the step began) and ms (how long it took). Older traces have only at_ms
// (when it ended), so a model call's start is worked out from its latency.
// html(trace, { hint }) takes an optional hint(span, i): a few grey words under a row's name, saying what it did (Unit 8 Lesson 1).
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const secs = (ms) => (ms >= 1000 ? `${(ms / 1000).toFixed(1)} s` : `${ms} ms`);
  const LABEL = { context: "context", llm: "model call", tool: "tool", guardrail: "guardrail", error: "error" };
  // Who ran the step, in the Agent page's names and colors: the model, which can answer differently each time, or your
  // code, which runs the same way every time. An error is neither: the loop caught a failure, so its pill is red.
  const WHO = { llm: "model", context: "code", tool: "code", guardrail: "code" };
  const pill = (kind) => (WHO[kind] ? "wf-who " + WHO[kind] : kind === "error" ? "wf-who err" : "");
  const WHO_NAME = { model: "the model", code: "runs in your code" };
  const KEY = `<p class="wf-key"><span><b class="wf-who model">The model</b> can answer differently each time</span>
    <span><b class="wf-who code">Runs in your code</b> the same way every time</span></p>`;

  function timing(s) {
    const ms = s.ms ?? s.latency_ms ?? 0;
    const start = s.start_ms ?? Math.max(0, (s.at_ms ?? 0) - ms);
    return { start, ms };
  }

  // What to write after the bar: the one fact you'd look for first.
  function note(s) {
    if (s.kind === "llm") return `${(s.input_tokens || 0).toLocaleString()} tokens in / ${(s.output_tokens || 0).toLocaleString()} out${s.tool_requests?.length ? " → asks for " + s.tool_requests.map((r) => r.name).join(", ") : ""}`;
    if (s.kind === "tool") return s.result?.error ? `error: ${s.result.error}` : s.result?.not_found ? "not found" : "";
    if (s.kind === "guardrail") return s.allowed === false ? `blocked: ${s.reason}` : s.allowed ? "allowed" : s.found?.length ? `found ${s.found.join(", ")}` : s.action || "";
    if (s.kind === "error") return s.error || "";
    if (s.kind === "context") return `${(s.tools_offered || []).length} tools offered`;
    return "";
  }

  function html(t, { open = -1, hint } = {}) {
    const spans = t.spans || [];
    const total = Math.max(t.duration_ms || 0, ...spans.map((s) => { const { start, ms } = timing(s); return start + ms; }), 1);
    const rows = spans.map((s, i) => {
      const { start, ms } = timing(s);
      const left = (100 * start) / total, width = Math.max((100 * ms) / total, 0.6);
      // The label goes after the bar if there's room, else before it, else inside it.
      const end = left + width;
      const place = end <= 62 ? "after" : left >= 38 ? "before" : "inside";
      const pos = place === "after" ? `left:${end.toFixed(2)}%` : place === "before" ? `right:${(100 - left).toFixed(2)}%` : `left:${left.toFixed(2)}%`;
      const room = place === "after" ? 100 - end : place === "before" ? left : 100 - left;  // a long note is cut, not run off the edge
      const who = WHO[s.kind];
      return `<div class="wf-row ${s.kind} ${i === open ? "open" : ""}" data-span="${i}" role="button" tabindex="0" aria-label="${esc(LABEL[s.kind] || s.kind)} ${esc(s.name)}, ${secs(ms)}${who ? ", " + WHO_NAME[who] : ""}">
        <div class="wf-name"><span class="wf-kind${pill(s.kind) ? " " + pill(s.kind) : ""}">${esc(LABEL[s.kind] || s.kind)}</span>${esc(s.name).replace(/([_.])/g, "$1<wbr>")}${hint?.(s, i) ? `<small class="wf-hint">${esc(hint(s, i))}</small>` : ""}</div>
        <div class="wf-track"><i style="left:${left.toFixed(2)}%;width:${width.toFixed(2)}%"></i>
          <span class="wf-ms ${place}" style="${pos};max-width:calc(${room.toFixed(2)}% - 8px)" title="${esc(note(s))}">${ms ? secs(ms) : "0 ms"}<small>${esc(note(s))}</small></span></div></div>`;
    }).join("");
    return `<div class="wf" role="list">${KEY}<div class="wf-axis"><span>0</span><span>${total >= 10 ? secs(Math.round(total / 2)) : ""}</span><span>${secs(total)}</span></div>${rows}</div>`;
  }

  window.Waterfall = { html, timing, note, secs, WHO, pill, LABEL };
})();
