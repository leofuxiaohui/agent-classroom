// Who's who on the store: the four customers in the CRM (data/orders.json), each always the same person with the same
// orders, in every unit. Riley Park is you on the store; Maya, Jordan and Sam are other customers. A customer the CRM
// doesn't have is "a customer" in a lesson, never one of these names.
// The data is WHOS_WHO in workshop/story.py, sent as PATH.who; it's drawn in the story on Your progress (/you).
// tests/test_whos_who.py checks the lines against the CRM.
(() => {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  window.whosWho = (list, { heading = "h2" } = {}) => {
    if (!list || !list.length) return "";
    const tile = (c) => `<li class="ww-c${c.you ? " ww-you" : ""}">
      <img src="/static/art/${esc(window.skinArt ? window.skinArt(c.art) : c.art)}" alt="" width="40" height="40">
      <div><span class="ww-top"><b>${esc(c.name)}</b>${c.you ? `<span class="ww-tag">You</span>` : ""}<small>${c.orders.map(esc).join(" · ")}</small></span>
        <p>${esc(c.line)}</p></div></li>`;
    return `<section class="ww" aria-labelledby="ww-h"><${heading} id="ww-h">Who's who on the store</${heading}>
      <p class="ww-sub">The same ${list.length} customers in every unit. On the store, you're ${esc(list.find((c) => c.you)?.name.split(" ")[0] || "the first")}. Portraits made with AI.</p>
      <ul class="ww-list">${list.map(tile).join("")}</ul></section>`;
  };
})();
