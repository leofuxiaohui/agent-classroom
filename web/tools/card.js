(() => {
  "use strict";
  const A = CardArt;
  const $ = id => document.getElementById(id);
  const all = selector => document.querySelectorAll(selector);
  const gallery = CardGallery;
  gallery.installOrnaments();
  const clamp = (v,lo,hi) => Math.round(Math.min(hi,Math.max(lo,v)));
  const maxItems = CardShare.maxItems;
  const original = {
    tree: 1, paper: 1, scene: 0, font: 0, greeting: "Merry Christmas", to: "", from: "", note: "",
    lights: true, snow: true, snowSize: 0, snowAmount: 0, garland: 0, cover: 0,  // Small snow falls from the start (the owner, 2026-12-20)
    items: [
      ["star",180,124,50,0],["bow",180,168,41,0],
      ["ruby",142,218,28,-14],["gold",213,216,32,12],
      ["candy",175,235,36,-10],["rose",116,264,31,-11],["mint",233,259,31,11],
      ["gold",93,308,31,-10],["ruby",198,302,34,12],["ginger",153,308,38,-11],
      ["bow",257,306,34,15],["mint",128,348,30,-15],["bell",215,341,37,12],
      ["gift",116,396,61,0],["box",201,397,55,0],["parcel",249,393,66,0],["parcel",159,403,48,0]
    ]
  };
  let card = structuredClone(original), selected = -1;
  let preview = false, guest = false, editorTab = "design", lastTarget = 0;
  let senderView = null;
  let past = [], future = [];
  const fields = ["greeting","to","from","note"];
  const snowNames = ["Small","Medium","Large","Tiny","Huge"];  // by A.snowSizes index
  const options = {tree: A.forests, paper: A.papers, scene: A.scenes, font: A.fonts, garland: A.garlands,
    cover: A.covers.map(({name})=>[name])};
  // Card links store permanent artwork numbers. Keep the display order separate
  // so retiring a design never changes a card that someone already sent.
  const choices = {
    tree: A.forests.map((_,i)=>i).filter(i=>i!==20),
    scene: [0,1,2,3,4,5,12,13,14,15,16,17],
    cover: [0,1,12,13,14,15,6,16,8,17,18,19],
    garland: [0,1,2,3,4,5,6,7,9,10,11,8]
  };
  let detailId = "trees";

  function notice(msg) {
    $("feedback").textContent = msg;
  }
  function remember(before = card) {
    if (guest) return;
    past.push(structuredClone(before));
    if (past.length>80) past.shift();
    future = [];
    notice("");
    historyButtons();
  }
  function historyButtons() {
    $("undoBtn").disabled = !past.length;
    $("redoBtn").disabled = !future.length;
  }
  function restore(src,dest) {
    if (!src.length) return;
    dest.push(card);
    card = src.pop();
    selected = -1;
    notice("");
    render();
  }
  $("undoBtn").onclick = () => restore(past,future);
  $("redoBtn").onclick = () => restore(future,past);

  function drawPieces(focus = false) {
    if (!preview) gallery.symbols(card);
    $("pieces").innerHTML = A.svg(A.ornaments(card,!preview,selected));
    $("adjust").hidden = preview || selected < 0;
    $("adjust").classList.toggle("above",selected >= 0 && card.items[selected][2] > 342);
    const gift = card.items[selected];
    $("giftNote").hidden = !gift || !A.isGift(gift[0]);
    if (!$("giftNote").hidden) {
      const label = gift[5]?.trim() ? "Edit note" : "Add note";
      $("giftNote").querySelector("span").textContent = label;
      $("giftNote").title = label;
      $("giftNote").setAttribute("aria-label",label+" for "+A.stickers[gift[0]]);
    }
    const count = card.items.filter(item=>item[5]?.trim()).length;
    const badge = $("giftNotes").querySelector("span");
    badge.hidden = !count;
    badge.textContent = count;
    $("clear").disabled = !card.items.length;
    if (focus) $("pieces").querySelector('[aria-pressed="true"]')?.focus({preventScroll:true});
  }
  function showCover() {
    const front = !preview && editorTab==="design" && detailId==="covers";
    $("coverSheet").hidden = !front;
    $("book").classList.toggle("show-cover",front);
    if (front) $("coverSheet").innerHTML = A.svg(A.cover(card));
  }
  function render() {
    if (stage.dataset.scene!==String(card.scene)) {
      stage.dataset.scene = card.scene;
      $("sky").style.background = A.backgrounds[card.scene];
      const evening = A.evenings[card.scene];
      $("sky").style.setProperty("--evening",evening ? A.backgroundLayer(evening) : "none");
      const [,a,b] = A.scenes[card.scene];
      stage.style.setProperty("--sky",a);
      stage.style.setProperty("--horizon",b);
    }
    $("sky").classList.toggle("lit",card.lights);
    stage.classList.toggle("snowy",card.snow && !preview);
    $("snowLabel").textContent = snowNames[card.snowSize];
    all("[data-snow]").forEach(b => b.setAttribute("aria-pressed",String(card[b.dataset.snow] === +b.dataset.value)));
    if (card.snow && !preview) flakes(A.snowSizes[card.snowSize],A.snowAmounts[card.snowAmount ?? 0]);
    // A web font is measured to fit the arch, so draw again once it has loaded.
    const lettering = A.fonts[card.font][1];
    if (!CardFonts.ready(lettering)) CardFonts.load(lettering).then(() => CardFonts.ready(lettering) && render());
    // The player loads just the illustrated layers it needs. Avoid downloading
    // a second copy for the hidden editor when a friend opens their link.
    if (!preview) {
      $("paper").innerHTML = A.svg(A.paper(card));
      $("tree").innerHTML = A.svg(A.fir(card.tree,"pine")+A.lights(card.lights,card.garland,card.tree));
    }
    drawPieces();
    showCover();
    all("[data-toggle]").forEach(b => b.setAttribute("aria-pressed",card[b.dataset.toggle]));
    all("[data-key]").forEach(b => b.setAttribute("aria-pressed",card[b.dataset.key] === +b.dataset.value));
    for (const key of ["tree","paper","scene"]) {
      const i = card[key];
      const pos = choices[key] ? choices[key].indexOf(i) : i;
      const label = options[key][i]?.[0] ?? gallery.treeImage(i).label;
      $(key+"-caption").textContent = pos<0 ? label :
        `${label} · ${pos+1} of ${(choices[key] || options[key]).length}`;
    }
    for (const f of fields) if ($(f).value!==card[f]) $(f).value = card[f];
    syncLetter();
    historyButtons();
    for (const b of all("[data-look], [data-theme]")) {
      const style = designs[+(b.dataset.look ?? b.dataset.theme)];
      b.setAttribute("aria-pressed",String(matches(style)));
    }
    theatre.update(card,preview);
    if (preview) {
      const title = [card.greeting.trim() || "Merry Christmas", card.to.trim() && "To "+card.to.trim(),
        card.from.trim() && "From "+card.from.trim()].filter(Boolean).join(". ");
      $("theatre").setAttribute("aria-label",title+
        ". Enter opens and closes the card. Use arrow keys to turn and tilt. Home faces front.");
      configureSurprise();
    }
  }
  // On a phone the tools fold down to their tabs, so the card grows for fine adjustments.
  function showTools(show) {
    const button = $("toggleTools");
    button.setAttribute("aria-expanded",String(show));
    button.title = show ? "Hide tools" : "Show tools";
    button.setAttribute("aria-label",button.title);
    if (show && editorTab==="design") revealChoice();
    if (show && editorTab==="decorate") reveal($("categories").querySelector('[aria-pressed="true"]'));
  }
  $("toggleTools").onclick = e => showTools(e.currentTarget.getAttribute("aria-expanded")==="false");
  // The editor is always full screen (body.expanded). On a phone it is a sheet over the card's scene, and the card
  // keeps clear of it: the sheet's height, which changes as the tools fold away, is --sheet for card.css.
  new ResizeObserver(() => $("maker").style.setProperty("--sheet",$("edit").offsetHeight+"px")).observe($("edit"));
  function choose(tab) {
    editorTab = tab;
    showLetter(false);
    $("snowOptions").hidden = true;
    $("snowMenu").setAttribute("aria-expanded","false");
    if (tab==="message") A.fonts.forEach(([,stack]) => CardFonts.load(stack));  // each button shows its lettering
    all("[data-tab]").forEach(btn => {
      btn.setAttribute("aria-pressed",btn.dataset.tab === tab);
      $(btn.dataset.tab).hidden = btn.dataset.tab !== tab;
    });
    selected = -1;
    drawPieces();
    showCover();
    showTools(true);
  }
  all("[data-tab]").forEach(b => b.onclick = () => {
    if (editorTab===b.dataset.tab) showTools(true);
    else choose(b.dataset.tab);
  });
  for (const [key,palette] of Object.entries(options)) {
    const order = choices[key] || palette.map((_,i)=>i);
    $(key+"s").innerHTML = order.map(i => {
      const [label,a,b] = palette[i];
      let art = `<span style="background:linear-gradient(140deg,${a},${b})"></span>`;
      if (key==="tree") {
        const image = gallery.treeImage(i);
        art = image ? `<img loading="lazy" src="${gallery.source(image.src)}" alt="">` :
          A.svg(A.fir(i,"sample"+i),"16 106 328 326");
      }
      if (key==="paper") art = A.swatch(i);
      if (key==="cover") {
        const art = A.covers[i].draw(original,"proof");
        const proof = i===0 ? art.replaceAll("sl-","proof-sl-") : art;
        return `<button data-key="cover" data-value="${i}" title="${label}"><span aria-hidden="true">${A.svg(proof)}</span>${label}</button>`;
      }
      if (key==="font") art = `<span style="font-family:${a};font-style:${A.fontStyle(i)}">${label}</span>`;
      if (key==="garland") art = `<span>${label}</span>`;
      return `<button data-key="${key}" data-value="${i}" aria-label="${label}" title="${label}">${art}</button>`;
    }).join("");
  }
  all("#scenes button").forEach(b=>b.firstElementChild.style.background = A.backgrounds[b.dataset.value]);
  all("[data-key]").forEach(b => b.onclick = () => {
    const {key,value} = b.dataset;
    if (card[key] === +value) return;
    remember();
    card[key] = +value;
    if (key==="tree" && untouchedDecorations()) card.items = structuredClone(decorationSet(card.tree));
    if (key==="garland" && card.garland!==8) card.lights = true;
    render();
    reveal(b);
  });
  function writeLetter(container,note=card.note,id="gift-tag") {
    container.querySelector("h2").textContent = card.to.trim() ? "To "+card.to.trim() : card.greeting.trim() || "Merry Christmas";
    container.querySelector("svg use").setAttribute("href","#"+id);
    const rows = container.querySelectorAll("p");
    rows[0].textContent = note.trim() || "Your note will appear here.";
    rows[1].textContent = card.from.trim() ? "From "+card.from.trim() : "";
  }
  function syncLetter() {
    $("noteCount").textContent = (card.note.length ? "" : "Optional · ")+card.note.length+" / "+$("note").maxLength;
    if (!$("letterPreview").hidden) writeLetter($("letterPreview"));
  }
  function showLetter(show) {
    $("letterPreview").hidden = !show;
    $("book").inert = show;
    if (show) {
      selected = -1;
      drawPieces();
      syncLetter();
      $("letterPreview").querySelector(".letter-text").scrollTop = 0;
    }
  }
  $("note").onfocus = () => showLetter(true);
  $("greeting").onfocus = $("backToTree").onclick = () => showLetter(false);
  // A gift carries its own text through dragging, layering, copying and undo.
  // List the boxes left to right so two presents with the same wrapping are easy to tell apart.
  const gifts = () => card.items.filter(([id])=>A.isGift(id)).sort((a,b)=>a[1]-b[1] || a[2]-b[2]);
  const giftDialog = $("giftDialog");
  function editGifts(target) {
    showLetter(false);
    const boxes = gifts();
    $("giftHint").textContent = !boxes.length ? "Add a gift to the tree, then tuck a note inside." :
      card.note.trim() ? "Write a note for each gift, or leave it blank to show the inside note." :
      "Write a note for any gift. Your friend can tap the little envelopes to read them.";
    $("moreGifts").disabled = card.items.length>=maxItems;
    if ($("moreGifts").disabled && !boxes.length) $("giftHint").textContent = "Remove an ornament to make room for a gift.";
    let active;
    $("giftList").replaceChildren(...boxes.map((item,i)=>{
      const row = document.createElement("label");
      const name = `${i+1}. ${A.stickers[item[0]]}`;
      row.innerHTML = `<span aria-hidden="true">${thumbnail(item[0])}</span>
        <strong>${name}</strong><small></small>
        <textarea rows="2" placeholder="Tuck a note inside…" autocomplete="off"></textarea>`;
      const input = row.querySelector("textarea");
      input.setAttribute("aria-label",name);
      input.maxLength = $("note").maxLength;
      input.value = item[5] || "";
      const count = () => row.querySelector("small").textContent = input.value.length+" / "+input.maxLength;
      count();
      let typing = false;
      input.onblur = ()=>{typing=false;};
      input.oninput = ()=>{
        if (!typing) remember();
        typing = true;
        const clean = input.value.replace(/[\x00-\x09\x0b-\x1f\uD800-\uDFFF\uFFFE\uFFFF]/gu,"");
        if (clean!==input.value) input.value = clean;
        if (clean.trim()) item[5] = clean;
        else item.length = 5;
        count();
      };
      if (item===target) active = input;
      return row;
    }));
    giftDialog.showModal();
    $("giftList").scrollTop = 0;
    if (active) {
      active.focus({preventScroll:true});
      active.parentElement.scrollIntoView({block:"nearest"});
    }
  }
  $("giftNotes").onclick = ()=>editGifts();
  $("giftNote").onclick = ()=>editGifts(card.items[selected]);
  $("closeGifts").onclick = $("doneGifts").onclick = ()=>giftDialog.close();
  giftDialog.onclose = ()=>drawPieces();
  $("moreGifts").onclick = ()=>{
    giftDialog.close();
    choose("decorate");
    const button = $("categories").querySelector('[data-category="gifts"]');
    button.click();
    button.focus({preventScroll:true});
  };
  for (const f of fields) {
    const field = $(f);
    let typing = false;
    field.onblur = () => { typing = false; };
    field.oninput = () => {
      if (!typing) remember();
      typing = true;
      // Pasted control characters are invalid both in SVG and in shared messages.
      const clean = field.value.replace(/[\x00-\x1f\uD800-\uDFFF\uFFFE\uFFFF]/gu,"");
      if (field.value !== clean) field.value = clean;
      card[f] = clean;
      syncLetter();
      $("paper").innerHTML = A.svg(A.paper(card));
    };
  }
  $("clear").onclick = () => {
    remember();
    selected = -1;
    card.items = [];
    drawPieces();
  };

  // The editor is flat. All gestures are translated into the paper's own coordinates, even on a small phone.
  function point(e) {
    const r = $("pieces").getBoundingClientRect();
    return [(e.clientX-r.left)*360/r.width,(e.clientY-r.top)*480/r.height];
  }
  function place(item,x,y) {
    const half = item[3]/2;
    const top = 180 - Math.sqrt(Math.max(0,(180-half)**2-(clamp(x,half,360-half)-180)**2));
    item[1] = clamp(x,half,360-half);
    const height = half*Math.min(1,gallery.pieces[item[0]]?.ratio || 1);
    item[2] = clamp(y,top-half+height,480-height);
  }
  function add(item,focus=false) {
    if (card.items.length>=maxItems) {
      notice("This card holds 40 ornaments. Remove one to make room.");
      return;
    }
    remember();
    card.items.push(item);
    selected = card.items.length-1;
    drawPieces(focus);
    $("pieces").querySelector("[aria-pressed=true]")?.classList.add("hung");
  }
  function newPiece(id) {
    if (A.isStrand(id)) {
      const n = card.items.filter(([key])=>A.isStrand(key)).length;
      const [y,w] = [[287,204],[351,264],[213,134]][n%3];
      return [id,180,y,w,0];
    }
    const present = A.isGift(id);
    const w = gallery.pieces[id] ? Math.round(gallery.pieces[id].w*330) : present ? 53 : A.isStar(id) ? 48 : 36;
    const slots = present ? [[57,403],[308,403],[183,412],[120,399],[240,399]] :
      [[182,264],[233,370],[80,358],[180,162],[149,214],[209,219],[135,255],[222,258],[178,302],[119,316],[242,319],[169,357]];
    if (A.isStar(id)) slots.unshift([180,122]);
    const [x,y] = slots.find(([x,y])=>card.items.every(([,u,v,size])=>Math.hypot(u-x,v-y)>(w+size)*.42))
      || [120+(card.items.length*31)%118,204+(card.items.length*73)%148];
    const piece = [id,x,y,w,0];
    place(piece,x,y);
    return piece;
  }
  const collections = [
    {id:"mix",label:"Mix",ids:["ruby","o-n-santa-gift","o-n-reindeer-lights","o-n-snowman","o-t-candy-bow","o-t-spruce",
      "o-n-wreath","p-bells","o-w-train","p-fox","o-t-fire","o-p-woven",
      "o-n-seal","o-p-horse","p-stocking","o-n-sleigh","p-snow-globe","p-w-joy"]},
    {id:"pole",label:"North Pole",ids:NorthPoleOrnaments.filter(item=>item.cat==="pole").map(item=>item.id)},
    ...[{id:"classic",label:"Paper cuts"},...gallery.categories].map(({id,label})=>{
      const ids = Object.keys(gallery.pieces).filter(key=>gallery.pieces[key].cat===id);
      const existing = id==="classic" ? A.classic : ids.filter(key=>gallery.pieces[key].src);
      const additions = ids.filter(key=>!gallery.pieces[key].src);
      return {id,label,ids:[existing[0],...additions,...existing.slice(1)]};
    })
  ];
  function thumbnail(id) {
    const image = gallery.pieces[id];
    if (!image?.src) {
      const height = Math.min(100,100*(image?.ratio || 1)+6);
      return A.svg(`<use href="#${id}" width="100" height="100"/>`,`0 ${(100-height)/2} 100 ${height}`);
    }
    return `<img loading="lazy" src="${gallery.source(image.src)}" alt="">`;
  }
  function ornamentButton(id,group) {
    const b = document.createElement("button");
    b.dataset.id = id;
    b.title = A.stickers[id];
    b.setAttribute("aria-label","Add "+b.title);
    b.innerHTML = thumbnail(id);
    b.onclick = e => {
      if (group) {
        $("searchDialog").close();
        openCollection(group);
        reveal($("categories").querySelector('[aria-pressed="true"]'));
      }
      add(newPiece(id),e.detail===0);
    };
    return b;
  }
  const checkTray = strip($("tray"));
  function openCollection(collection) {
    const {id,ids} = collection;
    for (const b of $("categories").children) b.setAttribute("aria-pressed",b.dataset.category===id);
    const tray = $("tray");
    tray.dataset.group = id;
    tray.replaceChildren(...ids.map(key=>ornamentButton(key)));
    tray.scrollLeft = tray.scrollTop = 0;
    checkTray();
    $("hint").textContent = id==="lights" ? "Tap a string, then drag it onto the tree." :
      id==="gifts" ? "Tap a gift, then the envelope to add a note." :
      "Tap to add, then drag into place.";
  }
  for (const group of collections) {
    const b = document.createElement("button");
    b.dataset.category = group.id;
    b.innerHTML = thumbnail(group.id==="mix" ? "star" : group.ids[0]) + group.label;
    b.onclick = () => {openCollection(group); reveal(b);};
    $("categories").append(b);
  }
  openCollection(collections[0]);
  // Mix is a sampler. Only list each ornament once in search.
  const groups = collections.slice(1);
  const find = $("findArt"), search = $("searchDialog");
  function showMatches() {
    const query = find.value.trim().toLowerCase().replace(/\bringdeer\b/g,"reindeer")
      .replace(/\bsnowmen\b/g,"snowman").replace(/\bboxes\b/g,"box").replace(/['’]s\b/g,"");
    const words = query.split(/\s+/).map(word=>word.length>3 ? word.replace(/s$/,"") : word);
    const results = $("matches");
    let count = 0;
    results.replaceChildren();
    for (const group of groups) {
      // In a mixed collection, "snow" should find snowflakes without the hearts.
      const collection = group.label.includes(" & ") && !query.includes("&") ? "" : group.label;
      const ids = group.ids.filter(id=>{
        const extra = A.isGift(id) ? "gift box present" : A.isStrand(id) ? "light garland string" :
          id.startsWith("o-n-reindeer") ? "red nose flying deer" : id.startsWith("o-n-santa") ? "father christmas" : "";
        const terms = (collection+" "+A.stickers[id]+" "+id.replaceAll("-"," ")+" "+extra).toLowerCase();
        return words.every(word=>terms.includes(word));
      });
      if (!ids.length) continue;
      count += ids.length;
      const heading = document.createElement("h3"), list = document.createElement("div");
      heading.textContent = group.label;
      list.dataset.group = group.id;
      list.append(...ids.map(id=>ornamentButton(id,group)));
      results.append(heading,list);
    }
    $("searchTitle").textContent = (query ? "" : "All ")+count+(count===1 ? " ornament" : " ornaments");
    if (!count) results.textContent = "No matches. Try a color or a shorter name.";
    results.scrollTop = 0;
  }
  find.oninput = showMatches;
  $("browseAll").onclick = e => {
    find.value = "";
    showMatches();
    search.showModal();
    if (!e.detail || !matchMedia("(pointer: coarse)").matches) find.focus();
  };
  $("dismissSearch").onclick = () => search.close();
  function update(action) {
    const item = card.items[selected];
    const previous=selected;
    if (!item) return;
    if (action==="duplicate") {
      const copy = item.slice();
      place(copy,copy[1]+24,copy[2]+14);
      return add(copy);
    }
    if (action!=="done") remember();
    if (action==="delete") card.items.splice(selected,1);
    if (action==="done" || action==="delete") selected = -1;
    if (action==="turn") item[4] = (item[4]+15)%360;
    if (action==="forward") {
      card.items.push(card.items.splice(selected,1)[0]);
      selected = card.items.length-1;
    }
    if (action==="bigger" || action==="smaller") {
      const step = A.isStrand(item[0]) ? 15 : 6;
      item[3] = clamp(item[3]+(action==="bigger"?step:-step),20,A.maxSize(item[0]));
      place(item,item[1],item[2]);
    }
    drawPieces();
    if (action==="done" || action==="delete") ($("pieces").querySelectorAll("[data-piece]")[Math.min(previous,card.items.length-1)] || $("tray").firstElementChild).focus({preventScroll:true});
  }
  all("[data-action]").forEach(b => b.onclick = () => update(b.dataset.action));

  const pieces = $("pieces");
  let drag;
  pieces.onpointerdown = e => {
    if (preview || !e.isPrimary || e.button!==0) return;
    const target = e.target.closest("[data-piece]");
    const [x,y] = point(e);
    if (!target) {
      if (selected>=0) {
        remember();
        place(card.items[selected],x,y);
        selected = -1;
        drawPieces();
      }
      return;
    }
    const index = +target.dataset.piece;
    const [,cx,cy] = card.items[index];
    drag = {x,y,cx,cy,active:false,wasSelected:selected===index,id:e.pointerId};
    selected = index;
    pieces.setPointerCapture(e.pointerId);
    drawPieces();
  };
  pieces.onpointermove = e => {
    if (!drag || e.pointerId!==drag.id) return;
    const [x,y] = point(e);
    const dx = x-drag.x, dy = y-drag.y;
    if (!drag.active && Math.hypot(dx,dy)<3) return;
    if (!drag.active) remember();
    drag.active = true;
    const item = card.items[selected];
    place(item,drag.cx+dx,drag.cy+dy);
    pieces.querySelector('[aria-pressed="true"]').setAttribute("transform",`translate(${item[1]} ${item[2]}) rotate(${item[4]})`);
    $("adjust").classList.toggle("above",item[2] > 342);
  };
  pieces.onpointerup = pieces.onpointercancel = e => {
    if (!drag || e.pointerId!==drag.id) return;
    if (drag.wasSelected && !drag.active) selected = -1;
    drag = null;
    drawPieces();
  };
  pieces.onkeydown = e => {
    const target = e.target.closest("[data-piece]");
    if (!target) return;
    if (e.key==="Escape" && selected<0) return;
    const delta = {ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
    if (!delta && !["Enter"," ","Delete","Backspace","Escape"].includes(e.key)) return;
    e.preventDefault();
    selected = +target.dataset.piece;
    if (e.key==="Delete" || e.key==="Backspace") return update("delete");
    if (e.key==="Escape") return update("done");
    if (delta) {
      const item = card.items[selected], n = e.shiftKey?12:3;
      remember();
      place(item,item[1]+delta[0]*n,item[2]+delta[1]*n);
    }
    drawPieces(true);
  };
  document.addEventListener("keydown", e => {
    if (preview || e.defaultPrevented || document.querySelector("dialog[open]")) return;
    if (e.key==="Escape") {
      if (!$("letterPreview").hidden) {
        showLetter(false);
        $("note").blur();
      } else if (selected>=0) update("done");
    }
    if (e.target.matches("input")) return;
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase()==="z") {
      e.preventDefault();
      $(e.shiftKey?"redoBtn":"undoBtn").click();
    }
  });

  const stage = $("stage");
  const hangers = stage.querySelector(".hangers");
  $("sky").innerHTML = A.svg(A.sparkles(),"0 0 600 550");
  // Keep the flakes already in flight when changing size or amount.
  function flakes(size,amount) {
    const snowfall = $("snowfall"), count = Math.round(46*amount);
    snowfall.style.setProperty("--size",size);
    snowfall.style.setProperty("--powder",Math.min(1.85,Math.sqrt(size)));
    snowfall.classList.toggle("blizzard",amount>1);
    if (amount>1 && !snowfall.style.getPropertyValue("--flurry")) {
      snowfall.style.setProperty("--flurry",`url("data:image/svg+xml,${encodeURIComponent(A.svg(A.flurry,"0 0 448 448"))}")`);
    }
    while (snowfall.childElementCount>count) snowfall.lastElementChild.remove();
    for (let i=snowfall.childElementCount; i<count; i++) {
      const f = A.snowflake(i), flake = document.createElement("i");
      flake.style.cssText = `--x:${f.x}; --rest:${100*f.y}%; --width:${f.width}; --alpha:${f.opacity};
        --fall:${f.fall}s; --delay:${-f.y*f.fall}s; --sway:${f.sway/2}s; --drift:${f.drift}`;
      if (f.crystal>=0) {
        flake.style.setProperty("--spin",Math.abs(f.spin)+"s");
        flake.style.setProperty("--turn",Math.sign(f.spin)+"turn");
        flake.innerHTML = A.svg(A.snowCrystals[f.crystal],"-20 -20 40 40");
      }
      snowfall.append(flake);
    }
  }
  // The Snow button opens the flake sizes and amounts (the owner, 2026-12-20: "more options for snowfall"). It floats
  // above the editor's scrolling panel: under the button on a laptop, over the card above the sheet on a phone.
  const snowMenu = $("snowMenu"), snowOptions = $("snowOptions");
  function showSnow(show) {
    snowOptions.hidden = !show;
    snowMenu.setAttribute("aria-expanded",String(show));
    if (!show) return;
    const button = snowMenu.getBoundingClientRect(), editor = $("edit").getBoundingClientRect();
    const sheet = editor.left < 20 && editor.bottom > innerHeight - 30 && editor.top > innerHeight*.3;
    Object.assign(snowOptions.style, sheet ?
      {left:editor.left+"px", right:(innerWidth-editor.right)+"px", top:"auto", bottom:(innerHeight-editor.top+8)+"px", width:"auto"} :
      {left:"auto", right:(innerWidth-button.right)+"px", top:(button.bottom+6)+"px", bottom:"auto", width:""});
  }
  snowMenu.onclick = () => showSnow(snowOptions.hidden);
  all("[data-snow]").forEach(b => b.onclick = () => {
    const key = b.dataset.snow, value = +b.dataset.value;
    if (card[key] === value && card.snow) return;
    remember();
    card.snow = true;
    card[key] = value;
    render();
  });
  document.addEventListener("pointerdown", e => {
    if (!snowOptions.hidden && !e.target.closest("#snowOptions,#snowMenu")) showSnow(false);
  });
  document.addEventListener("keydown", e => {
    if (e.key==="Escape" && !snowOptions.hidden) {
      showSnow(false);
      snowMenu.focus();
    }
  }, true);
  addEventListener("resize", () => showSnow(false));
  all("#edit .panel").forEach(panel => panel.addEventListener("scroll", () => showSnow(false), {passive:true}));

  // Keep the printed details visible on the new trees. A personal arrangement,
  // including a cleared tree, always travels with its owner between designs.
  const arrangements = {
    12: [
      ["p-s-gold",180,119,40,0],["p-candy-cane",124,236,35,-18],["p-peppermint",225,216,30,12],
      ["p-gingerbread",116,314,43,-9],["p-candy",262,315,39,23],
      ["p-gift-red",123,391,66,-6],["p-gift-green",183,401,52,0],["p-ginger-house",240,391,63,0]
    ],
    13: [
      ["p-s-white",180,118,36,0],["p-snow-white",128,214,33,-10],["p-snow-gold",246,268,31,12],
      ["p-snow-white",88,339,35,12],["p-b-pink",210,326,30,14],["p-polar-bear",109,382,66,0],
      ["p-gift-cream",174,399,52,0],["p-penguin",247,386,57,5]
    ],
    14: [
      ["p-s-burst",180,117,45,0],["gold",119,241,26,-13],["gold",242,241,26,13],
      ["p-bells",180,347,48,0],["p-nutcracker",96,373,80,0],["p-gift-red",154,399,62,0],
      ["p-gift-stripes",222,394,57,-4],["p-gift-stack",272,392,60,0]
    ],
    // Leave most of the winter boughs bare. Use light ornaments and a few presents.
    24: [
      ["star",180,121,35,0],["o-t-candy-bow",180,162,33,0],["ruby",146,226,25,-8],
      ["gold",219,228,23,9],["o-t-sleigh",172,251,29,-4],["gold",112,304,25,-4],
      ["ruby",235,308,24,9],["o-p-woven",163,316,32,-7],
      ["o-t-tartan",136,394,54,-3],["p-gift-cream",194,398,48,0],["p-gift-red",239,401,41,0]
    ],
    25: [
      ["o-p-moravian",180,120,39,0],["o-p-delft",158,228,31,-5],["o-p-village",224,290,35,6],
      ["o-p-crystal",129,312,32,-8],["o-t-night",143,396,55,0],["o-t-chalet",208,394,59,0]
    ],
    26: [
      ["o-p-crane",173,136,41,-8],["o-p-woven",155,230,29,-6],["o-t-sleigh",218,254,29,8],
      ["ruby",138,307,22,4],["o-p-horse",199,344,39,-6],["p-gift-cream",146,394,51,0],
      ["o-t-tartan",201,401,50,0]
    ],
    // The detailed paper sculptures need just a few presents at the base.
    sculpture: [["p-gift-green",133,399,52,0],["p-gift-cream",186,395,58,0],["p-gift-red",232,402,42,0]]
  };
  const decorationSet = tree => arrangements[tree] || (tree>=15 ? arrangements.sculpture : original.items);
  const starters = new Set([original.items,...Object.values(arrangements)].map(items=>JSON.stringify(items)));
  const untouchedDecorations = () => starters.has(JSON.stringify(card.items));

  // Six ready-made looks (the owner, 2026-12-20, took out Woodland, Blue hour and Polar night); their trees,
  // backdrops and covers stay in the pickers, and cards made with them still open.
  const designs = [
    { name: "Sugarplum", tree: 1, paper: 1, scene: 0, garland: 0, cover: 0 },
    { name: "Evergreen", tree: 0, paper: 0, scene: 0, garland: 10, cover: 14 },
    { name: "Midnight", tree: 2, paper: 3, scene: 4, garland: 11, cover: 13 },
    { name: "Winterberry", tree: 26, paper: 0, scene: 17, garland: 8, cover: 18 },
    { name: "Gingerbread", tree: 12, paper: 12, scene: 12, garland: 4, cover: 6 },
    { name: "Nutcracker", tree: 14, paper: 14, scene: 14, garland: 9, cover: 8 }
  ];
  const extras = [
    { tree: 3, paper: 0, scene: 3, garland: 2 },
    { tree: 4, paper: 4, scene: 0, garland: 1 },
    { tree: 0, paper: 5, scene: 5, garland: 1 },
    { tree: 1, paper: 2, scene: 1, garland: 0 },
    { tree: 5, paper: 7, scene: 4, garland: 4 },
    { tree: 6, paper: 6, scene: 1, garland: 6 },
    { tree: 7, paper: 9, scene: 2, garland: 7 },
    { tree: 8, paper: 8, scene: 3, garland: 3 },
    { tree: 9, paper: 0, scene: 1, garland: 5 },
    { tree: 10, paper: 10, scene: 0, garland: 4 },
    { tree: 11, paper: 0, scene: 1, garland: 4 },
    { tree: 15, paper: 3, scene: 12, garland: 9 },
    { tree: 16, paper: 11, scene: 2, garland: 6 },
    { tree: 17, paper: 2, scene: 0, garland: 4 },
    { tree: 18, paper: 2, scene: 12, garland: 0 },
    { tree: 19, paper: 5, scene: 13, garland: 4 },
    { tree: 21, paper: 3, scene: 2, garland: 11 },
    { tree: 22, paper: 11, scene: 14, garland: 6 },
    { tree: 23, paper: 9, scene: 5, garland: 4 }
  ];
  const keys = ["tree", "paper", "scene", "garland", "cover"];
  const matches = style => keys.every(k => style[k]===undefined || style[k] === card[k]);
  function applyStyle(style) {
    if (matches(style)) return;
    remember();
    for (const k of keys) if (style[k]!==undefined) card[k] = style[k];
    if (untouchedDecorations()) card.items = structuredClone(decorationSet(style.tree));
    music.play("pick");
    render();
    revealChoice();
  }
  $("random").title = "Try a different style and keep your decorations";
  $("random").onclick = () => {
    if (!$("coverSheet").hidden) {
      const others = all("#covers button[aria-pressed=false]");
      others[Math.floor(Math.random()*others.length)].click();
      return;
    }
    const others = [...designs, ...extras].filter(style => style.tree !== card.tree);
    applyStyle(others[Math.floor(Math.random() * others.length)]);
  };

  function illustratedStyle({name,tree,paper,scene,garland}, i) {
    const [,light,base] = A.papers[paper];
    const star = (x,y,r) => `<path d="M0 -12Q1 0 9 0Q1 0 0 12Q-1 0 -9 0Q-1 0 0 -12" transform="translate(${x} ${y}) scale(${r})" fill="#fffbf1"/>`;
    const details = tree>=24 ? A.ornaments({items:decorationSet(tree)}) : `
        <use href="#star" x="136" y="77" width="88" height="88"/>
        <use href="#gift" x="116" y="337" width="89" height="89"/><use href="#parcel" x="186" y="359" width="63" height="63"/>`;
    const miniature = `<defs><linearGradient id="look-${i}" x2=".15" y2="1">
        <stop stop-color="${light}"/><stop offset="1" stop-color="${base}"/></linearGradient></defs>
      ${star(17,50,.62)}${star(82,9,.43)}${star(11,25,.3)}${star(88,38,.67)}
      <g transform="translate(28,5)">
        <path d="M2 60V25A22 22 0 0 1 46 25V60Z" fill="#411a2f" opacity=".23"/>
        <path d="M0 58V22A22 22 0 0 1 44 22V58Z" fill="url(#look-${i})"/>
        <path d="M2 56V22A20 20 0 0 1 42 22V56Z" fill="none" stroke="#d89c40" stroke-width=".7"/>
        <g transform="translate(-1.4 -3.2) scale(.13)">${A.fir(tree,"schemeFir"+i)}
          ${details}${garland===8 ? "" : `<path d="M122 209Q184 239 238 209M84 299Q172 343 275 299" fill="none" stroke="#f1ad2e" stroke-width="10"/>
          <path d="M122 209Q184 239 238 209M84 299Q172 343 275 299" fill="none" stroke="#fffde0" stroke-width="12" stroke-dasharray="13 19" stroke-linecap="round"/>`}
        </g>
      </g>`;
    return `<button type="button" data-look="${i}" aria-pressed="false" title="${name}" aria-label="${name}">
      <span aria-hidden="true" class="look-sample">${A.svg(miniature,"0 0 100 70")}</span>
      <span class="look-name">${name}</span></button>`;
  }
  const looks = $("looks");
  looks.innerHTML = designs.map(illustratedStyle).join("");
  all(".look-sample").forEach((el,i)=>el.style.background = A.backgrounds[designs[i].scene]);
  strip(looks);
  const buttons = Array.from(looks.children);
  buttons.forEach((b, i) => b.onclick = () => {
    if (detailId==="covers") selector.firstElementChild.click();
    applyStyle(designs[i]);
  });
  designs.forEach(({tree,name},i)=>{
    const button = document.createElement("button");
    button.dataset.theme = i;
    button.title = name;
    button.setAttribute("aria-label",name);
    button.innerHTML = A.svg(A.fir(tree,"try"+i),"12 102 332 334")+"<span>"+name+"</span>";
    button.onclick = () => {
      applyStyle(designs[i]);
      showStyles(false);
    };
    $("themes").append(button);
  });
  const changeLook = $("changeLook");
  function showStyles(show) {
    changeLook.setAttribute("aria-expanded",String(show));
  }
  changeLook.onclick = () => showStyles(changeLook.getAttribute("aria-expanded")!=="true");
  document.addEventListener("pointerdown",e=>{
    if (preview && !e.target.closest(".play-styles")) showStyles(false);
  });

  // Draw each garland in the palette, including the shape of its bulbs.
  all("#garlands button").forEach(button => {
    const kind = +button.dataset.value;
    const count = kind===4 ? 13 : kind>=9 ? 5 : 7;
    let strand = '<path d="M0 3Q50 27 100 3" stroke="#e2b979" stroke-width="1.6" fill="none"/>';
    for (let i=0; i<count && kind!==8; i++) {
      const x=100*(i+.5)/count, y=3+48*(x/100)*(1-x/100);
      strand += `<g transform="translate(${x} ${y}) rotate(${.32*(x-50)}) scale(.84)">${A.bulb(kind,i,true,true)}</g>`;
    }
    if (kind===8) strand = '<g stroke="#fff5e0" stroke-width="1.8"><circle cx="50" cy="16" r="10"/><path d="M43 9l14 14"/></g>';
    button.insertAdjacentHTML("afterbegin",A.svg(strand,"0 0 100 34"));
  });

  // The same collections become swipeable strips on small screens.
  function reveal(b) {
    if (!b || !b.clientWidth) return;
    const row = b.parentElement;
    if (row.scrollWidth<=row.clientWidth) return;
    const rect = b.getBoundingClientRect(), frame = row.getBoundingClientRect();
    if (rect.left<frame.left+2 || rect.right>frame.right-2) {
      row.scrollLeft += rect.left-frame.left+(rect.width-frame.width)/2;
    }
  }
  function revealChoice() {
    reveal($(detailId).querySelector('[aria-pressed="true"]'));
    reveal(looks.querySelector('[aria-pressed="true"]'));
  }
  function strip(row) {
    const wrap = document.createElement("div");
    wrap.className = "option-strip";
    row.before(wrap);
    const arrows = [-1,1].map(dir=>{
      const b = document.createElement("button");
      b.className = "browse";
      b.setAttribute("aria-label",(dir<0?"Previous ":"More ")+row.getAttribute("aria-label").toLowerCase());
      b.innerHTML = '<svg><use href="#back"/></svg>';
      b.onclick = ()=>row.scrollBy({left:dir*row.clientWidth*(row===looks?1:.82),behavior:quiet.matches?"instant":"smooth"});
      return b;
    });
    wrap.append(arrows[0],row,arrows[1]);
    function check() {
      arrows[0].disabled = row.scrollLeft<2;
      arrows[1].disabled = row.scrollLeft+row.clientWidth>=row.scrollWidth-2;
    }
    row.addEventListener("scroll",check,{passive:true});
    new ResizeObserver(check).observe(row);
    return check;
  }
  strip($("categories"));
  const settings = [
    ["trees","Tree"],["papers","Paper"],["garlands","Lights"],["covers","Cover"],["scenes","Backdrop"]
  ];
  const selector = document.createElement("div");
  selector.id = "choose-detail";
  selector.setAttribute("role","group");
  selector.setAttribute("aria-label","Customize a style");
  document.querySelector("#design .effects").after(selector);
  settings.forEach(([id,name], index) => {
    const choices = $(id), heading = choices.previousElementSibling;
    choices.setAttribute("role","group");
    choices.setAttribute("aria-label",heading.textContent);
    const detail = document.createElement("div");
    detail.id = id + "-detail";
    detail.className = "part-detail";
    heading.before(detail);
    detail.append(heading,choices);
    strip(choices);
    if (["trees","papers","scenes"].includes(id)) {
      const caption = document.createElement("p");
      caption.className = "choice-caption";
      caption.id = id.slice(0,-1)+"-caption";
      detail.append(caption);
    }
    detail.classList.toggle("active",!index);
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = name;
    b.setAttribute("aria-controls",detail.id);
    b.setAttribute("aria-pressed",String(!index));
    b.onclick = () => {
      detailId = id;
      for (const item of selector.children) {
        item.setAttribute("aria-pressed",String(item===b));
        $(item.getAttribute("aria-controls")).classList.toggle("active",item===b);
      }
      showCover();
      revealChoice();
    };
    selector.appendChild(b);
  });

  // The editor and player share one design. The fold and camera stay out of undo history.
  const music = makeChimes();
  const theatre = PaperStage(stage,A,fold,readNote,effect,onFrame);
  const slider = $("slider"), letter = $("letterDialog");
  const personal = $("personal");
  const quiet = matchMedia("(prefers-reduced-motion: reduce)");
  const symbol = (el,id) => el.querySelector("use").setAttribute("href","#"+id);
  let animation = 0;

  function effect(name) {
    if (name==="star" && !card.lights) {
      remember();
      card.lights = true;
      render();
    }
    music.play(name);
  }

  // One pull should cause one change, whether or not the browser also sends a click.
  all("[data-toggle]").forEach(b=>{
    const key = b.dataset.toggle;
    let start = null, pulled = false;
    function toggle() {
      remember();
      card[key] = !card[key];
      music.play(key);
      render();
    }
    b.onclick = e=>{
      if (!pulled || e.detail===0) toggle();
      pulled = false;
    };
    if (!hangers.contains(b)) return;
    b.onpointerdown = e=>{
      if (!e.isPrimary || e.button!==0) return;
      start = {id:e.pointerId, y:e.clientY};
      pulled = false;
      b.setPointerCapture(e.pointerId);
    };
    b.onpointerup = b.onpointercancel = b.onlostpointercapture = e=>{
      if (e.pointerId!==start?.id) return;
      pulled = e.type==="pointerup" && e.clientY-start.y>=10;
      if (pulled) toggle();
      start = null;
    };
  });

  let openTip, hasStar, letters = [], letterIndex = 0;
  function configureSurprise() {
    const boxes = gifts();
    letters = boxes.filter(item=>item[5]?.trim()).map(item=>({item,text:item[5]}));
    const marked = letters.length;
    if (card.note.trim()) letters.unshift({text:card.note});
    const note = letters.length>0;
    hasStar = card.items.some(([id])=>A.isStar(id));
    const hint = marked ? "Tap a gift with an envelope." :
      note && boxes.length ? "Tap a gift to read the note." :
      hasStar ? "Tap the star for a sparkle." : "Pull a charm for snow or lights.";
    openTip = "Drag to turn. "+hint;
    const button = $("noteBtn");
    button.querySelector("span").textContent = letters.length>1 ? "Read notes" : note ? "Read note" : "Twinkle";
    button.title = letters.length>1 ? "Read all "+letters.length+" notes" : note ? "Read your note" : "Make the star sparkle";
    symbol(button,note ? "letter" : "spark");
    button.hidden = !note && !hasStar;
  }
  // Only the first opening is an invitation. Refolding leaves Save and Replay available.
  function invitation(waiting) {
    document.body.classList.toggle("awaiting",waiting);
    $("openHint").hidden = !waiting;
    $("dock").hidden = $("tip").hidden = waiting;
  }
  $("openHint").onclick = () => {
    fold(1);
    $("theatre").focus({preventScroll:true});
  };
  function onFrame(amount) {
    const pct = Math.round(amount*100);
    const canvas = $("theatre");
    const dark = A.darkScene(card.scene) || (card.lights && amount>.64);
    stage.classList.toggle("dark",dark);
    if (canvas.dataset.fold!==String(pct)) {
      canvas.dataset.fold = String(pct);
      slider.value = String(pct);
      slider.style.setProperty("--position",pct+"%");
      slider.setAttribute("aria-valuetext",pct===100?"Fully open":pct===0?"Closed":pct+"% open");
    }
    if (!$("openHint").hidden && amount>.02) invitation(false);
    const text = amount<=.02 ? "Tap the cover or pull it down to open." :
      amount<.92 ? "Slide to unfold the paper. Drag sideways to turn." : openTip;
    if ($("tip").textContent!==text) $("tip").textContent = text;
    if (hangers.hidden !== (amount<.92)) {
      hangers.hidden = amount<.92;
      $("dock").classList.toggle("unfolded",!hangers.hidden);
    }
  }
  function fold(value,manual=false) {
    const previous = lastTarget;
    lastTarget = Math.min(1,Math.max(0,value));
    const open = lastTarget>.5;
    const label = open?"Close":"Open";
    $("foldLabel").textContent = label;
    $("toggleFold").setAttribute("aria-label",label+" card");
    $("toggleFold").setAttribute("aria-expanded",String(open));
    theatre.foldTo(lastTarget,manual);
    if (!manual && lastTarget!==previous) music.play(open?"open":"close");
  }

  function stopReplay() {
    if (!animation) return;
    cancelAnimationFrame(animation);
    animation = 0;
    theatre.stop();
    $("replay").querySelector("span").textContent = "Replay";
    $("replay").setAttribute("aria-label","Replay opening and turn");
    $("replay").title = "Replay opening and turn";
    symbol($("replay"),"rotate");
  }
  function replay() {
    if (animation) return stopReplay();
    if (quiet.matches) {
      fold(1);
      theatre.view(-30,15);
      return;
    }
    $("replay").querySelector("span").textContent = "Stop";
    $("replay").setAttribute("aria-label","Stop replay");
    $("replay").title = "Stop replay";
    symbol($("replay"),"stop");
    const start = performance.now() + (theatre.progress()>.02 ? 1350 : 300);
    fold(0);
    theatre.view(-7,13);
    // Milliseconds from opening, followed by the horizontal angle. Pause at the side.
    const turns = [[0,-7],[1140,-16],[1310,-16],[2780,-64],[3210,-64],[5310,43],[6700,-21],[6970,-21]];
    function step(now) {
      const t = now-start;
      if (t>=0) {
        if (lastTarget!==1) fold(1);
        const index = turns.findIndex(([end])=>end>t);
        if (index<0) return stopReplay();
        const [a,x] = turns[index-1], [b,y] = turns[index];
        const f = (t-a)/(b-a);
        theatre.view(x+(y-x)*(.5-.5*Math.cos(Math.PI*f)),13+(x===y?0:3*Math.sin(Math.PI*f)));
      }
      animation = requestAnimationFrame(step);
    }
    animation = requestAnimationFrame(step);
  }

  function mode(play,recipient=false) {
    stopReplay();
    preview = play;
    guest = recipient;
    selected = -1;
    $("maker").classList.toggle("preview",play);
    $("snowOptions").hidden = true;
    document.body.classList.toggle("is-playing",play);
    document.body.classList.toggle("expanded",!play);
    document.body.classList.toggle("visiting",guest);
    document.body.classList.toggle("sealed",CardShare.offline);
    $("edit").hidden = play;
    pieces.inert = play;
    showStyles(false);
    $("themes").parentElement.hidden = guest;
    personal.hidden = CardShare.offline;
    const label = guest ? (senderView?"Back":"Make your own") : "Edit card";
    personal.querySelector("span").textContent = label;
    personal.setAttribute("aria-label",label);
    personal.title = label;
    symbol(personal,guest&&senderView?"back":"pencil");
    document.body.classList.toggle("sender-view",Boolean(guest&&senderView));
    $("seeRecipient").hidden = guest;
    $("shareMenu").hidden = true;
    $("sendKeep").setAttribute("aria-expanded","false");
    showLetter(false);
    invitation(guest);
    hangers.hidden = true;
    $("dock").classList.remove("unfolded");
    if (!preview) choose(editorTab);
    render();
    window.scrollTo(0,0);
  }

  function showNote(index) {
    letterIndex = (index+letters.length)%letters.length;
    const {item,text} = letters[letterIndex];
    writeLetter(letter,text,item?.[0]);
    $("letterNav").hidden = letters.length<2;
    $("letterNumber").textContent = `Note ${letterIndex+1} of ${letters.length}`;
    letter.scrollTop = 0;
    music.play("gift");
  }
  function readNote(x,y,index) {
    if (theatre.progress()<.92 || document.querySelector("dialog[open]")) return;
    stopReplay();
    const item = card.items[index];
    const position = item?.[5]?.trim() ? letters.findIndex(entry=>entry.item===item) : 0;
    if (!letters.length || (item && !item[5]?.trim() && !card.note.trim())) {
      if (hasStar) theatre.flare();
      else {
        remember();
        card.snow = !card.snow;
        render();
        music.play("gift");
      }
      return;
    }
    showNote(position);
    letter.style.setProperty("--dx",(x?x-innerWidth/2:0)+"px");
    letter.style.setProperty("--dy",(y?y-innerHeight/2:55)+"px");
    letter.showModal();
    letter.scrollTop = 0;
  }
  $("noteBtn").onclick = ()=>readNote();
  $("prevLetter").onclick = ()=>showNote(letterIndex-1);
  $("nextLetter").onclick = ()=>showNote(letterIndex+1);
  letter.onkeydown = e=>{
    if (letters.length>1 && ["ArrowLeft","ArrowRight"].includes(e.key)) {
      e.preventDefault();
      showNote(letterIndex+(e.key==="ArrowLeft" ? -1 : 1));
    }
  };
  $("returnToTree").onclick = ()=>letter.close();
  for (const dlg of all("#maker dialog")) {
    dlg.onclick = e=>{
      const r = dlg.getBoundingClientRect();
      if (e.target===dlg && (e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom)) dlg.close();
    };
  }

  function pose() {
    return {amount:lastTarget, yaw:theatre.angle(), pitch:theatre.tilt()};
  }
  function play(view) {
    mode(true);
    fold(view.amount,true);
    theatre.restore(view.yaw,view.pitch);
    $("theatre").focus({preventScroll:true});
  }
  let lastView;
  const closed = {amount:0,yaw:-8,pitch:13};
  $("preview").onclick = ()=>play(!$("coverSheet").hidden ? closed : lastView || closed);
  personal.onclick = ()=>{
    if (senderView) {
      // Playing with the recipient preview must not change the sender's snow or lights.
      const {draft,view} = senderView;
      senderView = null;
      card = draft;
      play(view);
    } else if (guest) {
      location.assign(location.pathname);
    } else {
      lastView = pose();
      mode(false);
      $("preview").focus({preventScroll:true});
    }
  };
  CardShare.setup(()=>card,()=>theatre.savePicture(),()=>{
    senderView = {draft:structuredClone(card),view:pose()};
    mode(true,true);
    fold(0,true);
    theatre.restore(closed.yaw,closed.pitch);
  });

  $("toggleFold").onclick = ()=>fold(lastTarget>.5?0:1);
  slider.oninput = ()=>{
    const next = Number(slider.value)/100;
    if ((next>.5)!==(lastTarget>.5)) music.play(next>.5?"open":"close");
    fold(next,true);
  };
  $("left").onclick = ()=>{theatre.view(theatre.angle()-28);music.play("turn");};
  $("right").onclick = ()=>{theatre.view(theatre.angle()+28);music.play("turn");};
  $("face").onclick = ()=>theatre.view(0,13);
  $("replay").onclick = replay;
  $("sound").onclick = ()=>{
    const on = music.set(!music.enabled());
    $("sound").setAttribute("aria-pressed",String(on));
    symbol($("sound"),on?"music":"muted");
    $("sound").title = on?"Mute chimes":"Turn on chimes";
  };
  document.addEventListener("click",e=>{
    if (!preview && e.target.closest("#tray button,#matches button,[data-key]")) music.play("pick");
  });
  for (const event of ["pointerdown","keydown","click"]) {
    document.addEventListener(event,e=>{
      if (animation && !e.target.closest("#replay,#sound") && e.key!=="Tab") stopReplay();
    },true);
  }
  document.addEventListener("keydown",e=>{
    if (!preview || e.defaultPrevented || document.querySelector("dialog[open]") || e.target.matches("input")) return;
    if (e.key==="Escape" && changeLook.getAttribute("aria-expanded")==="true") {
      showStyles(false);
      return changeLook.focus();
    }
    if (e.key==="Escape" && (!guest || senderView)) return personal.click();
    if (e.ctrlKey || e.metaKey || e.altKey || e.target.closest("button") || e.target===$("theatre")) return;
    if (e.key===" ") {e.preventDefault();$("toggleFold").click();}
    if (e.key.startsWith("Arrow") || e.key==="Home") $("theatre").onkeydown(e);
  });
  document.addEventListener("visibilitychange",()=>{if(document.hidden)stopReplay();});
  quiet.addEventListener("change",stopReplay);

  function load() {
    for (const dlg of all("#maker dialog[open]")) dlg.close();
    let received, invalid = false;
    try {received = CardShare.read();}
    catch {invalid = true;}
    card = received || structuredClone(original);
    senderView = lastView = null;
    past = [];
    future = [];
    editorTab = "design";
    mode(Boolean(received),Boolean(received));
    fold(0,true);
    theatre.restore(closed.yaw,closed.pitch);
    document.documentElement.classList.remove("opening-card");
    notice(invalid?"This card link is incomplete. Ask the sender for the full link or make a new card here.":"");
  }
  if (!CardShare.offline) window.addEventListener("hashchange",load);
  load();
})();
