// The two holiday tools share one illustration catalog. Card links carry only
// the selections. A downloaded card embeds its own illustrations for offline play.
const CardGallery = (() => {
  "use strict";
  const catalog = JSON.parse(document.getElementById("card-gallery").textContent);
  const {trees, stickers, categories} = catalog.items;
  // The last five illustrations are retired from the picker. Keep them available
  // for older shared cards, including cards subsequently saved or forwarded.
  const illustrated = trees.slice(0,7);
  const retired = trees.slice(7);
  function treeImage(index) {
    return index>=24 ? retired[index-24] : illustrated[index-5];
  }
  const pieces = Object.fromEntries(stickers.map(item => ["p-"+item.id,item]));
  const library = document.querySelector("#art-library svg");
  // Keep artwork in the same coordinate system as the original paper cuts.
  // Install once after the blank offline template has been captured.
  const ornaments = [...PaperOrnaments,...CardTrimmings,...WoodlandOrnaments];
  for (const {id,cat,label,size,ratio} of ornaments) {
    pieces[id] = {cat,label,w:size/330,ratio};
  }
  function installOrnaments() {
    library.insertAdjacentHTML("beforeend",ornaments.map(({id,body})=>
      `<symbol id="${id}" viewBox="0 0 100 100">${body}</symbol>`).join(""));
  }
  const embedded = new Map(Object.entries(catalog.files || {}));
  const loading = new Map();
  const source = file => embedded.get(file) || (catalog.files ? "" : `/static/tools/popup/${file}?v=${catalog.v}`);

  // Only inline assets that will be drawn to canvas. External references in an
  // SVG loaded as an image are blocked by browsers, even on the same origin.
  async function load(file) {
    if (embedded.has(file)) return;
    if (loading.has(file)) return loading.get(file);
    const request = (async () => {
      const response = await fetch(source(file), {cache:"force-cache"});
      if (!response.ok) throw Error("Missing illustration");
      const blob = await response.blob();
      const data = await new Promise((resolve,reject)=>{
        const reader = new FileReader();
        reader.onerror = ()=>reject(reader.error);
        reader.onload = ()=>resolve(reader.result);
        reader.readAsDataURL(blob);
      });
      embedded.set(file,data);
    })();
    loading.set(file,request);
    try {await request;} finally {loading.delete(file);}
  }

  function filesFor(d) {
    const files = new Set();
    const image = treeImage(d.tree);
    if (image) files.add(image.src);
    for (const [id] of d.items) {
      const item = pieces[id];
      if (item?.src) {
        files.add(item.src);
        if (item.lit) files.add(item.lit);
      }
    }
    return [...files];
  }
  function symbols(d) {
    for (const [id] of d.items) {
      const item = pieces[id];
      if (!item?.src) continue;
      const href = source(d.lights && item.lit || item.src);
      let symbol = library.querySelector("#"+id);
      if (!symbol) {
        library.insertAdjacentHTML("beforeend",`<symbol id="${id}" viewBox="0 0 100 100"><image width="100" height="100"/></symbol>`);
        symbol = library.lastElementChild;
      }
      const image = symbol.firstElementChild;
      if (image.getAttribute("href") !== href) image.setAttribute("href",href);
    }
  }
  async function ready(d) {
    await Promise.all(filesFor(d).map(load));
    symbols(d);
  }
  function archive(d) {
    const files = Object.fromEntries(filesFor(d).map(f=>[f,embedded.get(f)]));
    const data = JSON.stringify({...catalog,files}).replaceAll("<","\\u003c");
    return `<script type="application/json" id="card-gallery">${data}<\/script>`;
  }
  return {trees:illustrated,treeImage,pieces,categories,source,ready,symbols,archive,installOrnaments};
})();
