// What a model call was sent, for its card on /tools/trace (trace.js). The model remembers nothing between calls, so
// Penny's loop (agent/loop.py, run_turn) sends it the whole chat every time: her prompt, the customer's message, then
// for each call before this one the tools it asked for and what each sent back. A trace keeps those pieces as spans;
// sentTo puts them back in the order the call read them, and marks what is new since the call before.
// A pasted trace is someone else's agent: its loop is unknown, so it gets nothing (null).
(() => {
  function sentTo(run, i) {
    const spans = run.spans || [], me = spans[i];
    if (!me || me.kind !== "llm" || run.pasted) return null;
    const build = spans.find((s) => s.kind === "context" && s.name === "build") || spans.find((s) => s.kind === "context") || {};
    const calls = spans.slice(0, i).filter((s) => s.kind === "llm");
    const prev = calls.length ? calls[calls.length - 1] : null, prevAt = prev ? spans.indexOf(prev) : -1;
    // a skill the model loaded joins the prompt for the calls after it (a "skill" context span says how much)
    const skills = (to) => spans.slice(0, to).filter((s) => s.kind === "context" && s.name === "skill");
    const chars = (to) => (build.system_prompt_chars || 0) + skills(to).reduce((a, s) => a + (s.added_chars || 0), 0);
    const rows = [];
    let n = 1;
    const add = (row, count = 1) => { rows.push({ ...row, n, count }); n += count; };
    const grew = prev ? chars(i) - chars(prevAt) : 0;
    add({ role: "system", chars: chars(i), tools: (build.tools_offered || []).length, isNew: grew > 0, added: grew,
      skills: prev ? skills(i).filter((s) => spans.indexOf(s) > prevAt).flatMap((s) => s.skills || []) : [] });
    if (build.history_messages > 0) add({ role: "history", isNew: false }, build.history_messages);
    add({ role: "user", text: run.message || "", isNew: false });
    for (const k of calls) {
      const at = spans.indexOf(k);
      const ran = spans.slice(at + 1, i).filter((s) => s.kind === "tool" && s.step === k.step);
      if (!ran.length) continue;  // a call that answered, or the last one before a failure: nothing of it was sent on
      // The orders guardrail can drop the model's draft and ask for list_my_orders itself: the call asked for no tool.
      const by = (k.tool_requests || []).length ? "model" : "guardrail";
      const isNew = at >= prevAt;
      add({ role: "assistant", call: k.step, by, asks: ran.map((s) => ({ name: s.name, arguments: s.arguments || "{}" })), isNew });
      for (const s of ran) add({ role: "tool", name: s.name, result: s.result || "", summary: s.summary || "", error: !!s.error, span: spans.indexOf(s), isNew });
    }
    return { call: me.step, input_tokens: me.input_tokens || 0, messages: n - 1, rows,
      prev: prev ? { call: prev.step, input_tokens: prev.input_tokens || 0, newFrom: rows.findIndex((r) => r.isNew && r.role !== "system") } : null };
  }
  globalThis.sentTo = sentTo;
})();
