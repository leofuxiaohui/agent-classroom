// A panel that fills a phone's screen: Penny's chat (web/widget.js), Kai's panel (web/kai.js) and the Traces filters.
// This is a website, not an app, so the browser owns two things a phone app would handle itself:
// - The Back button. Opening a panel adds a step to the browser's history, so Back closes the panel instead of
//   leaving the page, the way people expect on a phone. Closing it with ✕ takes that step off again.
// - The keyboard. Safari doesn't shrink the page when the keyboard comes up: it slides the page up under it. So while
//   a panel is open it is sized to the part of the screen you can still see (visualViewport), and its header, ✕ and
//   send button stay on screen. The page under the panel doesn't scroll.
// A sheet that rises from the bottom (the Traces filters) passes full: false. Back still closes it, but it keeps its
// own height and the page stays visible, dimmed, behind it.
// On a wider screen none of this happens: the panels float beside the page, and Back leaves the page as usual.
window.Sheet = (() => {
  const vv = window.visualViewport;
  let top = null;  // the panel open now: { name, el, close, full }

  const covers = (media) => matchMedia(media).matches;  // does a panel with this breakpoint fill the screen?
  function fit() {
    if (!top?.full || !vv) return;
    top.el.style.top = `${vv.offsetTop}px`;
    top.el.style.height = `${vv.height}px`;
  }
  vv?.addEventListener("resize", fit);
  vv?.addEventListener("scroll", fit);
  function release(t) {
    t.el.style.top = t.el.style.height = "";
    document.documentElement.classList.remove("sheet-open", "sheet-full");
  }

  // Back: our step came off the history, so the panel on top closes.
  addEventListener("popstate", () => {
    if (!top || history.state?.sheet === top.name) return;
    const t = top;
    top = null;
    release(t);
    t.close();
  });

  // A panel opened. name: a short id; el: the panel; close(): how its page closes it; media: when it covers the page;
  // full: it fills the screen (false for a bottom sheet).
  function open({ name, el, close, media, full = true }) {
    if (!covers(media) || top?.name === name) return;
    const step = { ...(history.state || {}), sheet: name };
    if (top) {  // one at a time: the new panel takes over the open one's step
      const t = top;
      top = null;
      release(t);
      t.close();
      history.replaceState(step, "");
    } else if (history.state?.sheet !== name) history.pushState(step, "");  // already there after a reload, or Back from another page
    top = { name, el, close, full };
    document.documentElement.classList.add("sheet-open");
    document.documentElement.classList.toggle("sheet-full", full);
    fit();
  }
  // The page closed it itself (✕, Escape): take our step off the history too.
  function shut(name) {
    if (top?.name !== name) return;
    const t = top;
    top = null;
    release(t);
    if (history.state?.sheet === name) history.back();
  }
  return { open, shut, covers };
})();
