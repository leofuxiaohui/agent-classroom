// Each URL holds a snapshot. Only the browser reads the portion after #card=.
const CardShare = (() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const kept = document.documentElement.dataset.kept;
  const share = $("shareDialog"), save = $("saveDialog");
  const maxItems = 40;

  function encode(d) {
    const data = [7,d.tree,d.paper,d.scene,d.font,d.lights,d.snow,d.greeting,d.to,d.from,d.items,d.garland,d.note,d.cover,d.snowSize,d.snowAmount ?? 0];
    const bytes = new TextEncoder().encode(JSON.stringify(data));
    return btoa(String.fromCharCode(...bytes)).replaceAll("+","-").replaceAll("/","_").replace(/=+$/,"");
  }

  function read() {
    if (!kept && !location.hash.startsWith("#card=")) return null;
    const hash = kept || location.hash.slice(6);
    // Allow up to 40 gifts with 100 characters each, including UTF-8 and base64 overhead.
    if (!/^[\w-]{1,24576}$/.test(hash)) throw Error("Invalid card link");
    const bytes = Uint8Array.from(atob(hash.replaceAll("-","+").replaceAll("_","/")), c=>c.charCodeAt(0));
    const data = JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes));
    // Version 2 added notes, 3 added covers and 4 introduced new tree slots and snow sizes.
    // Version 5 lets each present carry a note in the sixth item slot. Version 7 adds the amount of snow.
    if (!Array.isArray(data) || ![1,2,3,4,5,6,7].includes(data[0]) || data.length !== 11 + Math.min(4,data[0]) + (data[0]>=7 ? 1 : 0)) {
      throw Error("Unknown card format");
    }
    const [version,slot,paper,scene,font,lights,snow,greeting,to,from,items,garland,note="",cover=0,snowSize=1,snowAmount=0] = data;
    if (!Number.isInteger(slot) || slot<0) throw Error("Invalid tree");
    const A = CardArt;
    // The five retired trees follow the picker in each format. Version 6
    // added the woodland trees where versions 4 and 5 stored retired ones.
    const firstRetired = version<4 ? 12 : version<6 ? 24 : 27;
    const tree = slot<firstRetired ? slot : A.forests.length+(slot-firstRetired);
    const d = {tree,paper,scene,font,lights,snow,greeting,to,from,items,garland,note,cover,snowSize,snowAmount};
    if (!A.forests[tree] && !CardGallery.treeImage(tree)) throw Error("Invalid tree");
    const options = {paper:A.papers, scene:A.scenes, font:A.fonts, garland:A.garlands, cover:A.covers, snowSize:A.snowSizes,
      snowAmount:A.snowAmounts};
    for (const [key,palette] of Object.entries(options)) {
      if (!Number.isInteger(d[key]) || d[key]<0 || d[key]>=palette.length) throw Error("Invalid style");
    }
    for (const key of ["greeting","to","from","note"]) {
      const s = d[key];
      if (typeof s!=="string" || s.length>$(key).maxLength || /[\x00-\x1f\uD800-\uDFFF\uFFFE\uFFFF]/u.test(s)) throw Error("Invalid greeting");
    }
    if (typeof lights!=="boolean" || typeof snow!=="boolean" || !Array.isArray(items) || items.length>maxItems) throw Error("Invalid card");
    for (const item of items) {
      if (!Array.isArray(item) || typeof item[0]!=="string" ||
          !Object.hasOwn(A.stickers,item[0]) || !item.slice(1,5).every(Number.isInteger)) throw Error("Invalid decoration");
      if (item.length!==5 && !(version>=5 && item.length===6 && A.isGift(item[0]) &&
          typeof item[5]==="string" && item[5].length<=$("note").maxLength &&
          !/[\x00-\x09\x0b-\x1f\uD800-\uDFFF\uFFFE\uFFFF]/u.test(item[5]))) throw Error("Invalid gift note");
      const [,x,y,w,a] = item;
      if (x<0 || x>360 || y<0 || y>480 || w<20 || w>A.maxSize(item[0]) || Math.abs(a)>360) throw Error("Invalid position");
    }
    return d;
  }

  // Take a pristine copy before the editor or a personal message is rendered.
  // The downloadable card uses the same versioned scripts, art and CSS as this page.
  function blankCard() {
    const main = $("maker").cloneNode(true);
    main.querySelector(".bl-crumb")?.remove();
    main.querySelector(".notes")?.remove();
    return main.outerHTML;
  }
  const markup = kept ? "" : blankCard();
  let assets;
  // A saved card opens without the site, so it carries its web font, if it has one (card-fonts.js).
  function fontData(d) {
    const font = CardFonts.keep(CardArt.fonts[d.font][1]);
    return Object.keys(font).length ? `<script>window.CardFontData=${JSON.stringify(font)}<\/script>` : "";
  }
  async function offlineFile(d) {
    const token = encode(d);
    if (!assets) {
      const files = document.querySelectorAll("[data-card-asset]");
      assets = Promise.all(Array.from(files,async el=>{
        const response = await fetch(el.src || el.href, {cache:"force-cache"});
        if (!response.ok) throw Error("Missing card asset");
        const source = await response.text();
        return el.src ? `<script>${source}<\/script>` : `<style>${source}</style>`;
      }));
    }
    const [css,...scripts] = await assets;
    const doc = `<!doctype html><html lang="en" data-kept="${token}"><head><meta charset="utf-8">
      <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
      <meta name="color-scheme" content="light"><title>A Christmas card for you</title>
      ${css}</head><body>${CardGallery.archive(d)}${markup}${fontData(d)}${scripts.join("\n")}</body></html>`;
    return new Blob([doc],{type:"text/html;charset=utf-8"});
  }
  function download(blob,name) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(()=>URL.revokeObjectURL(a.href),60000);
  }
  function canShare(data) {
    try {
      return typeof navigator.share==="function" && (!navigator.canShare || navigator.canShare(data));
    } catch {
      return false;
    }
  }
  function setup(getCard, capture, previewRecipient) {
    const isLocal = ["localhost","127.0.0.1","[::1]","0.0.0.0"].includes(location.hostname);
    const status = $("shareStatus"), manual = $("manual"), send = $("sendCard");
    let url;
    $("shareCard").hidden = Boolean(kept);
    $("shareCard").onclick = () => {
      url = location.origin + location.pathname + "#card=" + encode(getCard());
      status.textContent = "";
      manual.value = url;
      manual.hidden = true;
      $("localShare").hidden = !isLocal;
      send.hidden = isLocal || !canShare({url});
      $("copyLink").classList.toggle("accent",send.hidden);
      share.showModal();
    };
    $("cancelShare").onclick = () => share.close();
    function manualCopy() {
      manual.hidden = false;
      manual.focus();
      manual.select();
      manual.setSelectionRange(0,manual.value.length);
      status.textContent = "Select and copy the link above.";
    }
    $("copyLink").onclick = async () => {
      try {
        await navigator.clipboard.writeText(url);
        manual.hidden = true;
        status.textContent = isLocal ? "Local link copied." : "Link copied. Paste it into a message.";
      } catch {
        manualCopy();
      }
    };
    send.onclick = async () => {
      try {
        await navigator.share({url,title:"A Christmas card for you"});
      } catch (error) {
        if (error.name!=="AbortError") manualCopy();
      }
    };

    const sendPicture = $("sendPicture"), image = $("printPreview");
    let file, imageURL, captureId = 0;
    $("download").onclick = () => {
      const id = ++captureId;
      const canvas = capture();
      $("picture").disabled = true;
      sendPicture.hidden = true;
      $("saveDetail").textContent = "";
      save.showModal();
      // Prepare the file before the user's tap so the OS share sheet opens directly.
      canvas.toBlob(blob=>{
        // A quick close and reopen may leave the previous PNG still encoding.
        if (!save.open || id !== captureId) return;
        if (!blob) {
          $("saveDetail").textContent = "The picture couldn’t be saved. Please try again.";
          return;
        }
        file = new File([blob],"my-christmas-card.png",{type:"image/png"});
        imageURL = URL.createObjectURL(blob);
        image.src = imageURL;
        $("picture").disabled = false;
        sendPicture.hidden = !navigator.canShare || !canShare({files:[file]});
      },"image/png");
    };
    save.addEventListener("close",()=>{
      if (save.open) return;
      image.removeAttribute("src");
      if (imageURL) URL.revokeObjectURL(imageURL);
      imageURL = file = null;
    });
    $("picture").onclick = () => download(file,file.name);
    sendPicture.onclick = async () => {
      try {
        await navigator.share({files:[file],title:"Christmas card"});
      } catch (error) {
        if (error.name!=="AbortError") $("saveDetail").textContent = "Use Save picture or touch and hold the picture.";
      }
    };
    // The playable card is a web page file. A phone's files app shows one without running it (an iPhone's Files
    // does), and on a phone the link already does the job, so it's offered on a laptop only (the owner, 2026-12-20).
    const keepsake = $("keepsake"), keepStatus = $("keepStatus");
    keepsake.hidden = Boolean(kept) || matchMedia("(hover: none) and (pointer: coarse)").matches;
    keepsake.onclick = async () => {
      keepsake.disabled = true;
      keepStatus.textContent = "Making your playable card…";
      try {
        const html = await offlineFile(structuredClone(getCard()));
        download(html,"a-christmas-card.html");
        keepStatus.textContent = "Saved. Open the file in a browser to play your card offline.";
      } catch {
        assets = null;
        keepStatus.textContent = "Check your connection and try again.";
      } finally {
        keepsake.disabled = false;
      }
    };
    $("cancelSave").onclick = () => save.close();
    $("seeRecipient").onclick = () => previewRecipient();
    menu();
  }
  // The Share button opens a menu: the card link, a picture, the playable card and Recipient view. With one choice
  // left (the playable file itself offers only a picture), the button is that choice.
  function menu() {
    const button = $("sendKeep"), list = $("shareMenu");
    const items = () => [...list.querySelectorAll("[role=menuitem]")].filter(b => !b.hidden);
    const close = (focus) => {
      if (list.hidden) return;
      list.hidden = true;
      button.setAttribute("aria-expanded","false");
      if (focus) button.focus();
    };
    const only = () => items().length === 1 ? items()[0] : null;
    if (kept) {
      button.querySelector("use").setAttribute("href","#save");
      button.querySelector("span").textContent = "Save";
      button.setAttribute("aria-haspopup","dialog");
    }
    button.onclick = () => {
      if (only()) return only().click();
      if (!list.hidden) return close(true);
      $("keepStatus").textContent = "";
      list.hidden = false;
      button.setAttribute("aria-expanded","true");
      items().find(b => !b.disabled)?.focus();
    };
    // Close before an item runs, so a dialog it opens hands focus back to the Share button.
    list.addEventListener("click",event => {
      const item = event.target.closest("[role=menuitem]");
      if (item && item.id !== "keepsake") close(true);
    },true);
    list.addEventListener("keydown",event => {
      const all = items().filter(b => !b.disabled), at = all.indexOf(document.activeElement);
      const to = {ArrowDown: at+1, ArrowUp: at-1, Home: 0, End: all.length-1}[event.key];
      if (to === undefined) return;
      event.preventDefault();
      all[(to+all.length)%all.length]?.focus();
    });
    document.addEventListener("keydown",event => {
      if (event.key === "Escape" && !list.hidden) { event.preventDefault(); event.stopPropagation(); close(true); }
    },true);
    document.addEventListener("pointerdown",event => {
      if (!list.hidden && !event.target.closest(".share-hold")) close(false);
    });
    addEventListener("resize",() => close(false));
    return close;
  }
  return {read,setup,offline:Boolean(kept),maxItems};
})();
