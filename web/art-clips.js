// The Art page's cards show what each piece does, in motion (the owner, 2026-12-20: "Clips that play"), and the Tools
// page's what each tool does. Each card has three short clips (CLIPS in workshop/art.py and workshop/free_tools.py) and a label for each over its picture. Point at a card on a laptop, or
// have it on screen on a phone, and its clips play in turn over the picture; move away and the picture is back. A
// label jumps to its clip. With less motion nothing plays by itself, and a label shows its clip's still instead. With
// Save-Data on, a phone waits for a tap. A clip is fetched only when it's about to play, once.
(() => {
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const hover = matchMedia("(hover: hover) and (pointer: fine)");
  const save = !!navigator.connection?.saveData;
  const blobs = new Map();  // clip URL -> Promise<Blob>
  const load = (url) => {
    if (!blobs.has(url)) blobs.set(url, fetch(url).then((r) => (r.ok ? r.blob() : Promise.reject(r.status))));
    return blobs.get(url);
  };

  for (const li of document.querySelectorAll(".bl-art .bl-grid > li")) {
    const tabs = [...li.querySelectorAll(".ac-tabs button")];
    const layer = li.querySelector(".ac-clip");
    if (!tabs.length || !layer) continue;
    const fg = layer.querySelector(".ac-fg"), bg = layer.querySelector(".ac-bg");
    let on = -1, timer = 0, run = 0, url = "", playing = false;

    function show(i) {  // clip i over the picture; while the card plays, the next one follows when it ends
      clearTimeout(timer);
      const b = tabs[i], id = ++run;
      on = i;
      tabs.forEach((t, j) => t.setAttribute("aria-pressed", String(j === i)));
      bg.src = b.dataset.still;
      layer.hidden = false;
      if (still.matches) { fg.src = b.dataset.still; return; }
      load(b.dataset.clip).then((blob) => {
        if (id !== run) return;  // another clip was picked while this one loaded
        // A new address starts an animated picture again from its first frame, even the same clip.
        URL.revokeObjectURL(url);
        fg.src = url = URL.createObjectURL(blob);
        if (playing) {
          load(tabs[(i + 1) % tabs.length].dataset.clip).catch(() => {});  // the next one, ready when it's due
          timer = setTimeout(() => show((i + 1) % tabs.length), +b.dataset.ms || 6000);
        }
      }, () => { if (id === run) fg.src = b.dataset.still; });
    }
    function stop() {  // the picture again
      playing = false;
      clearTimeout(timer);
      run++;
      on = -1;
      layer.hidden = true;
      fg.removeAttribute("src");
      tabs.forEach((t) => t.setAttribute("aria-pressed", "false"));
    }
    function play() {
      if (still.matches || playing) return;
      playing = true;
      show(on < 0 ? 0 : on);
    }

    tabs.forEach((t, i) => t.addEventListener("click", () => {
      if (still.matches && on === i) return stop();  // less motion: the pressed label puts the picture back
      if (!still.matches) playing = true;  // a tap starts it on a phone too, Save-Data or not
      show(i);
    }));
    if (hover.matches) {
      li.addEventListener("mouseenter", play);
      li.addEventListener("mouseleave", stop);
      li.addEventListener("focusin", play);
      li.addEventListener("focusout", (e) => { if (!li.contains(e.relatedTarget) && !li.matches(":hover")) stop(); });
    } else if (!save) {
      new IntersectionObserver(([e]) => (e.isIntersecting ? play() : stop()), { threshold: 0.6 }).observe(li);
    }
    still.addEventListener("change", stop);
  }
})();
