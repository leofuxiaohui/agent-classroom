// Share, on a blog post (by the byline and after the Try it card) and on a finished unit's end screen. A phone opens
// its own share sheet, which holds every app it has. A laptop opens a menu of the certificate's set: Copy link, Post
// on LinkedIn, Post on X, Post on Bluesky. Each is a plain link to that site's own share page, so no script of theirs
// runs on ours, and a post shows its share picture there (web/og, scripts/make_og.py). The blog inlines this file
// (seo.SHARE_JS); a unit page loads it (server.py). seo.share_links draws the same links for the post's end row.
// A page may add its own items at the top (opt.more: [{icon, label, run}], the Gesture Tree's Save picture): then a
// phone opens the menu too, with Share link… for its sheet.
(() => {
  if (window.Share) return;
  const enc = encodeURIComponent;
  // The phone's sheet only on a touch screen: a laptop's browser may have one too, but its menu is the better pick there
  const sys = () => !!navigator.share && matchMedia("(pointer: coarse)").matches;
  const svg = (d) => `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="${d}"/></svg>`;
  const ICON = {
    copy: svg("M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"),
    li: '<span class="sh-in" aria-hidden="true">in</span>', x: '<b class="sh-gl" aria-hidden="true">𝕏</b>',
    bsky: '<span class="sh-gl" aria-hidden="true">🦋</span>',
    sheet: svg("M12 15V4m-4 4 4-4 4 4M6 12v7h12v-7"),
  };
  // With words drafted (a finished unit), each post starts with them; a post's own link has only its title.
  function links({ url, title, text }) {
    const say = text || title;
    return [
      ["li", "Post on LinkedIn", text ? `https://www.linkedin.com/feed/?shareActive=true&text=${enc(`${text} ${url}`)}`
        : `https://www.linkedin.com/sharing/share-offsite/?url=${enc(url)}`],
      ["x", "Post on X", `https://x.com/intent/post?text=${enc(say)}&url=${enc(url)}`],
      ["bsky", "Post on Bluesky", `https://bsky.app/intent/compose?text=${enc(`${say} ${url}`)}`],
    ];
  }
  const css = document.createElement("style");
  css.textContent = `
.sh-pop { position: absolute; z-index: 60; min-width: 210px; padding: 6px; margin: 0; background: #fff; color: var(--ink, #1f1f27);
  border: 2px solid var(--ink, #1f1f27); border-radius: 12px; box-shadow: 4px 4px 0 var(--ink, #1f1f27); box-sizing: border-box; }
.sh-pop [role=menuitem] { display: flex; align-items: center; gap: 10px; width: 100%; min-height: 42px; padding: 0 10px; border: 0;
  border-radius: 8px; background: none; color: inherit; text-decoration: none; font: 600 15px/1.2 system-ui, sans-serif; text-align: left;
  cursor: pointer; box-sizing: border-box; }
.sh-pop [role=menuitem]:hover, .sh-pop [role=menuitem]:focus-visible { background: #eef7f4; outline: none; }
.sh-pop [role=menuitem]:focus-visible { box-shadow: inset 0 0 0 2px var(--ink, #1f1f27); }
.sh-pop svg { width: 16px; height: 16px; flex: none; }
.sh-in { display: inline-grid; place-items: center; width: 18px; height: 18px; flex: none; border-radius: 3px; background: #0a66c2; color: #fff;
  font: 800 12px/1 system-ui, sans-serif; }
.sh-gl { display: inline-block; width: 18px; flex: none; text-align: center; font-size: 16px; font-weight: 700; }
.sh-pop .sh-ic { display: inline-grid; place-items: center; width: 18px; flex: none; }`;
  document.head.append(css);

  // Short links (workshop/links.py): a link that carries what it shares (a Gesture Tree's colors and words after the #,
  // the ROI calculator's numbers after the ?) is shared as agentclassroom.dev/s/<8 letters> (the owner, 2026-12-20:
  // "apply this rule for all the share links in our site"). The tree's own repo blanks SHORT (scripts/art_export.py), and
  // a link the site can't shorten is shared as it is. short() starts it; now() is the short one if it's back already.
  const SHORT = "/api/link";
  const made = new Map(), ready = new Map();
  function short(url) {
    let u;
    try { u = new URL(url, location.href); } catch { return Promise.resolve(url); }
    if (!SHORT || !/^https?:$/.test(location.protocol) || u.origin !== location.origin || !(u.hash || u.search)) return Promise.resolve(url);
    if (!made.has(url)) made.set(url, fetch(SHORT, { method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ url: u.pathname + u.search + u.hash }) })
      .then((r) => r.ok ? r.json() : Promise.reject(Error(r.status)))
      .then((j) => { const s = location.origin + j.url; ready.set(url, s); return s; })
      .catch(() => url));
    return made.get(url);
  }
  const now = (url) => ready.get(url) || url;

  async function copy(url, el, done) {
    const was = el.innerHTML;
    // Copy waits a moment for the short link, then takes whichever is there.
    url = await Promise.race([short(url), new Promise((go) => setTimeout(() => go(now(url)), 1500))]);
    try { await navigator.clipboard.writeText(url); el.innerHTML = `${ICON.copy}✓ Link copied`; }
    catch { el.textContent = "Couldn't copy: the link is in the address bar"; }
    setTimeout(() => { el.innerHTML = was; done?.(); }, 1400);
  }

  let open = null;  // { btn, pop }
  function close(focus) {
    if (!open) return;
    const { btn, pop } = open; open = null;
    pop.remove(); btn.setAttribute("aria-expanded", "false");
    document.removeEventListener("pointerdown", outside, true);
    if (focus) btn.focus();
  }
  function outside(e) { if (open && !open.pop.contains(e.target) && !open.btn.contains(e.target)) close(false); }

  function menu(btn, opt) {
    const pop = document.createElement("div");
    pop.className = "sh-pop"; pop.setAttribute("role", "menu"); pop.setAttribute("aria-label", "Share");
    const more = opt.more || [];
    pop.innerHTML = more.map((m, i) => `<button type="button" role="menuitem" data-more="${i}"><span class="sh-ic">${m.icon}</span>${m.label}</button>`).join("")
      + (sys() && more.length ? `<button type="button" role="menuitem" data-sheet><span class="sh-ic">${ICON.sheet}</span>Share link…</button>`
      : `<button type="button" role="menuitem" data-copy><span class="sh-ic">${ICON.copy}</span>Copy link</button>`
      + links(opt).map(([k, label, href]) => `<a role="menuitem" data-to="${k}" href="${href}" target="_blank" rel="noopener nofollow">${ICON[k]}${label}</a>`).join(""));
    document.body.append(pop);
    // The posts' links carry the short link once it's back.
    short(opt.url).then((s) => { if (s !== opt.url && pop.isConnected) for (const [k, , href] of links({ ...opt, url: s })) {
      const a = pop.querySelector(`a[data-to="${k}"]`); if (a) a.href = href; } });
    const r = btn.getBoundingClientRect(), w = pop.offsetWidth;
    // under the button, from its left edge, kept on screen; above it when there's no room below
    const left = Math.max(8, Math.min(r.left, document.documentElement.clientWidth - w - 8));
    const below = r.bottom + 8 + pop.offsetHeight < innerHeight || r.top < pop.offsetHeight + 16;
    pop.style.left = `${left + scrollX}px`;
    pop.style.top = `${(below ? r.bottom + 8 : r.top - 8 - pop.offsetHeight) + scrollY}px`;
    const items = [...pop.querySelectorAll("[role=menuitem]")];
    pop.addEventListener("keydown", (e) => {
      const i = items.indexOf(document.activeElement);
      if (e.key === "Escape") { e.preventDefault(); close(true); }
      else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault(); items[(i + (e.key === "ArrowDown" ? 1 : items.length - 1)) % items.length].focus();
      } else if (e.key === "Home" || e.key === "End") { e.preventDefault(); items[e.key === "Home" ? 0 : items.length - 1].focus(); }
      else if (e.key === "Tab") close(false);
    });
    pop.querySelector("[data-copy]")?.addEventListener("click", (e) => copy(opt.url, e.currentTarget, () => close(true)));
    pop.querySelector("[data-sheet]")?.addEventListener("click", () => { close(false); sheet(btn, opt); });
    pop.querySelectorAll("[data-more]").forEach((b) => b.addEventListener("click", () => { close(false); more[b.dataset.more].run(); }));
    pop.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => setTimeout(() => close(false))));
    open = { btn, pop };
    btn.setAttribute("aria-expanded", "true");
    document.addEventListener("pointerdown", outside, true);
    items[0].focus({ preventScroll: true });
  }

  // The phone's sheet; if it fails, the laptop's menu
  async function sheet(btn, opt) {
    // The sheet needs the press itself, so no wait: the short link if it's back (made as the button was touched), else
    // the long one.
    try { await navigator.share({ title: opt.title, text: opt.text, url: now(opt.url) }); }
    catch (e) { if (e?.name !== "AbortError") menu(btn, { ...opt, more: [] }); }
  }
  // Press Share: the phone's sheet, else the menu (pressed again, the menu closes)
  async function press(btn, opt) {
    short(opt.url);
    if (sys() && !opt.more?.length) return sheet(btn, opt);
    if (open && open.btn === btn) { close(true); return; }
    close(false); menu(btn, opt);
  }
  // A Share button: a menu on a laptop, the sheet on a phone (so it doesn't say it opens a menu there)
  function button(btn, opt) {
    const more = (typeof opt === "function" ? opt() : opt).more?.length;
    if (sys() && !more) btn.removeAttribute("aria-haspopup"); else { btn.setAttribute("aria-haspopup", "menu"); btn.setAttribute("aria-expanded", "false"); }
    btn.addEventListener("click", () => press(btn, typeof opt === "function" ? opt() : opt));
    // A finger or the mouse going down starts the short link, a moment before the press needs it.
    btn.addEventListener("pointerdown", () => short((typeof opt === "function" ? opt() : opt).url));
  }
  addEventListener("resize", () => close(false));
  window.Share = { sys, links, press, button, copy, close, short, now };
})();
