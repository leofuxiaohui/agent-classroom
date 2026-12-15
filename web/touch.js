// On a touch screen the pages say "tap", not "click": "Click a row" becomes "Tap a row", here and in anything a
// page draws later (a lesson's Try it, a trace's hint). Words in code (<code>, <pre>, <kbd>), in boxes you type in and
// in words quoted from a help article (a chunk in a <blockquote>, .ls-quoted: the air fryer's drawer "clicks") stay as
// they are, and so does "right-click". With a mouse nothing changes.
(() => {
  if (!matchMedia("(hover: none) and (pointer: coarse)").matches) return;
  const WORD = /(?<!right-)\b([Cc])lick(s|ed|ing)?\b/g;
  const ends = { s: "s", ed: "ped", ing: "ping" };
  const tap = (s) => s.replace(WORD, (_, c, end) => `${c === "C" ? "T" : "t"}ap${end ? ends[end] : ""}`);
  const SKIP = "script, style, code, pre, kbd, textarea, input, [contenteditable], blockquote, .ls-quoted";
  function fix(root) {
    if (root.nodeType === 3) { if (!root.parentElement?.closest(SKIP) && WORD.test(root.data)) root.data = tap(root.data); WORD.lastIndex = 0; return; }
    if (root.nodeType !== 1 || root.closest(SKIP)) return;
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let t; (t = walk.nextNode());) {
      if (WORD.test(t.data) && !t.parentElement.closest(SKIP)) t.data = tap(t.data);
      WORD.lastIndex = 0;
    }
    root.querySelectorAll?.("[placeholder]").forEach((el) => { if (/click/i.test(el.placeholder)) el.placeholder = tap(el.placeholder); });
  }
  // Once "click" is gone a node doesn't match again, so fixing what changed can't loop.
  const seen = new MutationObserver((all) => all.forEach((m) => m.type === "characterData" ? fix(m.target) : m.addedNodes.forEach(fix)));
  const start = () => { fix(document.body); seen.observe(document.body, { childList: true, subtree: true, characterData: true }); };
  document.body ? start() : addEventListener("DOMContentLoaded", start);
})();
