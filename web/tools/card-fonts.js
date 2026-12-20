// The card's web lettering: five free fonts in web/tools/fonts (SIL Open Font License, see OFL.txt there), so a
// greeting looks the same on every device. A font loads when a card uses it, and the page draws with it as a FontFace.
// The 3D player and a saved picture draw the card as an SVG image, which can't reach the page's fonts, so faces()
// packs the font's data into that SVG. A saved, playable card carries its font in window.CardFontData (card-share.js).
const CardFonts = (() => {
  "use strict";
  const files = {"Great Vibes": "great-vibes", "Mountains of Christmas": "mountains-of-christmas", "Pacifico": "pacifico",
    "Playfair Display": "playfair-display-italic", "Caveat": "caveat"};
  const styles = {"Playfair Display": "italic"};
  const src = document.currentScript && document.currentScript.src;
  const base = src ? new URL("fonts/", src) : null;
  const data = {}, loading = {}, done = new Set(), failed = new Set();
  // The web font a lettering style leads with, if any: its CSS font-family names it first, in quotes.
  const family = stack => Object.keys(files).find(f => stack.startsWith(`'${f}'`));

  function base64(bytes) {
    let s = "";
    for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768));
    return btoa(s);
  }
  function load(stack) {
    const f = family(stack);
    if (!f) return Promise.resolve();
    return loading[f] ||= (async () => {
      let b64 = data[f] || (window.CardFontData && window.CardFontData[f]);
      if (!b64) {
        const response = await fetch(new URL(files[f] + ".woff2", base));
        if (!response.ok) throw Error("Missing font");
        b64 = base64(new Uint8Array(await response.arrayBuffer()));
      }
      const face = new FontFace(f, `url(data:font/woff2;base64,${b64})`, {style: styles[f] || "normal", weight: "100 900"});
      await face.load();
      document.fonts.add(face);
      data[f] = b64;
      done.add(f);
    })().catch(() => failed.add(f));  // the next font in the stack stands in
  }
  // True once the style can be measured and drawn as it will finally look.
  const ready = stack => { const f = family(stack); return !f || done.has(f) || failed.has(f); };
  const faces = svg => Object.keys(data).filter(f => svg.includes(`'${f}'`)).map(f =>
    `@font-face{font-family:'${f}';font-style:${styles[f] || "normal"};font-weight:100 900;src:url(data:font/woff2;base64,${data[f]}) format('woff2')}`).join("");
  const keep = stack => { const f = family(stack); return f && data[f] ? {[f]: data[f]} : {}; };
  return {load, ready, faces, keep};
})();
