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
          ${text(d.greeting.trim() || "Merry Christmas",d.font,d.font===0?42:33,267,"",id+"-title")}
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

  return [
    edition("Peppermint","mint","#a41435","#b4782f",peppermint),
    edition("Gold star","star","#fff3ca","#f7c15f",goldStar),
    edition("Village","town","#fff8df","#d6a75d",village,"#29335b"),
    edition("Robin","bird","#124b43","#ba343b",robin),
    edition("Snow globe","globe","#fff3d8","#ffc673",globe),
    edition("Gingerbread","cottage","#a02236","#bf593c",gingerbread),
    edition("Polar night","polar","#fff5d5","#ffc975",polarNight,"#154467"),
    edition("Nutcracker","soldier","#ffecbc","#ffc975",nutcracker)
  ];
}
