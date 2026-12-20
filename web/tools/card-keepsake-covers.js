// New holiday prints. The cut shapes stay simple enough to read in the picker;
// the full-size covers add the veins, engraving and glints of light.
function keepsakeCovers({edition, border, pair, stars, snow, gradient, repeat, shine}) {
  const ivory = "#fff7e2", gold = "#e7bc76", brass = "#aa7138";
  const cut = (fill,d) => `<path fill="${fill}" d="${d}"/>`;
  const stroke = (ink,w,d) => `<path fill="none" stroke="${ink}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" d="${d}"/>`;
  const dot = (fill,x,y,r,ry=r) => `<ellipse fill="${fill}" cx="${x}" cy="${y}" rx="${r}" ry="${ry}"/>`;
  const ring = (ink,x,y,r,w=1) => `<circle fill="none" stroke="${ink}" cx="${x}" cy="${y}" r="${r}" stroke-width="${w}"/>`;
  const place = (x,y,a,k,s) => `<g transform="translate(${x} ${y}) rotate(${a}) scale(${k})">${s}</g>`;
  const stamp = (id,x,y,a=0,k=1) => `<use href="#${id}" transform="translate(${x} ${y}) rotate(${a}) scale(${k})"/>`;
  const fade = (opacity,s) => `<g opacity="${opacity}">${s}</g>`;
  const tint = id => `url(#${id})`;
  const sky = (id,...colors) => `<defs><linearGradient id="${id}-sky" x2="0" y2="1">
    ${colors.map((c,i)=>`<stop offset="${i/(colors.length-1)}" stop-color="${c}"/>`).join("")}
    </linearGradient></defs>` + cut(tint(id+"-sky"),"M0 0H360V480H0Z");
  const halo = (id,c) => `<radialGradient id="${id}"><stop stop-color="${c}"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient>`;
  const edge = color => border(9,color)+fade(.72,border(14,color,".4 5"));
  const berries = [[-9,-6],[8,-9],[2,6]].map(([x,y])=>
    dot("#871f2c",x,y+1,8.5)+dot("#cf433a",x,y,8)+dot("#ff9073",x-2,y-3,2.3)).join("");
  const needles = stroke("#633c31",2,"M0 0Q38-6 87 0")+repeat(17,i=>{
    const x=i*4.7, y=-3*Math.sin(i*.18), w=15-i*.47;
    return place(x.toFixed(1),y.toFixed(1),0,1,cut(i%3?"#327060":"#144b47",`M0 0Q3 -9 21 -${w}Q12 -3 0 2`)+
      cut(i%3?"#47846a":"#5f9373",`M0 0Q5 11 21 ${w}Q14 4 0 -1`));
  });

  function lantern(id) {
    const metal=tint(id+"-metal");
    return sky(id,"#092b32","#15545a","#367876")+
      `<defs>${gradient(id+"-metal","#ffdc84","#955432")}${gradient(id+"-glass","#9c4d19","#ffab31")}
        ${halo(id+"-glow","#ffc455")}${halo(id+"-wax","#fffc9d")}
        <g id="${id}-pine">${needles}</g></defs>`+
      dot(tint(id+"-glow"),180,287,179)+fade(.65,place(0,147,0,1,snow(70,360,232)))+
      cut("#b6d0c5","M0 360Q85 363 131 377Q303 366 360 345V480H0Z")+
      cut("#e6e8d9","M0 397Q229 362 360 381V480H0Z")+
      dot("#829b91",177,392,109,8)+dot("#ffe1a0",179,390,80,6)+
      ring("#532f21",180,155,21,6)+ring(gold,180,154,21,3)+
      cut("#522a20","M166 162H194L201 183Q214 197 251 213L250 222H110L109 213Q146 197 159 183Z")+
      cut(metal,"M164 168H196V187H164ZM160 185H200Q217 207 248 214H112Q153 197 160 185")+
      cut("#88412a","M180 168H193V187L223 211H201L189 187H180Z")+
      repeat(5,i=>dot("#53291e",168+6*i,178,1.7,4))+
      stroke("#ffe4a3",3,"M163 166H197M157 187H203M116 214H244")+
      cut(tint(id+"-glass"),"M118 222H242L230 365H130Z")+
      dot(tint(id+"-wax"),180,299,61,75)+
      cut("#ffebb3","M159 307Q178 301 201 307V364H159Z")+
      cut("#ce6b27","M188 306L201 307V363H194Z")+
      dot("#fffcd2",180,307,21,4)+stroke("#70351b",3,"M180 306l-1-10")+
      cut("#fffeec","M179 296C152 288 185 269 177 245C189 266 204 292 179 296")+
      pair(stroke("#7d4024",5,"M119 221L132 363M143 221L150 363")+
        stroke("#f9be53",2,"M121 222L134 360M145 222L152 360")+
        stroke("#ffeea1",2,"M130 233L133 271M134 277l.5 6"))+
      cut("#6b3121","M121 357H239V369L250 383V392H110V383L121 369Z")+
      cut(metal,"M121 360H239V367H121ZM124 372H235L245 383H114Z")+
      stroke("#ffdc86",3,"M110 386H250M123 361H237")+
      repeat(8,i=>dot("#5f2a1a",138+i*12,377,2.6))+
      stroke("#fffcee",5,"M132 210Q143 209 155 196M113 386H132")+
      repeat(2,i=>place(i?277:83,387,i?-171:-9,.91,
        stamp(id+"-pine",0,0,-145,.89)+stamp(id+"-pine",0,0,165,.85)+
        stamp(id+"-pine",0,0,24,.7)+place(0,0,0,1,berries)))+
      stars(ivory,[[56,205,6],[280,177,8],[87,291,5],[300,312,5],[121,147,4]])+edge(gold);
  }

  // Wing tips, tail and bill are separate chips so the birds keep their
  // silhouettes as the whole skein recedes towards the light.
  function geese(id) {
    const bird = cut("#35415e","M-12 3Q-29-14-33-29L-42-49L-32-45Q-15-32-4-7L6 2Z")+
      cut("#fcf2e0","M-20-32Q-11-27 0-12L6 1L-9 2Q-17-12-20-32")+
      cut("#e8ddd2","M-43 6L-58-2L-33 1Q-18-6 0 0Q13 8 36 0Q45-9 53-3L57 2L46 5Q25 6 12 12Q-12 22-43 6Z")+
      cut("#fffdf4","M-43 5L-18-3L-4 1Q17 9 40-2Q50-10 54 0L45 3Q24 4 7 11Q-12 14-43 5")+
      cut("#a04f34","M54-1L67 1L54 3Z")+dot("#20283b",49,-1,1.5)+
      cut("#27304b","M-4 5L-55-13L-79-31L-69-30L-83-40L-71-38L-83-48L-66-42L-80-54L-61-48L-72-60L-38-45L-21-21Z")+
      cut("#f8eee1","M-6 6Q-32-1-57-22L-44-21Q-54-26-62-33L-46-31L-61-43Q-23-42-12-23L5 4Q3 10-6 6Z")+
      stroke("#c3c5cf",2,"M-28-16L-12-6M-39-17L-21-8M-42-27L-32-24");
    return sky(id,"#262843","#434263","#d8857c","#ffe6b5","#786a82","#172542")+
      `<defs><g id="${id}-wing">${bird}</g>${halo(id+"-glow","#ffcf93")}</defs>`+
      dot(tint(id+"-glow"),204,256,148)+dot("#ffebc0",204,256,73)+
      cut("#f5b294","M0 266L173 271L65 273L103 277L0 280ZM360 232L231 239L360 241Z")+
      cut("#af7380","M0 307L63 297L92 298L155 313L201 303L216 306L293 284L360 279V358H0Z")+
      cut("#675774","M0 290L47 293L76 306L88 304L127 326L209 329L238 335L333 328L360 311V354H0Z")+
      cut("#464363","M360 290Q306 303 243 332L119 344H360Z")+
      cut("#2c3454","M0 312L30 317L76 336L139 347H0ZM360 321L243 342H360Z")+
      cut("#ffdbac","M0 346H360V354L219 350L272 356L151 353L178 350L0 353ZM169 361L256 362L198 365L215 370L138 369L184 366Z")+
      stroke("#efa88f",2,"M101 360h31m12 17h82m27-11h36m-132 22h32m-6 8h18")+
      stamp(id+"-wing",102,187,-8,.51)+stamp(id+"-wing",242,166,-11,.45)+
      stamp(id+"-wing",135,265,-8,1.13)+stamp(id+"-wing",283,244,-7,.69)+
      pair(place(0,415,0,1,repeat(9,i=>place(i*8,4*i,(i*47)%42-.5,1-i*.045,
        stroke("#1d2b46",2,"M0 0Q-13-49 2-97")+cut("#1d2b46","M1-95Q-5-106 7-120Q9-110 1-95M-3-15Q-2-59 26-78Q7-48-3-15")))))+
      cut("#1b2943","M0 388Q66 413 174 415Q282 414 360 388V480H0Z")+
      stars("#ffdfaf",[[126,137,4],[220,151,3],[55,241,5],[310,215,5],[91,288,3]])+border(10,gold);
  }

  function winterRose(id) {
    const leaf = cut("#204d42","M0 0Q-24-32-4-71L0-79L1-70Q29-46 0 0")+
      cut("#54836a","M0 0Q-24-32-4-71L0-79Q-5-37 0 0")+
      stroke("#cab572",1.3,"M0 2Q-4-46 0-73M-2-17L9-36M-2-29L-11-48M-2-39L8-52");
    const petal = cut("#c2a779","M0 6Q-50-19-28-52Q-16-71 7-64Q40-65 31-31Q23-9 0 6")+
      cut(tint(id+"-silk"),"M0 5Q-49-19-27-51Q-16-69 7-63Q41-61 29-31Q23-10 0 5")+
      stroke("#d6b9a8",1,"M0-11Q2-34 14-49M-4-10Q-11-25-11-44M-5-16L-19-36");
    const bloom = repeat(5,i=>place(0,0,i*72,1,petal))+
      dot("#7f923e",0,0,14)+repeat(18,i=>place(0,0,i*20,i%2?.8:1,
        stroke("#d8a438",2,"M0 0L1-22")+dot("#ecae30",1,-22,2.9)+dot("#8b4b1e",1,-24,1)))+
      dot("#486634",0,0,7)+repeat(5,i=>place(0,0,72*i,1,dot("#ebce68",0,-6,2)));
    return sky(id,"#fff9df","#eed7b7","#fff6e0")+
      `<defs>${gradient(id+"-silk","#fffff5","#f5c8bf")}<g id="${id}-leaf">${leaf}</g><g id="${id}-flower">${bloom}</g></defs>`+
      dot("#94a689",180,274,126,140)+
      `<ellipse cx="180" cy="274" rx="131" ry="145" stroke="#b78443" fill="none" stroke-width="1.6"/>`+
      stroke("#355940",3,"M148 410Q164 296 213 217M144 410Q147 258 88 192M150 404Q201 335 284 304")+
      [[159,343,-74,1.23],[150,346,-48,1.25],[152,349,-97,1.04],[217,226,-12,.94],
       [201,224,22,1.07],[202,232,56,1.3],[127,275,-54,1.2],[123,249,-16,1.07],
       [219,324,57,1.32],[216,329,93,1.28],[197,343,124,.97],[168,351,158,.85]]
        .map(args=>stamp(id+"-leaf",...args)).join("")+
      place(111,193,-35,.9,berries)+place(290,262,18,.9,berries)+place(94,341,7,1.15,berries)+
      place(247,355,64,1.1,berries)+stamp(id+"-flower",213,216,-14,1.03)+
      stamp(id+"-flower",191,319,54,.8)+stamp(id+"-flower",132,267,14,.96)+
      stars("#a3793f",[[60,179,7],[50,369,6],[73,395,3],[310,197,6],[288,383,7]])+edge("#b78553");
  }

  const ribbon = cut("#8e2233","M0 1Q-4 38-43 60L-29 61L-28 74Q8 44 4 2Q21 24 28 59L36 49L48 54Q35 13 0 1")+
    cut("#cf3843","M-5 2Q-19 21-50 8Q-66-28-44-27Q-12-21-5 2M2 1Q23-28 49-20Q59-18 50 11Q25 23 2 1")+
    cut("#82172d","M-7 4Q-48-13-48 6Q-27 14-7 4M8 4Q43-9 47 9Q24 14 8 4")+
    stroke("#fb8169",2.4,"M-48-20Q-29-22-13-6M17-5Q35-20 48-15")+
    dot("#a32236",0,1,10,12)+dot("#db4247",-2,-2,7,9);
  function skates(id) {
    const blade = stroke("#33435a",5,"M-24 115V139M47 114V139M-49 139H100Q116 139 116 127")+
      stroke("#f4f8ed",1.8,"M-48 137H100Q111 137 115 129")+
      cut("#42546b","M-29 137L-36 118H-19ZM34 119H60L48 139Z");
    const boot = cut("#573b39","M-41 97H101L99 111Q58 120 20 112Q-6 101-11 113V121H-42Z")+
      cut("#bb7247","M-40 96H99V106Q63 115 29 110Q-8 98-42 109Z")+
      cut(tint(id+"-leather"),"M-41 0L26-6Q30 57 63 71C109 72 106 102 99 105Q65 115 26 104Q-4 96-42 105Q-48 81-38 59Z")+
      cut("#e1cbbb","M-41 0L-30 0L-27 49Q-27 71-2 78L20 98Q-19 94-42 105Q-48 81-38 59Z")+
      stroke("#cfab8b",1.6,"M-38 67Q-13 64 3 85L12 99M67 73Q54 85 58 109M-19 11Q-19 51-8 67")+
      cut("#faffff","M-49-2Q-46-16-26-10Q-9-22-1-14Q32-19 32-3Q41 16 22 17Q13 23 1 17Q-9 25-22 19Q-52 28-49-2")+
      stroke("#e0eff3",2.4,"M-45 8Q-47-4-37-5M-23 1Q-12-9-7-3M12-5Q26-9 26-1")+
      stroke("#e0cfbc",1.6,"M-17 32L-16 38M-14 48L-12 53M-9 60L-6 64M-30 87L-22 88M-16 89L-9 90M-3 92L4 94M10 95L16 97M22 98L28 99M35 100L43 101M49 102L56 102M64 102L72 102M79 101L86 100")+
      [[14,26],[16,37],[19,48],[24,58],[32,67],[42,74]].map(([x,y],i)=>place(x,y,-i*8,1,
        dot("#a56a3b",0,0,4)+stroke("#913244",3.1,"M0 0L16-3"))).join("")+
      shine(-8,44,7,brass)+blade;
    return sky(id,"#ebf5ef","#93c0cf","#729eb9")+
      `<defs>${gradient(id+"-leather","#fffdfa","#f9ebd8")}<g id="${id}-skate">${boot}</g></defs>`+
      fade(.74,place(0,135,0,1,snow(68,360,295)))+
      repeat(6,i=>place([51,309,64,269,153,321][i],[222,238,385,173,395,285][i],i*18,1-i*.05,
        repeat(6,j=>place(0,0,j*60,1,stroke("#edf9ff",2,"M0 0V21M-5 12L0 16L5 12")))))+
      stroke("#7b243d",4,"M110 231Q124 171 180 153Q232 153 231 241M139 231Q148 203 180 153Q198 178 207 244")+
      `<g transform="translate(129 219) scale(-1 1) rotate(-11)">${stamp(id+"-skate",0,0,0,.79)}</g>`+
      stamp(id+"-skate",214,242,-6,.98)+place(180,157,8,.92,ribbon)+edge(ivory);
  }

  function fjord(id) {
    const sea = "#081e37";
    return sky(id,"#091332","#163759","#3884a0","#a8cfd2")+
      `<defs>${gradient(id+"-surf","#4c8d9d",sea)}${halo(id+"-light","#f2bf6e")}</defs>`+
      fade(.65,place(0,119,0,1,snow(31,360,98)))+
      dot(tint(id+"-light"),219,204,97)+dot("#ffdc8e",219,204,57)+
      ring("#f7d68f",219,204,62,.8)+
      cut("#ffe8b9","M0 218L137 211L97 217L158 219L89 222ZM360 159L227 171L360 165Z")+
      cut("#376785","M0 234L44 212L76 217L142 269L204 234L229 245L297 178L360 202V325H0Z")+
      cut("#cce6de","M172 264L204 234L229 245L297 178L360 202L320 196L302 190L308 202L295 195L272 228L278 209L230 253L203 241Z")+
      cut("#244e73","M360 183L266 232L234 271L176 293L360 299ZM0 153L61 191L82 217L104 227L158 292H0Z")+
      cut("#a2c7d0","M0 153L61 191L82 217L104 227L71 217L45 199L63 226L21 184L0 174ZM360 183L266 232L315 216L304 227L340 207L360 202")+
      cut("#112d53","M0 204L23 223L54 228L87 268L145 296H0ZM360 209L325 242L305 246L291 264L251 277L228 298H360Z")+
      cut(tint(id+"-surf"),"M0 295H360V480H0Z")+
      cut(sea,"M0 240L44 271L65 273L95 302L131 309H0ZM360 253L307 268L282 290L207 298L360 296Z")+
      repeat(22,i=>{
        const x=(i*177)%313, y=301+5*i;
        return stroke(i%2?"#69a6af":"#38718a",1,`M${x} ${y}h${11+i*47%53}`);
      })+
      repeat(17,i=>stroke(i%3?"#efc177":"#fff0b2",i%3?1:2,`M${192+i*13%23} ${301+i*7}h${42-i*2}`))+
      cut("#ee985b","M167 212L198 218L167 223Z")+
      stroke("#162941",3,"M166 211V351")+
      cut("#ffefcf","M160 226Q136 274 79 325Q118 315 160 327ZM172 237Q184 299 241 331Q206 324 172 330Z")+
      cut("#d7a761","M160 226Q120 307 81 324Q136 274 160 226ZM172 237Q176 314 176 328L172 330ZM194 297Q216 316 236 325L229 321Z")+
      stroke("#e5b468",1,"M155 252Q135 298 114 309M156 269Q147 297 136 311M153 316L111 317")+
      cut("#b64236","M78 334L132 342L234 339L210 358H104Z")+
      cut(sea,"M83 341L202 350L231 342L207 358H108Z")+
      stroke(ivory,1.6,"M70 358H217L231 353L258 354M90 368H132M176 364H221")+
      fade(.7,cut("#152d49","M122 360L207 364L161 368L191 371L121 378L169 381L132 387L149 395L89 380L106 372L77 368Z"))+
      stars("#ffdf9c",[[112,162,9],[67,183,3],[310,159,4],[151,144,4]])+edge(gold);
  }

  function fox(id) {
    const russet=tint(id+"-fur"), white="#fff7e6", dark="#3b2231";
    const birch = cut("#dbe3dc","M-10 0L-7-240L-25-287L-9-260L-2-355L4-326L6-194L32-240L7-182L14 0Z")+
      cut("#8db0ac","M9 0L2-309L4-325L6-194L32-240L7-182L14 0")+
      stroke("#4c7474",2,"M-8-208h8M-7-232h4M-8-174h9M4-127h4M-7-114h10M-7-108h5M-7-75h5");
    const cheek = cut("#fffcf1","M-48-4Q-28-18-8 13L0 16V29Q-31 14-51 14L-46 9L-54 7Z")+
      stroke(dark,3.3,"M-31-4Q-24 5-16-4")+stroke("#d69456",1.6,"M-30-12L-21-15");
    const face = cut("#9f361e","M-49-2Q-46-28-53-65Q-26-59-15-40H15Q24-62 48-72Q48-43 42-9Z")+
      cut(dark,"M-40-23L-47-56Q-31-50-20-36ZM19-37Q30-51 43-61L35-21Z")+
      cut(russet,"M-54 8Q-43-41-4-44Q33-44 50-5L56 9Q22 17 0 27Q-27 10-54 8Z")+
      cut("#de6130","M-4-44L1-30L14-42L4-28L21-35Q9-25 5-12L0 10L-4-14L-16-32L-6-27L-13-41L0-28Z")+
      cheek+`<g transform="scale(-1 1)">${cheek}</g>`+
      cut("#ffe7c3","M-8 9L0 2L7 11L0 23Z")+cut(dark,"M-8 13Q-9 8 0 9Q10 8 8 13L1 20H-2Z");
    return sky(id,"#162f39","#578580","#e6ebe0")+
      `<defs>${gradient(id+"-fur","#f49a46","#c7411c")}<g id="${id}-birch">${birch}</g></defs>`+
      fade(.31,stamp(id+"-birch",123,302,-2,.47)+stamp(id+"-birch",206,298,7,.47)+stamp(id+"-birch",242,304,3,.49))+
      fade(.44,stamp(id+"-birch",92,306,-5,.46)+stamp(id+"-birch",256,285,13,.44))+
      cut("#85a8a2","M0 204Q58 217 131 245Q251 272 360 202V342H0Z")+
      stamp(id+"-birch",57,290,-11,.73)+stamp(id+"-birch",293,291,14,.74)+
      stroke("#dbe3dc",2,"M37 181L63 147L80 143M57 155L58 139M318 173L298 151L283 147M303 156L306 138")+
      cut("#b7d1c8","M0 250Q167 290 360 232V341H0Z")+
      cut("#f9f8ee","M0 283Q67 258 165 294Q310 258 360 277V480H0Z")+
      cut("#dbe9e7","M0 358Q96 400 227 374Q308 363 360 338V414Q258 388 164 408Q84 416 0 391Z")+
      dot("#9ebcb8",180,369,142,15)+
      cut(russet,"M57 335C73 285 133 226 214 232C304 234 342 344 285 368L118 368Z")+
      cut("#a9381c","M118 305Q146 275 172 303L169 288L183 299L184 279L195 287Q197 259 218 253Q202 270 201 287Q222 281 248 295C202 282 197 321 236 331L184 357L96 336Z")+
      cut("#813520","M46 331Q60 302 91 305Q134 300 158 345Q210 326 237 351Q166 383 74 360Z")+
      cut(russet,"M311 304C337 391 217 407 92 354Q88 333 117 332C188 344 271 318 270 278Z")+
      cut(white,"M171 335L154 340L176 344L159 350L184 357L164 360L180 371Q95 368 48 336Q66 324 109 333Q137 338 171 335Z")+
      place(117,306,-9,1.21,face)+
      stroke("#ffbc61",1.5,"M232 337Q256 333 268 321M242 340Q265 338 288 315M250 348Q283 342 301 325")+
      fade(.86,place(0,127,0,1,snow(66,360,235)))+border(9,"#c79149");
  }

  function hare(id) {
    const warm="#fff4d9", ash="#b79dab";
    const ears = cut("#543146","M180 246Q119 203 122 151Q140 119 197 239Q180 157 215 139Q240 146 206 249Z")+
      cut(warm,"M179 253C160 228 105 158 132 148Q159 142 196 244Q188 151 216 142Q236 156 207 252Z")+
      cut("#d88e7b","M181 236Q127 175 133 157Q153 149 181 236M201 226Q190 175 214 151Q223 177 201 226")+
      cut("#eba786","M181 236Q151 180 133 157Q153 149 181 236M201 226Q190 175 214 151Q205 147 201 226");
    const wheat = stroke(gold,1.8,"M0 0Q23-62 6-143")+
      repeat(8,i=>place(i<4?11:12,-55-i*11,i%2?44:-49,.6+i*.04,
        cut(i%2?"#d48157":"#e5ad64","M0 0Q-10-14 0-31Q9-13 0 0")+
        stroke("#ffe5a1",1,"M0 0V-23")));
    return sky(id,"#3c1f40","#873756","#c56a62")+
      `<defs>${gradient(id+"-coat","#fffef5","#dbcdd1")}<g id="${id}-wheat">${wheat}</g></defs>`+
      dot("#d58365",180,261,113)+ring("#f5b674",180,261,117)+
      stars("#ffe2ae",[[251,194,7],[259,212,3],[244,207,3]])+
      cut("#8a4051","M0 298Q174 325 360 258V396H0Z")+
      cut("#54213e","M0 320Q104 304 226 346Q307 338 360 301V480H0Z")+
      stamp(id+"-wheat",55,370,-9,1.04)+stamp(id+"-wheat",66,378,12,1.24)+
      stamp(id+"-wheat",290,383,13,.87)+stamp(id+"-wheat",282,375,-3,.72)+
      dot("#351e39",172,380,109,11)+
      dot(warm,90,336,22,21)+cut("#c1a6ae","M70 345Q97 350 101 313L107 356Q81 367 70 345")+
      cut(tint(id+"-coat"),"M126 378Q71 359 104 302Q121 276 147 270Q165 267 174 242Q207 199 243 239L263 258Q262 276 226 277Q244 293 217 337L224 366Q246 371 238 379Z")+
      cut(ash,"M192 301Q174 325 191 369H153L169 351Q158 335 174 324Z")+
      cut("#fff6e4","M220 330Q222 344 216 351L224 367Q250 370 243 378H204L194 327Z")+
      cut("#c8aeb9","M139 374Q101 339 136 308C163 293 204 324 162 359L186 372Z")+
      cut(tint(id+"-coat"),"M123 364Q94 334 129 301C161 281 199 313 162 354Q204 359 193 377H141Z")+
      cut(warm,"M100 323Q118 265 178 267L156 271L165 273L152 280L158 281Q114 290 100 323")+
      ears+cut("#fffaea","M164 268Q177 220 214 223Q238 225 253 251L261 255L243 257Q223 264 208 250Q187 263 180 271Z")+
      cut("#d9c4bc","M192 254Q197 270 226 277L215 284L224 284L211 290Q214 303 229 305L213 315Q182 299 192 254Z")+
      cut(ivory,"M195 257Q205 266 222 270Q212 272 214 280L221 278L217 286L225 286Q216 292 225 298L231 296L219 311Q196 300 195 257")+
      stroke("#906068",1.5,"M259 258Q251 269 242 264M242 255Q270 247 282 252M242 259L281 264")+
      dot("#54213a",258,258,5,3)+dot("#d28e8c",219,262,5,3)+
      dot("#b57850",222,244,8,7)+dot("#2b1a28",223,244,6.5)+dot(ivory,225,242,2)+
      stroke("#914b34",1.3,"M216 236Q221 233 227 235")+
      place(46,376,51,.73,berries)+place(294,376,-51,.95,berries)+
      stars("#ffdda6",[[85,164,6],[260,149,4],[304,191,9],[46,214,7],[97,258,4],[260,329,6]])+
      fade(.8,place(0,132,0,1,snow(52,360,244)))+edge(gold);
  }

  function bauble(id) {
    const pine = cut("#193d48","M0 0L-14-2L-7-17L-11-14L-5-32L-7-31L0-50L8-28L6-30L12-14L8-17L13-3Z")+
      cut("#d2dee3","M0-50L-3-32L-7-31ZM-5-32L0-17L-5-21L-11-14ZM-7-17L-4-10L-14-2ZM8-16L5-10L12-5Z");
    const satin = cut("#f8daa0","M155 189V162Q182 151 205 162V189Z")+
      repeat(7,i=>stroke("#a7733a",2,`M${159+i*7} 162v20`))+
      stroke("#feeeb2",5,"M155 162H205M155 179H205");
    const glass = tint(id+"-glass");
    return sky(id,"#062f33","#165749","#073635")+
      `<defs>${gradient(id+"-glass","#d6fcf1","#315470")}${gradient(id+"-land","#1a3050","#8bafd1")}
        ${gradient(id+"-ice","#fffddf","#a4bfce")}${halo(id+"-shine","#fffae3")}
        <g id="${id}-pine">${pine}</g>
        <clipPath id="${id}-print"><circle cx="180" cy="290" r="103"/></clipPath></defs>`+
      pair(stars("#f2cc88",[[51,181,7],[90,162,4],[30,293,5],[43,372,8],[82,410,5],[130,137,5]]))+
      ring("#f1ca80",180,148,13,4)+satin+
      dot(glass,180,290,114)+ring(gold,180,290,115,3)+ring("#fff1be",180,290,107,2)+
      `<g clip-path="url(#${id}-print)">`+
        dot(tint(id+"-land"),180,290,103)+dot(tint(id+"-shine"),215,248,54)+dot(ivory,215,248,19)+
        cut("#8299a9","M73 281L103 273L138 283L168 273L206 282L252 269L297 277V316H73Z")+
        cut("#294958","M74 266L87 270L132 291L156 299L217 286L256 289L287 264V327H70Z")+
        cut("#ddecf3","M65 305Q118 279 165 306L203 302Q266 289 291 304V398H65Z")+
        cut("#ab6a4d","M147 275H182V315H147ZM171 289H224V316H171Z")+
        cut("#faf0d3","M147 275L164 251L173 275V315H147ZM182 293L202 270L218 293V316H182Z")+
        cut("#183447","M142 276L163 227L184 276H175L163 256L151 276ZM173 293L196 270H210L229 294H216L203 279L189 293Z")+
        stroke("#d5e1e9",3,"M143 274L163 227L181 274M170 292L196 270H210L229 293")+
        stroke("#ffe08e",1.3,"M163 217V231M159 221H167")+
        cut("#7a4430","M155 315V303Q160 294 165 303V315Z")+
        dot("#d57422",160,276,5)+dot("#ffe57d",160,276,3.4)+
        repeat(4,i=>place(180+i*11,300,0,1,cut("#97542f","M-3 8V0Q0-6 3 0V8Z")+dot("#f8b641",0,3,2,4)))+
        cut(tint(id+"-ice"),"M65 318Q118 307 162 316Q207 313 240 318T298 308V412H65Z")+
        cut("#7e9db4","M160 314C233 340 110 330 147 403H201C80 353 253 344 160 314")+
        [[96,322,1.8],[123,322,1.4],[236,323,1.2],[265,334,1.8],[234,362,1.5],[114,364,1.8]]
          .map(([x,y,k])=>stamp(id+"-pine",x,y,0,k)).join("")+
        place(75,187,0,1,snow(78,223,177))+
        fade(.27,cut("#ffffff","M84 292Q130 184 216 200C139 166 79 215 84 292M266 274Q272 316 231 365Q274 348 266 274"))+
      `</g>`+
      ring(gold,180,290,103,2)+shine(107,215,10,ivory)+shine(247,373,7,ivory)+edge(gold);
  }

  return [
    edition("Lantern","lantern",ivory,gold,lantern,"#173b39"),
    edition("Snow geese","geese",ivory,gold,geese),
    edition("Winter rose","rose","#733244",brass,winterRose),
    edition("Skates","skates","#163858","#8b2f3c",skates),
    edition("Fjord","fjord",ivory,gold,fjord),
    edition("Red fox","fox",ivory,gold,fox,"#254644"),
    edition("Snow hare","hare",ivory,gold,hare),
    edition("Bauble","bauble",ivory,gold,bauble)
  ];
}
