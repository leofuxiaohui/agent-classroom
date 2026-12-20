// Arched 360 × 480 covers. The prefix keeps paint servers and text paths local
// when a small proof and the full-size card appear on the same page.
function cardCovers({arch, text, use, gradient, shine, repeat}) {
  const pair = s => s + `<g transform="translate(360 0) scale(-1 1)">${s}</g>`;
  const stars = (color, points) => points.map(([x,y,r]) => shine(x,y,r,color)).join("");
  const snow = (n,w,h) => repeat(n,i =>
    `<circle cx="${i*107%w}" cy="${(i*i*7+31*i+51)%h}" r="${[.9,1.5,2.2,1.2][i%4]}" fill="#fff8dd" opacity=".85"/>`);
  const border = (r,color,dash="") => `<path d="${arch(r)}" fill="none" stroke="${color}" stroke-width="1.4" stroke-linecap="round" ${dash ? `stroke-dasharray="${dash}"` : ""}/>`;
  function edition(name,key,ink,foil,art,footer=ink) {
    return {name, draw(d,idPrefix="cover") {
      const id = idPrefix+"-"+key;
      return `<defs>
        <clipPath id="${id}-edge"><path d="${arch()}"/></clipPath>
        <path id="${id}-title" d="M42 145Q180 7 318 145"/>
      </defs>
      <g clip-path="url(#${id}-edge)">
        ${art(id)}
        <g fill="${ink}">
          ${text(d.greeting.trim() || "Merry Christmas",d.font,[0,3].includes(d.font)?42:33,267,"",id+"-title")}
          ${d.to.trim() ? text("To "+d.to.trim(),1,22,134,'x="180" y="115"') : shine(180,107,8,foil)}
        </g>
        <g fill="${footer}">
          ${d.from.trim() ? text("From "+d.from.trim(),1,23,222,'x="180" y="448"') :
            shine(180,440,9,foil)+`<path stroke="${foil}" d="M122 440h40m36 0h40"/>`}
        </g>
      </g>`;
    }};
  }

  function peppermint(id) {
    const cane = `<g fill="none" stroke-linecap="round" stroke-width="26">
      <use href="#${id}-cane" stroke="#cd7660" stroke-width="30"/>
      <use href="#${id}-cane" stroke="#fffef3"/>
      <use href="#${id}-cane" stroke="#df203e" stroke-dasharray="14 17" stroke-linecap="butt"/>
      <use href="#${id}-cane" stroke="#fb8c95" stroke-dasharray="3 28" stroke-dashoffset="-18" stroke-linecap="butt"/>
      <use href="#${id}-cane" stroke="#fffdf0" stroke-width="5" transform="translate(-4 -5)" opacity=".52"/>
    </g>`;
    const holly = `<g transform="translate(139 342)">
      <path fill="#166455" d="M0 0Q-28-1-44 15Q-59 6-91 16Q-80 7-76-6Q-60-2-52-15Q-21-14 0 0"/>
      <path fill="#45a478" d="M0 0Q-48-18-46-46Q-67-39-95-54Q-73-23-76-18Q-53-17-44-2Z"/>
      <path d="M-83-46L-29-8M-21-3L-78 10" stroke="#e9ce78" stroke-width="2"/>
      <path d="M-22 4Q-53 20-66 46Q-63 17-22 4" fill="#20836d"/>
      <circle cx="-69" cy="-13" r="9" fill="#b9233b"/><circle cx="-54" cy="-21" r="8" fill="#fa4342"/>
      <circle cx="-57" cy="-7" r="7" fill="#e52839"/><circle cx="-57" cy="-24" r="2" fill="#ffdbb8"/>
    </g>`;
    return `<defs>
        <pattern id="${id}-stripe" patternUnits="userSpaceOnUse" width="31" height="31" patternTransform="rotate(35)">
          <path fill="#fff9e7" d="M0 0H31V31H0Z"/><path fill="#d61c3e" d="M0 0H14V31H0Z"/><path fill="#f7898e" d="M18 0H22V31H18Z"/>
        </pattern>
        ${gradient(id+"-paper","#fffcdf","#ffc8bb")}
        <path id="${id}-cane" d="M224 383L84 248C23 187 131 126 166 203"/>
      </defs>
      <path d="${arch()}" fill="url(#${id}-stripe)"/>
      <path d="${arch(15)}" fill="url(#${id}-paper)" stroke="#c9724e" stroke-width="2"/>
      ${border(20,"#fffce6","1 4")}
      ${pair(`<use href="#${id}-cane" fill="none" stroke="#b53f45" stroke-width="33" stroke-linecap="round" opacity=".14" y="4"/>`)}
      ${pair(stars("#bd7830",[[74,140,7],[133,136,5],[41,267,7],[54,401,12],[103,415,6],[137,243,5]])+
        stars("#fffef1",[[36,186,11],[95,280,5],[99,390,6],[60,425,5]])+holly+cane)}
      ${use("heart",180,258,64)}
      ${use("bow",180,356,121)}`;
  }

  function goldStar(id) {
    const gold = "#ffde89";
    const ray = i => {
      const r = i%2 ? 94 : 126;
      return `<g transform="rotate(${i*45})">
        <path d="M0 0L-19-46 0-${r}Z" fill="url(#${id}-satin)"/>
        <path d="M0 0L19-46 0-${r}Z" fill="url(#${id}-bronze)"/>
        <path fill="#10463f" d="M0-40L-5-52 0-${r-18} 5-52Z"/>
        <path fill="#ffeaa1" d="M0-45L-2-52 0-${r-29} 2-52Z"/>
        <circle cy="-34" r="2.3" fill="#995e22"/>
      </g>`;
    };
    return `<defs>
      ${gradient(id+"-pine","#166d59","#032c31")}
      ${gradient(id+"-satin","#fffae1","#ffcf73")}
      ${gradient(id+"-bronze","#f1b351","#a05d24")}
    </defs>
    <path d="${arch()}" fill="url(#${id}-pine)"/>
    ${border(10,"#dda756")}${border(15,"#e4c975",".4 6")}
    ${pair(`<path fill="none" stroke="#efbf67" d="M37 89V216M63 139V173M32 322V443H55M45 386V428H54"/>
      <circle cx="37" cy="161" r="3.6" fill="#fff3c6"/>
      <path fill="#d69546" d="M37 170l5 10-5 11-5-11zM45 367l4 10-4 10-4-10z"/>
      ${stars(gold,[[37,217,11],[63,174,7],[32,319,9],[54,443,7],[73,385,8],[112,137,7],[123,403,9],[133,382,4]])}`)}
    <g transform="translate(180 263)">
      <circle r="106" stroke="#c88837" stroke-width="1.2" fill="none"/>
      <circle r="101" stroke="#f4c567" stroke-width="2" stroke-dasharray=".2 6" stroke-linecap="round" fill="none"/>
      ${repeat(8,i=>`<g transform="rotate(${22.5+45*i})">
        <path d="M0-60V-128M-8-73L-12-96M8-73L12-96" stroke="#d19c50" stroke-width="1.2"/>
        ${shine(0,-109,11,"#fff0ac")}
        <circle cy="-132" r="2" fill="${gold}"/>
      </g>`)}
      <path d="M0-126L19-46L66-66L46-19L126 0L46 19L66 66L19 46L0 126L-19 46L-66 66L-46 19L-126 0L-46-19L-66-66L-19-46Z" fill="#05242a" opacity=".48" transform="translate(1 6)"/>
      ${repeat(8,ray)}
      <circle r="23" fill="#794020" stroke="#ffe6a4" stroke-width="3"/>
      <circle r="18" fill="url(#${id}-satin)"/>
      <path d="M0-16L10 0 0 16-10 0Z" fill="#cf4434"/><path d="M0-16L-10 0H0Z" fill="#ff8964"/>
      <path d="M0 16L10 0H0Z" fill="#8d2024"/>
    </g>`;
  }

  // Folded boughs and a snow cap, with the base of the trunk at (x,y).
  function fir(x,y,s) {
    return `<g transform="translate(${x} ${y}) scale(${s})">
      <path fill="#35365d" d="M-3 0V-30H3V0Z"/>
      <path fill="#0e3854" d="M0-104L-20-63H-12L-26-41H-17L-33-12H33L17-41H26L12-63H20Z"/>
      <path fill="#29617a" d="M0-104L-20-63H-12L-26-41H-17L-33-12H0Z"/>
      <path fill="#cee4fa" d="M0-105L-20-63L-3-76L8-70L20-63ZM-12-63L-26-41L-8-52L4-49ZM-17-41L-33-12L-7-29Z"/>
    </g>`;
  }

  function village(id) {
    function cottage(x,y,s,color) {
      return `<g transform="translate(${x} ${y}) scale(${s})">
        <path fill="${color}" d="M-38 0V-58L0-99L38-58V0ZM19-65V-95H31V-65"/>
        <path d="M38 0V-58L0-99V0Z" fill="#25163d" opacity=".24"/>
        <path d="M-47-52L0-103 47-52M18-96H32" stroke="#fffaf1" stroke-width="8" fill="none" stroke-linecap="round"/>
        <path d="M-9 0V-23A9 9 0 0 1 9-23V0Z" fill="#29264d"/>
        <circle cy="-22" r="5" fill="#ffd891"/><circle cx="5" cy="-10" r="1.5" fill="#ffefb2"/>
        <circle cy="-62" r="9" fill="#ffe2a0" stroke="#fffaf2" stroke-width="3"/>
        <path fill="#ffca6b" stroke="#ffe6ac" stroke-width="2" d="M-31-39H-17V-18H-31ZM17-39H31V-18H17Z"/>
        <path d="M-24-38V-18M24-38V-18M-31-29H-17M17-29H31M0-70V-54M-8-62H8" stroke="#884251" stroke-width="2"/>
        <path d="M-33-17H-15M15-17H33" stroke="#fafaff" stroke-width="4"/>
      </g>`;
    }
    return `<defs>
      ${gradient(id+"-sky","#11143e","#697aba")}
      ${gradient(id+"-drift","#dde9ff","#fffaf6")}
    </defs>
    <path d="${arch()}" fill="url(#${id}-sky)"/>
    <path fill="#ffdf97" d="M116 135A30 30 0 1 0 135 182A34 34 0 0 1 116 135"/>
    ${stars("#ffeca6",[[53,155,8],[147,194,5],[177,157,9],[302,141,6],[257,134,8],[282,181,10],[81,134,6]])}
    <path fill="#62629a" d="M0 255L54 205L120 265L180 214L227 238L285 189L360 247V394H0Z"/>
    <path fill="#b6beec" d="M15 241L54 205L81 230L52 218L45 227L38 225ZM241 226L285 189L321 217L283 204L275 214L268 212Z"/>
    <path fill="#9aabda" d="M0 249Q80 306 169 267T360 268V480H0Z"/>
    ${repeat(14,i=>fir(i*29,287+Math.round(12*Math.sin(i/2)),[.38,.56,.31,.44][i%4]))}
    <path fill="#d8dff1" d="M0 294Q67 317 206 272Q266 258 360 297V480H0Z"/>
    <path fill="#f4bb93" d="M195 317V225H234V317Z"/>
    <path fill="#171f42" d="M187 226L214 146L243 226Z"/>
    <path fill="#c4d7ee" d="M187 226L214 146L208 222Z"/>
    <path fill="#ffdc72" stroke="#ac645f" stroke-width="3" d="M208 259V244Q214 230 221 244V259Z"/>
    ${shine(214,145,8,"#ffe198")}
    ${cottage(181,316,.61,"#a85254")}${fir(256,321,.92)}
    <path fill="#f2f4ff" d="M0 309Q143 291 360 349V480H0Z"/>
    ${fir(55,342,1.32)}${fir(166,344,.88)}
    <path d="M132 255C132 242 163 245 154 229S166 202 177 206C159 204 145 215 149 230S124 241 132 255" fill="#fff9ea" opacity=".63"/>
    ${cottage(263,348,.8,"#ce664a")}${cottage(104,370,1.14,"#bc3449")}
    <path fill="url(#${id}-drift)" d="M0 356Q144 373 233 342T360 337V480H0Z"/>
    <path fill="#abbfdd" d="M253 344C257 374 119 369 200 412C76 369 239 368 253 344Z"/>
    ${fir(318,389,1.58)}${fir(275,393,.61)}${fir(27,393,1.43)}${fir(67,395,.68)}
    ${stars("#ffe391",[[316,245,10],[28,261,9],[303,290,5],[330,319,6],[297,342,6],[320,361,5],[39,312,5],[21,345,5]])}
    <path fill="#f5f9ff" d="M0 378Q61 369 151 427H0ZM360 368Q291 375 239 408H360Z"/>
    <g transform="translate(0 124)">${snow(94,359,271)}</g>
    ${border(10,"#d1a46e")}`;
  }

  function robin(id) {
    const spray = `<g id="${id}-spray">
      <path d="M0 0Q-31-12-57 5" fill="none" stroke="#24755b" stroke-width="4"/>
      <path d="M-8-1Q-46 0-55-23Q-17-28-8-1" fill="#125040"/>
      <path d="M-20-1Q-32-29-73-11Q-42 5-20-1" fill="url(#${id}-leaf)"/>
      <path d="M-12-4Q-39-5-47 23Q-12 23-12-4" fill="#4b9c71"/>
      <path d="M-29-2L-59-11M-15-2L-38 16" fill="none" stroke="#c1ca79" stroke-width="1.6"/>
      <circle cx="-19" cy="-9" r="7" fill="#b21737"/>
      <circle cx="-9" cy="-4" r="6" fill="#f13838"/>
      <circle cx="-20" cy="2" r="6" fill="#ef4746"/>
      <circle cx="-20" cy="-11" r="2" fill="#ffbc82"/>
    </g>`;
    return `<defs>${spray}
      ${gradient(id+"-paper","#fffbea","#acdfe4")}
      ${gradient(id+"-leaf","#82b364","#1e6b57")}
      ${gradient(id+"-breast","#ec3c2f","#ff9955")}
    </defs>
    <path d="${arch()}" fill="url(#${id}-paper)"/>
    ${border(11,"#71abaa")}${border(16,"#fffdf4","1 6")}
    ${pair(stars("#fffdf2",[[56,144,12],[35,206,6],[48,386,14],[96,427,6],[128,202,7],[105,246,10],[249,205,6]]))}
    <circle cx="180" cy="266" r="113" stroke="#175946" stroke-width="14" fill="none"/>
    ${repeat(18,i=>`<use href="#${id}-spray" transform="translate(180 266) rotate(${i*20}) translate(22 -111) rotate(${i%2?5:-4})"/>`)}
    ${stars("#fff5a8",[[88,194,9],[207,160,6],[297,260,9],[66,292,6],[264,355,8]])}
    <path d="M92 318Q198 348 269 302" stroke="#743d36" stroke-width="9" stroke-linecap="round" fill="none"/>
    <path d="M99 317Q181 342 254 307" stroke="#fffdf7" stroke-width="8" stroke-linecap="round" fill="none"/>
    <path d="M152 301L149 325H143M175 307L181 326H174" fill="none" stroke="#3d2634" stroke-width="4" stroke-linecap="round"/>
    <path d="M202 275L264 256L252 275L262 280L211 295Z" fill="#512f37"/>
    <path d="M117 238Q118 190 167 194Q193 195 208 231L239 283Q214 318 165 313Q107 310 117 238Z" fill="#674341"/>
    <path d="M118 242Q130 217 166 223L204 285L232 287Q210 320 157 312Q112 304 118 242Z" fill="#fff5da"/>
    <path d="M139 307Q184 314 207 273L231 288Q200 325 139 307" fill="#ebc8a4"/>
    <path d="M118 242Q120 208 147 208Q169 207 180 239Q197 279 159 295Q112 298 118 242Z" fill="url(#${id}-breast)"/>
    <path d="M119 233L100 241L119 247Z" fill="#422435"/>
    <circle cx="141" cy="227" r="7" fill="#2c1425"/><circle cx="143" cy="224" r="2.5" fill="white"/>
    <path d="M176 239Q190 217 213 246L241 285Q169 293 176 239Z" fill="#85533e"/>
    <path d="M187 243Q192 268 226 274L206 251Q196 237 187 243" fill="#ad7049"/>
    <path d="M190 251L205 251M199 262L215 261" stroke="#ffdea4" stroke-width="4" stroke-linecap="round"/>
    ${use("bow",180,383,84)}`;
  }

  function globe(id) {
    return `<defs>
      ${gradient(id+"-wine","#9e3456","#501030")}
      ${gradient(id+"-sky","#423f89","#ffabb7")}
      ${gradient(id+"-gold","#fffac0","#cc7131")}
      ${gradient(id+"-snow","#fffdf0","#abb8e2")}
      <clipPath id="${id}-glass"><circle cx="180" cy="248" r="115"/></clipPath>
    </defs>
    <path d="${arch()}" fill="url(#${id}-wine)"/>
    ${border(10,"#e9b06d")}${border(16,"#f69b9d","2 5")}
    ${pair(stars("#ffe3a2",[[87,137,8],[56,164,14],[37,214,6],[50,324,11],[103,358,5],[59,392,9],[40,438,5]])+
      `<path d="M34 270l5 12-5 12-5-12zM73 306l4 9-4 9-4-9zM69 341l4 9-4 9-4-9z" fill="#e3986d"/>`)}
    <ellipse cx="180" cy="399" rx="102" ry="10" fill="#350827" opacity=".58"/>
    <circle cx="180" cy="248" r="118" stroke="#ffe6ac" stroke-width="2" fill="#e4dcff"/>
    <g clip-path="url(#${id}-glass)">
      <circle cx="180" cy="248" r="116" fill="url(#${id}-sky)"/>
      ${stars("#ffdd8b",[[106,208,9],[197,158,6],[242,189,10],[268,228,5],[126,171,4]])}
      <path fill="#e1e7ff" d="M50 260Q116 303 304 256V359H50Z"/>
      ${fir(252,311,.95)}${fir(110,301,.75)}${fir(80,294,.54)}
      <path fill="#fff7f2" d="M50 281Q134 308 300 290V364H50Z"/>
      <g transform="translate(72 140)">${snow(71,217,172)}</g>
      <path fill="none" stroke="#713841" stroke-width="5" stroke-linecap="round" d="M150 277L112 244M122 252L120 236M218 276L241 255M229 266L232 246"/>
      <circle cx="177" cy="282" r="47" fill="url(#${id}-snow)"/>
      <path d="M186 244Q208 244 227 225Q245 209 256 223L245 227L250 239Q238 232 229 242L204 257Z" fill="#dc123c"/>
      <path d="M214 237L225 245M223 229L234 236M233 220L241 231" stroke="#ff9c87" stroke-width="5"/>
      <g transform="rotate(-8 177 221)">
        <circle cx="177" cy="221" r="34" fill="url(#${id}-snow)"/>
        <circle cx="163" cy="217" r="3.5" fill="#301d38"/><circle cx="183" cy="217" r="3.5" fill="#301d38"/>
        <path d="M173 221L145 227L173 229Z" fill="#f87a1e"/>
        <circle cx="194" cy="228" r="6" fill="#ffb6a0"/>
        <path d="M168 236Q175 242 184 234" fill="none" stroke="#613540" stroke-width="2.5" stroke-linecap="round"/>
        <path fill="#272044" d="M155 168H201L197 199H158Z"/>
        <path d="M158 192H197" stroke="#d8304b" stroke-width="8"/>
        <path d="M144 198H211" stroke="#30224a" stroke-width="9" stroke-linecap="round"/>
        <path d="M194 193Q187 182 189 174Q202 180 194 193Q199 179 213 180Q207 194 194 193" fill="#47aa71"/>
        <circle cx="196" cy="192" r="5" fill="#ff4939"/>
      </g>
      <path d="M158 249Q179 256 199 247L211 276" fill="none" stroke="#cf1842" stroke-width="15" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M197 264L210 259M201 273L214 268" stroke="#ff967d" stroke-width="4"/>
      <circle cx="175" cy="273" r="4" fill="#282042"/><circle cx="175" cy="291" r="4" fill="#282042"/>
      <path d="M49 336Q139 296 206 316T330 293V370H49Z" fill="#dce0fd"/>
      <path d="M55 291Q91 339 209 320T319 337V380H55Z" fill="white"/>
      <path d="M90 194Q111 156 164 148Q103 172 90 194M78 227Q68 257 90 292Q79 246 78 227M256 178Q306 242 261 310Q291 240 256 178" fill="#fff" opacity=".72"/>
    </g>
    <path d="M116 345H244L263 392H97Z" fill="url(#${id}-gold)"/>
    <path d="M115 358H245L255 381H105Z" fill="#8f4e39"/>
    ${repeat(7,i=>shine(121+i*19.7,369,i===3?9:6,"#ffe8ab"))}
    <path d="M115 349H245M96 393H264" stroke="#ffd881" stroke-width="10" stroke-linecap="round"/>
    <path d="M119 347H175M104 391H135" stroke="#fff9c3" stroke-width="4" stroke-linecap="round"/>
    ${shine(278,207,14,"#fffbea")}${shine(93,308,9,"#fffbea")}`;
  }

  function gingerbread(id) {
    const cream = "#fff9e2", cherry = "#df2541", mint = "#229981";
    function sweet(x,y,r,color) {
      return `<g transform="translate(${x} ${y}) scale(${r/20})">
        <circle cy="3" r="21" fill="#a1443e"/><circle r="20" fill="${cream}"/>
        ${repeat(6,i=>`<path fill="${color}" transform="rotate(${i*60})" d="M0 0Q-5-10 0-20A20 20 0 0 1 10-17.32Q-3-11 0 0"/>`)}
        <path d="M-16-3Q-12-14-4-15" fill="none" stroke="white" opacity=".7" stroke-width="3" stroke-linecap="round"/>
      </g>`;
    }
    const pane = `<path d="M104 323V291a16 16 0 0 1 32 0v32Z" fill="#8d3d2a" stroke="#a64d30" stroke-width="8"/>
      <path d="M104 320V289a16 16 0 0 1 32 0v31Z" fill="url(#${id}-candle)" stroke="${cream}" stroke-width="5"/>
      <path d="M120 274V320M104 297H136" stroke="#a14732" stroke-width="3"/>
      <path d="M101 321H139" stroke="${cream}" stroke-width="7" stroke-linecap="round"/>`;
    const icing = "M67 263L180 151 293 263";
    return `<defs>
      ${gradient(id+"-paper","#ffefcf","#ffb3aa")}
      ${gradient(id+"-biscuit","#eda557","#ae4a28")}
      ${gradient(id+"-candle","#fff99e","#ffac28")}
    </defs>
    <path d="${arch()}" fill="url(#${id}-biscuit)"/>
    <path d="${arch(17)}" fill="url(#${id}-paper)"/>
    ${pair(stars("#c57037",[[68,153,9],[35,206,6]])+stars(cream,[[48,171,6],[82,189,12],[105,133,6]]))}
    <path d="M231 163C207 143 262 141 230 124C273 137 231 149 231 163" fill="${cream}"/>
    <path d="M17 339Q97 286 204 318T343 305V463H17Z" fill="#fff6da"/>
    <g stroke="${cream}" stroke-width="8"><path d="M64 347L51 243M284 352L307 226"/></g>
    ${sweet(50,239,25,mint)}${sweet(308,222,27,cherry)}
    <path fill="#a9512e" d="M215 213V164H246V231Z"/>
    <path d="M213 164H247" stroke="${cream}" stroke-width="13" stroke-linecap="round"/>
    <path d="M83 247L180 153L277 247V366H83Z" fill="url(#${id}-biscuit)" stroke="#90452b" stroke-width="5"/>
    <path d="M90 253V361H270V253" stroke="${cream}" stroke-width="6" stroke-dasharray="1 10" stroke-linecap="round" fill="none"/>
    ${pair(pane)}
    <path d="M153 362V307a27 27 0 0 1 54 0V362Z" fill="#b61939" stroke="${cream}" stroke-width="8"/>
    <path d="M160 359V307a20 20 0 0 1 40 0V359" fill="${cherry}" stroke="#ff9f7a" stroke-width="2"/>
    <circle cx="193" cy="329" r="4" fill="#ffe07b"/>
    ${sweet(180,306,11,"#0b785f")}
    <circle cx="180" cy="228" r="26" fill="${cream}"/>${use("heart",180,228,39)}
    <g fill="none" stroke-linecap="round" stroke-linejoin="round">
      <path d="${icing}" stroke="#9a4529" stroke-width="27" transform="translate(0 6)"/>
      <path d="${icing}" stroke="${cream}" stroke-width="24"/>
      ${pair(`<path d="M73 259V275M105 224V249M139 196V211" stroke="${cream}" stroke-width="10"/>
        <path d="M109 244Q122 257 130 228Q144 254 155 205" stroke="${cream}" stroke-width="3"/>
        <circle cx="137" cy="253" r="3.5" fill="${cream}"/>`)}
    </g>
    ${repeat(13,i=>`<g transform="translate(${72+i*18} ${151+Math.abs(6-i)*18})">
      <circle cy="2" r="7.8" fill="#e7bb95"/><circle r="7.8" fill="${[cherry,mint,"#ffb029"][i%3]}"/><circle cx="-2" cy="-3" r="2" fill="${cream}"/>
    </g>`)}
    <ellipse cx="182" cy="368" rx="116" ry="8" fill="#edbc9b"/>
    <path d="M17 356Q104 334 180 372Q256 344 343 341V463H17Z" fill="#fffaf0"/>
    ${repeat(4,i=>`<ellipse cx="${i%2?194:167}" cy="${374+i*12}" rx="12" ry="4.8" fill="${[cherry,"#ffa937",mint,"#fc8e8c"][i]}"/>`)}
    <ellipse cx="94" cy="403" rx="53" ry="7" fill="#eabfa8"/>
    <g transform="rotate(-12 91 350)">${use("ginger",90,354,105)}</g>
    <ellipse cx="273" cy="400" rx="55" ry="7" fill="#eabfa8"/>
    <path d="M271 401V365" stroke="#a95d2a" stroke-width="15"/>
    ${[2,1,0].map(i=>`<g transform="translate(271 ${300+i*27}) scale(${.58+i*.21})">
      <path d="M0-48Q-16-13-49 6Q-54 21 0 21T49 6Q16-13 0-48" fill="${["#53ae79","#239574","#087362"][i]}"/>
      <path d="M-47 7Q-36 20-24 9Q-12 21 0 10Q12 21 24 9Q36 20 47 7" stroke="${cream}" stroke-width="5" fill="none"/>
    </g>`).join("")}
    ${use("star",271,266,35)}
    ${pair(stars("#c67b43",[[122,380,6],[50,429,7],[83,416,4]]))}
    ${border(8,cream,".5 6")}${border(16,cream)}`;
  }

  function polarNight(id) {
    const fur = `url(#${id}-fur)`;
    function bear(x,y,scale,tilt,cub) {
      const eye = cub
        ? `<circle cx="-26" cy="-3" r="5" fill="#162a47"/><circle cx="-27" cy="-5" r="1.7" fill="#fff"/>`
        : `<path d="M-35-4q8 9 16 0" fill="none" stroke="#223254" stroke-linecap="round" stroke-width="3.6"/>`;
      const cheeks = `
        <ellipse cx="-37" cy="10" rx="10" ry="6.5" fill="#ffb7a0" opacity=".87"/>${eye}`;
      return `<g transform="translate(${x} ${y}) rotate(${tilt}) scale(${scale})">
        <circle cx="-46" cy="-42" r="18" fill="${fur}"/><circle cx="-46" cy="-42" r="10" fill="#e9abb0"/>
        <circle cx="46" cy="-42" r="18" fill="${fur}"/><circle cx="46" cy="-42" r="10" fill="#e9abb0"/>
        <path d="M-65 5C-65-29-43-57 0-57S65-29 65 5C65 67-65 67-65 5" fill="${fur}"/>
        <g transform="translate(${cub?-8:9} 2)">
          ${cheeks}<g transform="scale(-1 1)">${cheeks}</g>
          <ellipse cy="13" rx="21" ry="17" fill="#fffbf0"/>
          <path d="M-10 6Q-11 0 0 1Q11 0 10 6Q0 22-10 6" fill="#162b46"/>
          <path d="M0 11V16M-8 17Q0 22 8 17" fill="none" stroke="#23324e" stroke-width="2.5" stroke-linecap="round"/>
          <path d="M-5 5L-1 4" stroke="#a2b5c9" stroke-width="2" stroke-linecap="round"/>
        </g>
      </g>`;
    }
    return `<defs>
      ${gradient(id+"-sky","#10163e","#126d7b")}
      ${gradient(id+"-fur","#fffef6","#cce6f4")}
      ${gradient(id+"-snow","#a5d9ea","#fffdee")}
      <linearGradient id="${id}-aurora" gradientUnits="userSpaceOnUse" x2="16" y1="105" y2="230">
        <stop stop-color="#564eca" stop-opacity="0"/><stop offset=".55" stop-color="#30ddbc" stop-opacity=".47"/>
        <stop offset="1" stop-color="#7bffbf" stop-opacity=".85"/>
      </linearGradient>
    </defs>
    <path d="${arch()}" fill="url(#${id}-sky)"/>
    <path d="M0 50H360V237C201 152 153 296 0 207Z" fill="url(#${id}-aurora)"/>
    <path d="M0 50H360V174C191 296 168 93 0 196Z" fill="url(#${id}-aurora)"/>
    <path d="M0 207C153 296 201 152 360 237C209 166 151 324 0 207Z" fill="#7decd7" opacity=".5"/>
    <circle cx="264" cy="171" r="32" fill="#ffda87" opacity=".13"/>
    <path d="M267 146A25 25 0 1 0 288 178A24 24 0 0 1 267 146" fill="#fff3be"/>
    ${stars("#ffe290",[[62,135,8],[88,161,5],[153,149,9],[214,143,6],[317,160,10],[271,160,5],[42,267,9]])}
    <path d="M0 244L57 205 98 257 235 253 291 215 360 250V390H0Z" fill="#5cb5cb"/>
    <path d="M0 244L57 205 38 236 26 231ZM234 254L291 215 279 230 275 226Z" fill="#d4fbff"/>
    <path d="M0 275Q110 237 218 272T360 256V427H0Z" fill="#397e9a"/>
    ${fir(340,309,.96)}${fir(304,314,.67)}${fir(29,313,.74)}${fir(57,305,.48)}
    <path d="M0 283Q55 285 121 326Q220 336 360 274V480H0Z" fill="url(#${id}-snow)"/>
    <path d="M0 322Q44 295 183 341T360 307V350Q202 397 98 336Q39 304 0 322" fill="#eafbf7"/>
    <g transform="translate(0 132)">${snow(91,360,268)}</g>
    <ellipse cx="176" cy="386" rx="133" ry="19" fill="#4081a7" opacity=".46"/>
    <path d="M80 273C20 384 90 402 179 383Q253 379 226 296Q190 242 80 273" fill="${fur}"/>
    <path d="M83 257Q134 270 193 253L209 281Q157 307 81 282Q72 274 83 257Z" fill="#b3123c"/>
    <path d="M85 270Q76 286 83 313L113 316Q107 289 123 274" fill="#db2643"/>
    <path d="M85 301L111 305M84 293L111 297" fill="none" stroke="#ffbb8e" stroke-width="4"/>
    <path d="M83 263Q148 285 192 264" stroke="#ef3449" stroke-width="19" stroke-linecap="round" fill="none"/>
    ${bear(137,223,1.09,12,false)}
    <path d="M194 315C168 366 185 388 231 384Q306 388 257 315" fill="${fur}"/>
    <path d="M199 323Q227 335 255 318L269 347" stroke="#0f807e" stroke-width="16" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M258 338L274 331M261 346L277 339" stroke="#f2d771" stroke-width="4"/>
    ${bear(224,287,.78,-12,true)}
    <path d="M95 334Q99 299 120 313Q165 345 203 336Q240 336 225 365Q147 406 95 334" fill="#6198b8" opacity=".45"/>
    <path d="M94 313C99 290 122 298 149 317Q164 332 204 330C232 329 238 360 207 365Q117 381 94 313" fill="${fur}"/>
    <path d="M208 356l5 6M214 349l7 7M220 343l7 4" stroke="#85b4cc" stroke-width="2.3" stroke-linecap="round"/>
    <ellipse cx="101" cy="363" rx="32" ry="34" fill="${fur}" transform="rotate(-21 101 363)"/>
    <ellipse cx="104" cy="371" rx="15" ry="11" fill="#99b0c6" transform="rotate(21 104 371)"/>
    ${repeat(3,i=>`<ellipse cx="${85+i*12}" cy="${356-i*3-(i%2)*4}" rx="4" ry="5" fill="#99b0c6"/>`)}
    <g transform="translate(265 369) rotate(24)">
      <ellipse rx="20" ry="24" fill="${fur}"/>
      <ellipse cy="5" rx="10" ry="8" fill="#99b0c6"/>
      ${repeat(3,i=>`<circle cx="${i*8-8}" cy="${i===1?-12:-8}" r="3" fill="#99b0c6"/>`)}
    </g>
    <path d="M0 387Q63 368 170 409Q99 387 0 411M360 355Q321 346 276 396Q302 379 360 387" fill="#fcfffc"/>
    ${use("heart",233,217,28)}
    ${pair(stars("#fffef2",[[47,324,9],[67,417,7],[124,408,4],[31,367,6]]))}
    ${border(11,"#dbb972")}`;
  }

  function nutcracker(id) {
    const gold = `url(#${id}-gold)`, red = `url(#${id}-velvet)`, ivory = `url(#${id}-silk)`;
    const curtain = `<path fill="${red}" d="M0 85Q55 63 99 142Q92 207 37 288Q50 314 73 415H0Z"/>
      <path fill="#650f32" d="M87 118Q79 202 32 279Q65 198 55 111M26 137Q56 163 25 276M33 299L64 414H27L19 298Z"/>
      <path fill="#ff684d" opacity=".68" d="M73 107Q82 164 44 224Q72 161 73 107M25 306Q40 356 44 396L32 405Z"/>
      <path d="M37 288Q55 310 73 414M36 287Q92 205 99 141" stroke="#ffb446" stroke-width="3" fill="none"/>
      <path d="M15 294L39 286" stroke="${gold}" stroke-width="13" stroke-linecap="round"/>
      <path d="M37 288Q68 299 59 327" fill="none" stroke="#ffda71" stroke-width="2"/>
      <path d="M59 323L70 343L48 343Z" fill="${gold}"/><circle cx="59" cy="323" r="5" fill="#ffe292"/>`;
    const curls = repeat(3,i=>`<g transform="translate(${122-i*6} ${248+i*28})">
      <circle r="21" fill="${ivory}"/>
      <path d="M-16 7C-19-12-3-14-4-4Q-13-7-16 7" fill="#c08965"/>
    </g>`);
    const uniform = `<path d="M72 416V350Q72 331 116 326L180 312V416Z" fill="${red}"/>
      <path fill="#94122f" d="M104 343H127V416H104Z"/>
      <path d="M79 355V411" stroke="#ff7852" stroke-width="6"/>
      <path d="M111 333L122 413" stroke="#ffdb72" stroke-width="3"/>
      <path d="M71 345L128 337L126 356L68 363Z" fill="${gold}"/>
      ${repeat(7,i=>`<path d="M${72+i*8} ${342-i}v19" stroke="#be742d" stroke-width="3"/>`)}
      <path d="M65 347Q62 326 116 320L131 337Z" fill="${gold}" stroke="#ffda78" stroke-width="2"/>
      <path d="M72 339L112 327" stroke="#fffbd1" stroke-width="3" stroke-linecap="round"/>
      ${repeat(3,i=>`<g transform="translate(0 ${352+i*23})">
        <path d="M136 0Q146 9 180 7" fill="none" stroke="${gold}" stroke-width="5"/>
        <circle cx="136" r="7" fill="${gold}" stroke="#a6571e" stroke-width="1.5"/><circle cx="134" cy="-2" r="2" fill="white"/>
      </g>`)}`;
    return `<defs>
      ${gradient(id+"-sky","#13254c","#081736")}
      ${gradient(id+"-velvet","#f2363e","#890d30")}
      ${gradient(id+"-gold","#fff1a4","#da872c")}
      ${gradient(id+"-silk","#fffbea","#e0b787")}
      ${gradient(id+"-wood","#ffdfab","#df845c")}
    </defs>
    <path d="${arch()}" fill="url(#${id}-sky)"/>
    ${pair(curtain)}
    <path d="M0 0H360V73Q333 141 274 156Q180 92 86 156Q28 146 0 73Z" fill="#14244a" stroke="#f6c266" stroke-width="3"/>
    ${pair(stars("#ffd67a",[[82,137,5],[104,180,8],[86,218,5],[73,257,12],[63,302,5],[84,294,4],[97,205,3]]))}
    ${pair(curls)}
    ${pair(uniform)}
    <path fill="${ivory}" d="M139 295L151 347 164 339 180 373 196 339 209 347 221 295Z"/>
    <path fill="#fffceb" d="M162 312L180 361 198 312Z"/>
    <rect x="117" y="215" width="126" height="99" rx="25" fill="url(#${id}-wood)"/>
    <path d="M125 222V286Q126 308 157 309H203Q233 308 235 286V222Z" fill="#ffdeb0"/>
    ${pair(`<circle cx="134" cy="271" r="12" fill="#f57660"/>
      <circle cx="151" cy="257" r="7" fill="#162441"/><circle cx="149" cy="255" r="2.4" fill="white"/>
      <path d="M129 251Q140 229 163 244L160 249Q139 241 129 251" fill="#322034"/>`)}
    <rect x="157" y="282" width="46" height="31" rx="6" fill="#7e2033"/>
    <path fill="#fff3cb" d="M160 285H200V298H160Z"/>
    <path d="M170 285V298M180 285V298M190 285V298" fill="none" stroke="#b87945" stroke-width="1.4"/>
    <path d="M166 308Q180 293 194 308" fill="#f77c74"/>
    ${pair(`<path fill="#252340" d="M184 274C167 252 139 299 126 276C125 299 163 303 184 279Z"/>`)}
    <path fill="#c37750" d="M172 252L182 275 194 270Z"/>
    <path fill="#ec956f" d="M174 248H187V270L180 276L172 270Z"/>
    <path fill="#ffbe8b" d="M174 248H180V276L172 270Z"/>
    <path d="M121 224L109 150Q180 132 251 150L239 224Z" fill="${red}" stroke="#b36722" stroke-width="3"/>
    ${pair(`<path d="M128 152L134 220H146L143 151Z" fill="#ff735a" opacity=".52"/>
      <path d="M119 172L159 201M116 183L159 211" stroke="#fddd83" stroke-width="3"/>`)}
    <path d="M107 148Q180 131 253 148L251 161Q180 145 109 161Z" fill="${gold}"/>
    <path d="M105 150Q180 132 255 150" stroke="#fff4ba" stroke-width="4" fill="none" stroke-linecap="round"/>
    <path d="M115 218H245Q264 221 251 235H109Q96 221 115 218Z" fill="#162442" stroke="${gold}" stroke-width="4"/>
    <g transform="translate(180 188)">
      ${repeat(8,i=>`<path d="M0-31L10-10L0 0L-10-10Z" fill="${gold}" transform="rotate(${i*45})"/>`)}
      <circle r="12" fill="#0d554f" stroke="#fff4ac" stroke-width="3"/>
      <path d="M0-9L6 0 0 9 -6 0Z" fill="#56dfaa"/>
    </g>
    <path d="M0 411H360V480H0Z" fill="#14244a"/>
    <path d="M8 412H352" stroke="#f6bb58" stroke-width="4"/>
    ${pair(stars("#fdc369",[[40,440,8],[57,439,4]]))}
    ${border(9,"#f2bd58")}${border(14,"#ffd782","1 6")}`;
  }

  // In the landscape covers the same cut edge becomes a distant treeline,
  // a stand of trees in mist, or individual boughs carrying the weight of snow.
  function forest(id) {
    const boughs = `M0-109L-2-95 -4-93 -3-93 -6-87 -2-89Q-5-81-9-80L-5-80 -9-75 -3-77
      Q-5-72-12-69L-9-69 -13-65 -7-66 -12-62 -2-66Q-6-60-18-55L-13-55 -16-52 -9-53 -13-49 -4-53
      Q-8-46-19-43L-16-42 -21-38 -13-40 -16-36 -5-40Q-11-33-24-31L-21-29 -26-26 -16-27 -20-23 -5-29
      Q-11-23-25-20L-23-18 -32-14 -21-15 -24-11 -12-15 -16-12 -4-16 -5-13 0-16Z`;
    return `<defs>
      <path id="${id}-branch" d="${boughs}"/>
      <path id="${id}-cap" d="M0-105L-4-93 -3-93 -6-87 0-91M-1-82L-8-80 -5-80 -9-75 -2-77
        M-3-70L-11-69 -10-68 -14-65 -6-66M-4-56Q-12-56-18-55L-14-54 -17-52 -8-53
        M-3-46L-19-43 -17-42 -22-38 -12-40M-7-32L-24-31 -21-29 -26-26 -16-27
        M-12-20L-26-20 -24-18 -32-14 -20-15"/>
      <g id="${id}-fir">
        <path d="M-2 0L0-103 2 0Z"/>
        <use href="#${id}-branch"/><use href="#${id}-branch" transform="translate(0 -4) scale(-.94 .95)"/>
      </g>
      <g id="${id}-iced">
        <use href="#${id}-fir"/>
        <use href="#${id}-cap" fill="#fcfcf4" opacity=".85"/>
        <use href="#${id}-cap" transform="translate(0 -4) scale(-.94 .95)" fill="#dce5ed" opacity=".6"/>
      </g>
    </defs>`;
  }
  function wood(id,ink,trees,type="fir") {
    return `<g fill="${ink}">${trees.map(([x,y,h,w=h])=>
      `<use href="#${id}-${type}" transform="translate(${x} ${y}) scale(${w} ${h})"/>`).join("")}</g>`;
  }

  function winterStag(id) {
    return `<defs>
      <linearGradient id="${id}-dawn" x2="0" y2="1">
        <stop stop-color="#244351"/><stop offset=".27" stop-color="#719b9f"/>
        <stop offset=".54" stop-color="#e1ddd0"/><stop offset="1" stop-color="#f6f5ec"/>
      </linearGradient>
      <radialGradient id="${id}-light">
        <stop stop-color="#ffdfa6"/><stop offset="1" stop-color="#f9dc97" stop-opacity="0"/>
      </radialGradient>
      ${gradient(id+"-hide","#a16840","#402f2e")}
      ${gradient(id+"-snow","#c8d9d8","#fcf8ed")}
    </defs>
    <path d="${arch()}" fill="url(#${id}-dawn)"/>
    <circle cx="157" cy="218" r="122" fill="url(#${id}-light)"/>
    <circle cx="157" cy="218" r="76" fill="#fff2cd"/>
    <path fill="#f2e9d0" d="M78 234Q125 228 156 232T255 229Q208 236 155 234T78 234"/>
    ${forest(id)}
    <path d="M0 199Q47 213 118 262T253 238Q321 191 360 186V368H0Z" fill="#aec1ba"/>
    ${wood(id,"#93ada9",Array.from({length:24},(_,i)=>[16*i,282+Math.round(19*Math.sin(i*.18)),[.38,.59,.53,.32,.64][i%5],.4]))}
    <path fill="#d8e0d9" d="M0 251Q58 254 155 286Q264 242 360 240V370H0Z"/>
    ${wood(id,"#759895",[[10,337,1.8],[53,320,1.2,.88],[83,313,.74],[99,320,.59],[113,332,.75],[260,304,.68],[286,328,1.08,.8],[314,310,1.4],[332,292,.78]])}
    <path fill="#ccd9d4" d="M0 291Q131 346 239 294T360 278V427H0Z"/>
    ${wood(id,"#466f70",[[0,340,1.28],[51,360,1.25],[73,358,.84],[280,354,.83],[310,331,1.57],[352,336,1.15]])}
    <path d="M0 354Q82 311 157 332T360 303V480H0Z" fill="#f7f6eb"/>
    ${wood(id,"#224852",[[26,388,2.1,1.74],[342,382,2.24,1.78],[307,388,1.01,.89]],"iced")}
    <path fill="url(#${id}-snow)" d="M0 355Q155 329 360 374V480H0Z"/>
    <path fill="#fcfbf2" d="M0 355Q81 331 289 360Q94 340 0 385"/>
    <path fill="#93b2b3" opacity=".67" d="M110 380L224 375 175 381 293 379 347 398 184 391 232 389 111 391 149 386Z"/>
    <g transform="translate(0 135)">${snow(135,360,235)}</g>

    <g fill="#422f2a">
      <path d="M144 298Q171 307 177 323L184 341Q181 362 188 379L182 378 176 348Q162 316 144 314Z"/>
      <path d="M206 293L217 332 228 346 212 378 206 381 213 381 235 345Q223 323 243 307L237 288Z"/>
      <path d="M122 201C114 182 95 182 96 147Q100 159 103 161Q103 149 110 141Q106 156 108 166
        Q115 178 121 177Q114 166 121 155Q119 177 132 186L140 202Z"/>
      <path d="M146 207Q144 192 136 185Q122 167 134 139Q131 160 137 168Q138 153 148 144Q140 158 141 173
        Q151 180 163 174Q177 164 180 139Q183 154 177 167Q196 165 204 144Q205 157 197 164
        Q218 156 223 137Q223 156 211 164Q226 159 234 147Q233 163 209 169C194 174 178 172 164 182
        Q151 190 153 211Z"/>
      <path d="M123 206Q101 197 109 180Q108 191 119 194L137 199ZM130 201Q126 191 134 176Q136 193 145 200Z"/>
      <path d="M134 205Q122 188 110 190Q115 205 132 209M144 203Q155 189 173 191Q164 208 146 206Z"/>
    </g>
    <path fill="url(#${id}-hide)" d="M88 204L110 204Q123 193 145 199Q154 207 159 222
      C174 270 205 254 239 263Q254 265 265 281L261 282 254 276C261 298 249 312 258 335
      L245 376 239 385H248L251 378 265 336Q257 321 260 297Q252 316 224 315
      Q202 309 168 322L157 336 137 344 114 366 107 366 109 359 114 360 132 338 141 332
      Q148 322 148 312C140 300 135 286 137 258L134 263 133 250 130 254Q124 240 125 221
      L105 221 90 214Z"/>
    <path fill="#d79650" d="M96 205H110Q123 193 145 199Q154 210 155 213Q139 197 124 203L111 209Z
      M162 231C188 273 218 247 250 267C216 253 180 277 162 231"/>
    <path fill="#edc78a" d="M154 200Q163 193 170 193Q162 202 154 200M255 276Q263 287 253 304L250 293Z"/>
    <path fill="#efe5cc" d="M91 214Q109 220 121 214L117 218 130 216Q128 225 137 236Q132 235 129 232L132 242Q125 235 125 221L104 222Z"/>
    <path fill="#452e2a" d="M124 214Q143 216 146 204Q144 216 124 214M149 251Q144 279 169 301
      L154 323 143 331 148 311Q134 288 149 251M181 305Q193 310 210 304L208 309 218 308 209 314
      172 320 184 315 172 309Z"/>
    <path fill="#251f21" d="M87 204L90 202 99 205 95 213 89 212ZM119 207Q124 202 130 206Q124 211 119 207"/>
    <circle cx="123" cy="206" r="1.1" fill="#fff3d7"/>
    <g fill="#fffcf2" opacity=".88">
      <circle cx="182" cy="301" r="1.6"/><circle cx="216" cy="279" r="1.2"/><circle cx="164" cy="259" r="1"/>
      <circle cx="150" cy="234" r="1.2"/><circle cx="252" cy="317" r="1.2"/><circle cx="155" cy="286" r="1"/>
    </g>
    <path fill="#fffdf4" d="M0 367Q106 399 310 383Q252 390 171 396Q47 404 0 392"/>
    <path fill="#fbfcf4" d="M360 359Q308 367 253 385Q312 378 360 389Z"/>
    ${border(10,"#dfbc81")}`;
  }


  function evergreen(id) {
    // A cut sprig is made of two rows of tapered needles, with a little
    // curvature and a paler tip on the lit side. Reuse it for the side shoots.
    const twig = (x,y,angle,s) =>
      `<use href="#${id}-twig" transform="translate(${x} ${y}) rotate(${angle}) scale(${s})"/>`;
    const leaves = (x,y,angle,s) =>
      `<use href="#${id}-leaves" transform="translate(${x} ${y}) rotate(${angle}) scale(${s})"/>`;
    const fruit = (x,y,s=1) =>
      `<use href="#${id}-berries" transform="translate(${x} ${y}) scale(${s})"/>`;
    const sprig = `<g id="${id}-twig">
      <path fill="#705239" d="M-1 0L0-82 1 0Z"/>
      ${repeat(17,i=>{
        const y=11+4*i, w=Math.min(17,6+(16-i)*2)+(i*5)%4;
        return `<path d="M0-${y}q-${w-6}-6 -${w}-19Q-6-${y+13} 0-${y+4}" fill="${["#487364","#315844","#214637"][i%3]}"/>
          <path d="M0-${y}q${w-8}-8 ${w-3}-19Q8-${y+9} 0-${y+3}" fill="${["#839976","#5f8869","#487364"][i%3]}"/>`;
      })}
      <path stroke="#cfb66f" opacity=".6" d="M0-11V-82"/>
      <path fill="#356855" d="M0-75Q-6-85 0-99Q5-85 0-75"/>
    </g>`;
    const cone = `<g id="${id}-cone">
      <path fill="#583320" d="M0 0C-22-3-23-54 0-59C22-53 22-1 0 0"/>
      ${repeat(7,i=>{
        const n=[1,2,3,4,3,2,1][i],y=-49+i*8;
        return repeat(n,j=>`<path transform="translate(${(j-(n-1)/2)*9} ${y})" fill="url(#${id}-scale)"
          d="M0 0Q-4-11-8-15Q0-19 8-15Q5-6 0 0"/>`);
      })}
    </g>`;
    const ribbon = `<g transform="translate(180 320) rotate(-4)">
      <path fill="#861f30" d="M-4-3C-32 26-22 47-71 63L-54 67 -54 77Q-6 60 0 7Z"/>
      <path fill="#bf4851" d="M-55 66C-25 53-26 25-3 0Q-12 46-55 66"/>
      <path fill="url(#${id}-silk)" d="M-4-4C18 37 24 67 71 75L67 64 84 57C41 58 29 16 4-6Z"/>
      <path fill="#872332" d="M8 2C16 24 42 55 70 57Q25 53 8 2"/>
      <path fill="#752432" d="M0-5C-24-23-60-4-69 6Q-45 34 4 4
        M0-4C49-27 79-20 82 3Q55 21 0 5"/>
      <path fill="url(#${id}-silk)" d="M1 0C-48-43-73-29-71 4C-62 24-57-14-6 6Z
        M1-1C51-58 78-36 84-1C78 15 49-22 7 6Z"/>
      <path fill="#e37360" d="M-62-19Q-35-32-6-2Q-46-24-62-19M18-11Q48-41 67-25Q47-33 18-11"/>
      <path fill="#91212d" d="M-7-2Q-22-4-31-13Q-14-10-7-2M10-2L34-17Q25-6 10-2"/>
      <path fill="url(#${id}-silk)" d="M-10-11Q-2-14 10-9Q14 2 8 11Q-2 14-10 9Q-15-4-10-11"/>
      <path fill="#f3ad80" d="M-7-9L-3-10Q-6-5-6 6Q-10-4-7-9"/>
    </g>`;
    return `<defs>
      ${gradient(id+"-ivory","#fffcf2","#f1e3c9")}
      ${gradient(id+"-sage","#8a9f79","#1d5142")}
      ${gradient(id+"-scale","#dca462","#6a3a20")}
      ${gradient(id+"-silk","#cc5450","#8e162e")}
      <radialGradient id="${id}-red" cx=".32" cy=".25" r=".75">
        <stop stop-color="#f28d61"/><stop offset=".5" stop-color="#cb3d2f"/><stop offset="1" stop-color="#951a22"/>
      </radialGradient>
      ${sprig}${cone}
      <g id="${id}-leaves">
        <path fill="#877444" d="M0 0Q-10-51 1-84Q-7-48 2 1"/>
        ${[[0,-70,13],[-4,-52,-36],[-5,-39,53],[-5,-21,-54],[-2,-10,62]].map(([x,y,r])=>
          `<g transform="translate(${x} ${y}) rotate(${r})">
            <path d="M0 0Q-27-20 1-52Q21-20 0 0" fill="url(#${id}-sage)"/>
            <path d="M0 0Q-2-25 1-52Q21-20 0 0" fill="#174c42" opacity=".34"/>
            <path d="M0 0Q-2-25 1-48" fill="none" stroke="#dfbe72" stroke-width=".8"/>
          </g>`).join("")}
      </g>
      <g id="${id}-berries">
        <path stroke="#75412b" stroke-width="1.7" fill="none" d="M0 14L-4-19M0 7L15-10M0 2L-15-8M-1-7L7-27"/>
        ${[[-5,-19,7],[6,-25,6.5],[14,-10,7.2],[-17,-10,7],[-5,-7,6.5],[6,-1,8],[-9,3,7]].map(([x,y,r],i)=>
          `<g transform="translate(${x} ${y})"><circle fill="url(#${id}-red)" r="${r}"/>
            <circle cx="${2-i%4}" cy="-4" r="1.2" fill="#642322"/><circle cx="-3" cy="-2" r="1" fill="#fff4d5"/></g>`).join("")}
      </g>
    </defs>
    <path d="${arch()}" fill="url(#${id}-ivory)"/>
    ${border(10,"#b89356")}${border(14,"#d9c7a4")}
    <circle cx="180" cy="258" r="114" fill="none" stroke="#c09d60"/>
    <path d="M194 383L147 184M160 379L214 191M175 384L184 202M191 381L106 248" stroke="#8b6043" stroke-width="3.4"/>
    ${leaves(178,302,-51,1.18)}${leaves(177,303,29,1.34)}
    ${twig(179,323,-6,1.35)}${twig(163,245,-31,1.1)}${twig(168,239,5,1.09)}
    ${twig(177,318,-41,1.24)}${twig(140,273,-46,1.17)}${twig(129,260,-78,.99)}
    ${twig(177,321,46,1.26)}${twig(218,275,34,1.16)}${twig(231,265,72,1.06)}
    ${leaves(170,321,-70,1.02)}${leaves(177,320,66,1.22)}
    ${fruit(125,230,1.1)}${fruit(200,188,.9)}${fruit(262,256,1.11)}
    ${twig(182,307,7,.98)}${twig(182,319,-17,.83)}
    <use href="#${id}-cone" transform="translate(167 304) rotate(-32) scale(1.31)"/>
    <use href="#${id}-cone" transform="translate(191 304) rotate(27) scale(1.2)"/>
    ${fruit(122,293,.93)}${fruit(183,301,1.1)}
    ${ribbon}`;
  }


  function snowCottage(id) {
    const window = (x,y,r) => `<g transform="translate(${x} ${y}) scale(${r})">
      <circle r="35" fill="url(#${id}-glow)"/>
      <path fill="url(#${id}-hearth)" stroke="#f5d8b4" stroke-width="2" d="M-11-15H11V15H-11Z"/>
      <path stroke="#76474b" stroke-width="1.8" d="M0-15V15M-11-4H11M-11 6H11"/>
      <path stroke="#fff8f0" stroke-width="4" stroke-linecap="round" d="M-13 17H13"/>
    </g>`;
    return `<defs>
      <linearGradient id="${id}-sky" x2="0" y2="1">
        <stop stop-color="#302e50"/><stop offset=".33" stop-color="#806985"/>
        <stop offset=".5" stop-color="#f6b498"/><stop offset=".65" stop-color="#ffe4ae"/>
      </linearGradient>
      <radialGradient id="${id}-glow">
        <stop stop-color="#ffcd76" stop-opacity=".9"/><stop offset="1" stop-color="#ff9c56" stop-opacity="0"/>
      </radialGradient>
      ${gradient(id+"-snow","#aab2d2","#fff5eb")}
      ${gradient(id+"-hearth","#fffac6","#ffad4d")}
      ${gradient(id+"-home","#773939","#c16a42")}
    </defs>
    <path d="${arch()}" fill="url(#${id}-sky)"/>
    <path d="M0 181Q99 184 170 203Q49 189 0 192M318 177Q228 189 176 216Q243 191 318 177M360 192L264 218 360 198" fill="#f6bbad" opacity=".5"/>
    <circle cx="111" cy="169" r="46" fill="url(#${id}-glow)"/>
    <circle cx="111" cy="169" r="21" fill="#ffefbf"/>
    ${stars("#fffbe6",[[77,149,3],[142,127,4],[202,167,3],[270,145,4],[304,170,3]])}
    <path fill="#aa8291" d="M0 216L50 248 104 227 185 269 217 248 267 256 323 221 360 223V343H0Z"/>
    <path fill="#8f7790" d="M0 208L168 269 360 209V345H0Z"/>
    ${forest(id)}
    ${wood(id,"#675d79",Array.from({length:19},(_,i)=>[20*i,279+Math.round(32*Math.sin(i*.18)),[.55,.74,.41,.61][i%4],.45]))}
    <path fill="#c4bdd2" d="M0 261Q141 321 360 258V373H0Z"/>
    ${wood(id,"#46415c",[[33,309,1.3],[68,311,.76],[94,304,1.03],[124,302,.8],[260,300,1.11],[303,299,.92],[327,314,1.73]])}
    <path fill="#fcf2e5" d="M0 292Q69 315 202 295T360 301V385H0Z"/>
    ${wood(id,"#30324d",[[27,366,2.03,1.7],[72,338,1.16],[290,337,1.16,.89],[334,354,1.94,1.48]],"iced")}
    <path fill="url(#${id}-snow)" d="M0 329Q112 301 232 323T360 319V480H0Z"/>

    <path fill="#fff4e6" opacity=".55" d="M230 186C221 167 273 180 259 159S242 142 275 122C246 146 263 149 268 162C277 179 241 171 230 186"/>
    <path fill="url(#${id}-home)" d="M106 334V269L153 215H243L271 260V329L200 340Z"/>
    <path fill="#672f35" d="M198 266H271V329L198 340Z"/>
    <path fill="#4a2b38" d="M106 283V268L153 217H247L276 266V290H198V284L152 236Z"/>
    <path fill="#a55040" d="M218 234V184H241V234"/>
    <path fill="#66303a" d="M231 184V234H241V184Z"/>
    <path stroke="#fff1e3" stroke-width="6" stroke-linecap="round" d="M216 185H243"/>
    <path fill="#302d43" d="M86 272L148 208H238L283 268V277H193L149 222L86 282Z"/>
    <path fill="#ddd9e6" d="M148 209L237 210L281 268H197Z"/>
    <path fill="#fff6eb" d="M88 261L140 205Q144 200 157 202H230Q243 202 249 214L283 261
      C264 277 240 254 226 261S201 273 192 261L149 219L100 273Q80 283 88 261"/>
    <path fill="#b5b5d0" d="M195 268Q228 248 244 251Q226 246 195 268M238 262L273 260L252 247Z"/>
    <path d="M142 341V295Q142 278 154 278Q166 278 166 295V341" fill="#2f353c" stroke="#f9cb8c" stroke-width="3"/>
    <path d="M145 293Q154 270 163 293Z" fill="#ffe9a4"/>
    <circle cx="154" cy="306" r="7" fill="none" stroke="#758359" stroke-width="4"/>
    <path fill="#d54338" d="M149 296L154 298 159 296V302L154 300 149 302Z"/>
    <circle cx="161" cy="318" r="1.5" fill="#faca5d"/>
    ${window(123,304,.85)}${window(183,304,.85)}${window(151,255,.65)}
    ${window(216,303,.9)}${window(253,301,.9)}
    <path d="M210 245H251V264H210Z" fill="#853e3f"/>
    <path d="M206 249L224 226H242L259 248H243L225 233L206 254Z" fill="#393449"/>
    <path stroke="#fff1dd" stroke-width="6" fill="none" stroke-linecap="round" d="M206 247L224 226H242L256 244"/>
    ${window(225,249,.55)}
    <path d="M206 264H253" stroke="#fff6f0" stroke-width="4" stroke-linecap="round"/>
    <path fill="#fbf5f2" d="M0 325Q77 317 152 335Q226 331 268 323T360 345V374H0Z"/>
    <path fill="url(#${id}-snow)" d="M0 334Q59 320 154 339Q307 319 360 349V480H0Z"/>
    <path fill="#ffddab" opacity=".7" d="M115 327L103 345 137 333 132 329M174 332L206 348 187 330M208 332L250 349 225 329M243 328L277 338 255 326"/>
    <path d="M154 335C229 351 84 358 103 406C34 363 223 358 154 335" fill="#898bab" opacity=".72"/>
    <path d="M0 371Q72 378 140 419Q46 390 0 406M360 354Q257 366 187 413Q291 376 360 393" fill="#fff6ec"/>
    ${wood(id,"#272d46",[[57,375,.84],[308,376,1.02],[346,384,1.36]],"iced")}
    <path fill="#e5e5ef" d="M274 373Q307 352 360 361V379Q309 367 274 373M0 384Q50 353 92 367Q53 365 0 384"/>
    <g transform="translate(0 130)">${snow(116,358,258)}</g>
    ${border(10,"#dcbf94")}`;
  }


  return [
    edition("Peppermint","mint","#a41435","#b4782f",peppermint),
    edition("Gold star","star","#fff3ca","#f7c15f",goldStar),
    edition("Village","town","#fff8df","#d6a75d",village,"#29335b"),
    edition("Robin","bird","#124b43","#ba343b",robin),
    edition("Snow globe","globe","#fff3d8","#ffc673",globe),
    edition("Gingerbread","cottage","#a02236","#bf593c",gingerbread),
    edition("Polar night","polar","#fff5d5","#ffc975",polarNight,"#154467"),
    edition("Nutcracker","soldier","#ffecbc","#ffc975",nutcracker),
    edition("Winter stag","stag","#fff9e8","#e5c683",winterStag,"#2a484e"),
    edition("Evergreen","wintergreen","#294e45","#ad754b",evergreen),
    edition("Cottage","haven","#fff7e9","#edc67e",snowCottage,"#464160"),
    ...keepsakeCovers({edition,border,pair,stars,snow,gradient,repeat,shine})
  ];
}
