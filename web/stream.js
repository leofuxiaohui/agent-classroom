// An answer that comes as it's made (server.py, live()), so nobody waits in silence. The server sends lines of JSON:
// Penny's steps while she works ({step: "list_my_orders"}), Kai's words as he writes them ({text}, or {reset} when
// they were only a lead-in to a search), then {done: the answer}, or {error, status} if it went wrong on the way.
// Live.read(response, on) calls on() for each line before the end and gives back the answer. A plain JSON answer
// (a hand-off, or a test's stand-in) is the answer itself. Live.step(tool) says a step in words for the chat.
window.Live = (() => {
  async function read(r, on) {
    if (!/ndjson/.test(r.headers.get("content-type") || "")) return r.json();
    const reader = r.body.getReader(), text = new TextDecoder();
    let buf = "";
    for (;;) {
      const { value, done } = await reader.read();
      buf += text.decode(value || new Uint8Array(), { stream: !done });
      let nl;
      while ((nl = buf.indexOf("\n")) >= 0) {
        const line = buf.slice(0, nl).trim();
        buf = buf.slice(nl + 1);
        if (!line) continue;
        const ev = JSON.parse(line);
        if ("done" in ev) return ev.done;
        if (ev.error) throw Object.assign(new Error(ev.error), { status: ev.status });
        on?.(ev);
      }
      if (done) throw new Error("the answer stopped halfway");
    }
  }
  // What Penny is doing, from the tool she asked for (agent/tools.py): the words after her name, and a pose for it.
  const STEPS = {
    list_my_orders: ["is looking up your orders", "binoculars"], lookup_order: ["is looking up the order", "binoculars"],
    search_help_center: ["is reading the help center", "reading"], search_products: ["is searching the shop", "laptop"],
    show_page: ["is finding the page", "laptop"], start_return: ["is starting the return", "laptop"],
    request_credit: ["is asking about a credit", "laptop"], handoff_to_human: ["is getting you a person", "glance"],
    add_to_cart: ["is updating your cart", "laptop"], remove_from_cart: ["is updating your cart", "laptop"],
    set_cart_quantity: ["is updating your cart", "laptop"], view_cart: ["is checking your cart", "laptop"],
    use_skill: ["is reading her notes", "reading"],
  };
  const step = (tool) => STEPS[tool] || ["is working", "laptop"];
  return { read, step };
})();
