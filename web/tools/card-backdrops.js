// Framed at the edges to leave a quiet space in the middle for the card and its shadow.
// The editor, swatches and player all print the same 800 × 700 artwork.
const CardBackdrops = (() => {
  const repeat = (n, fn) => Array.from({length:n}, (_,i)=>fn(i)).join("");
  const mirror = svg => svg+'<g transform="translate(800 0) scale(-1 1)">'+svg+'</g>';
  const gleam = (x,y,r) => `<path transform="translate(${x} ${y}) scale(${r})" d="M0-1Q.08-.05.7 0Q.06.06 0 1Q-.08.07-.7 0Q-.05-.05 0-1" fill="#fff5c2"/>`;
  const glow = (id,c) => `<radialGradient id="${id}"><stop stop-color="${c}"/><stop offset="1" stop-opacity="0" stop-color="${c}"/></radialGradient>`;
  function candlelight() {
    const strand = (x,y,angle) => `<g transform="translate(${x} ${y}) rotate(${angle})">
      <path d="M0 0V33" stroke="#99522c"/><circle cy="36" r="29" fill="url(#glow)"/>
      <path d="M-4 30h8v7h-8z" fill="#b27542"/>
      <ellipse cy="42" rx="5" ry="7" fill="#ffffe9"/></g>`;
    const leaf = `<path d="M0 0Q14-11 8-21Q21-20 25-32Q41-26 56-43Q53-28 64-22Q48-15 53-3Q36-8 31 2Q18-5 0 0" fill="#34674f"/>
       <path d="M0 0Q29-9 56-43Q41-26 25-32Q21-20 8-21Q14-11 0 0" fill="#6f9662"/>`;
    const sprig = `<g transform="translate(64 616) scale(1.38)">
       <path d="M-66 64Q-47 1 63-9" stroke="#855135" fill="none" stroke-width="3"/>
       <use href="#holly" transform="rotate(-72) scale(1.25)"/><use href="#holly" transform="rotate(-24)"/>
       <use href="#holly" transform="rotate(27) scale(1.3)"/><use href="#holly" transform="rotate(76)"/>
       ${[[0,1],[16,-4],[13,11]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="9" fill="#be2240"/><circle cx="${x-2}" cy="${y-3}" r="2.6" fill="#ffb79a"/>`).join("")}
     </g>`;
    return `<defs>${glow("glow","#fffdd8")}<g id="holly">${leaf}</g></defs>
      ${repeat(24,i=>`<circle cx="${i*217%800}" cy="${(i*139+135)%700}" r="${9+i*17%35}" fill="#fff3c3" opacity="${.14+i%4*.05}"/>`)}
      <path d="M-2 35Q400 240 802 35" fill="none" stroke="#ac6140" stroke-width="3"/>
      ${repeat(15,i=>{const u=(i+.5)/15;return strand(u*800,35+410*u*(1-u),21-42*u);})}
      ${mirror(sprig+gleam(86,255,23)+gleam(136,505,12)+gleam(36,388,7))}`;
  }

  function polarSky() {
    const pine = (x,y,k) => `<g transform="translate(${x} ${y}) scale(${k})" fill="#102f4b">
      <path d="M0-95L-15-54L-9-57L-23-34L-14-37L-32-8Q0-2 32-8L14-37L23-34L9-57L15-54Z"/>
      <path d="M0-95L-15-54L0-64L8-61ZM-9-57L-23-34L-5-46L8-42L-6-49ZM-14-37L-32-8L-13-23L2-18L-9-30Z" fill="#8ad4dc"/>
      <path d="M-3-8h6V7h-6z"/></g>`;
    return `<defs>
        <linearGradient id="silk" x2=".65" y2="1">
          <stop stop-color="#ae68ff" stop-opacity="0"/><stop offset=".45" stop-color="#8185fc" stop-opacity=".5"/>
          <stop offset=".88" stop-color="#27ffbd"/><stop offset="1" stop-color="#c6f5ff"/>
        </linearGradient>${glow("pool","#b1ffee")}
      </defs>
      <ellipse cx="175" cy="196" rx="350" ry="250" opacity=".45" fill="url(#pool)"/>
      ${repeat(12,i=>`<path transform="translate(${-5*i} ${-7*i})" d="M-15 155C182 442 318 118 470 195S715 368 920 12V-180H-15Z" fill="url(#silk)" opacity="${.055+i*.008}"/>`)}
      <path d="M0 513L105 396L225 509L376 440L565 509L710 367L800 470V700H0" fill="#a6dfef"/>
      <path d="M0 523L105 396L83 465L127 450L222 535L490 494L578 520L710 367L689 441L716 423L739 461L759 438L800 479V700H0" fill="#467394"/>
      <path d="M0 502Q331 640 800 481V700H0" fill="#244d72"/>
      ${repeat(23,i=>pine(i*37,542+Math.sin(i*.71)*16, .6+(i*7%6)*.17))}
      <path d="M0 541Q180 484 521 579Q699 608 800 503V700H0" fill="#c3ebf8"/>
      ${mirror(pine(43,612,1.9)+pine(122,597,1.22)+gleam(98,158,14)+gleam(173,303,10))}
      <path d="M0 611Q280 540 616 609Q783 635 800 584V700H0" fill="#7298c0"/>
      <path d="M0 650Q214 612 509 644Q762 627 800 616V700H0" fill="#314d75"/>`;
  }

  function theatre() {
    const swag = `M-20 250Q174 218 269-12H-20Z`;
    const curtain = `<path d="M-5 0H198Q140 335 52 404L147 706H-5Z" fill="url(#satin)"/>
      <path d="M-5 0H96Q113 303 39 414L81 706H-5Z" fill="url(#satin)"/>
      <path d="M-5 423Q18 422 62 396L65 409Q32 437-5 440Z" fill="#f0b558" stroke="#ab6f2b" stroke-width="2"/>
      <path d="M60 409Q111 436 96 476" fill="none" stroke="#f8cf7f" stroke-width="4"/>
      <path d="M96 474L80 523Q98 531 112 523Z" fill="#e89b42"/><circle cx="96" cy="479" r="9" fill="#ffe692"/>
      <path d="${swag}" fill="#30091f" transform="translate(0 10)"/>
      ${repeat(4,i=>`<path d="${swag}" transform="translate(0 ${-i*42})" fill="url(#drape)" stroke="${i?"#771030":"#ffc464"}" stroke-width="4"/>`)}
      ${repeat(6,i=>{const y=238-i*7-i*i*3.05;return `<path d="M${i*33+9} ${y}v${33+i*7}" stroke="#f3b459" stroke-width="1.5"/>`+gleam(i*33+9,y+34+i*7,10+i%2*6);})}`;
    return `<defs><linearGradient id="satin" x2="1" y2=".04"><stop stop-color="#630c25"/>
        <stop offset=".45" stop-color="#d9213c"/><stop offset=".66" stop-color="#a30b30"/><stop offset=".93" stop-color="#550a24"/><stop offset="1" stop-color="#f46041"/></linearGradient>
        <linearGradient id="drape" x2=".35" y2="1"><stop stop-color="#650819"/><stop offset=".6" stop-color="#97102d"/>
          <stop offset=".89" stop-color="#e43546"/><stop offset="1" stop-color="#98102d"/></linearGradient>
        ${glow("spot","#e09b85")}</defs>
      <ellipse cx="400" cy="342" rx="404" ry="491" fill="url(#spot)" opacity=".47"/>
      ${mirror(curtain)}`;
  }
  // A single uneven silhouette can be printed in progressively paler inks
  // for faraway ridges. The broken white shapes follow the weight of each bough.
  const spruce = `<path d="M-2 2L-1-187H1L3 2Z"/>
    <path d="M0-208L-3-193L-6-188L-3-188Q-6-178-11-176L-6-176L-13-166L-8-168L-17-157L-13-158L-14-154L-6-157
    Q-12-148-22-145L-17-144L-20-140L-12-142L-15-137L-9-139Q-15-129-27-126L-22-125L-25-122L-18-122L-20-118L-11-122
    Q-18-109-30-108L-24-106L-31-100L-24-101L-26-97L-13-102Q-24-88-36-86L-29-85L-32-82L-26-82L-28-78L-16-81
    Q-22-69-39-65L-33-64L-40-59L-32-60L-34-55L-21-60L-24-56L-13-59Q-27-42-44-41L-39-39L-44-35L-33-36L-36-31L-25-34
    Q-34-23-48-19L-44-18L-49-14L-42-15L-45-11L-30-15L-33-11L-20-17L-25-10L-8-17L-10-13L-1-19
    L11-12L10-16L23-10L19-16L34-10L30-14L48-10L43-14L50-13L40-20L45-19Q30-25 20-38L31-33L29-37L42-34L39-38L46-38
    Q30-44 26-52L34-50L32-53L40-53L33-58L37-58Q20-63 13-78L24-71L23-75L37-73L29-79L34-79Q23-83 16-93
    L26-90L23-94L34-92L29-96L31-97Q18-101 10-115L20-111L18-116L27-113L25-118L29-117Q18-121 12-133L20-130L18-134L26-133
    Q16-139 9-149L19-146L17-150L23-148Q12-155 7-166L15-163L9-174L12-173L5-183L8-182Q3-190 0-208"/>`;
  const snowCaps = `<path fill="#fffcf2" opacity=".81" d="
    M-12-163Q-6-169 0-180L7-169Q2-170 0-173L-3-168ZM-17-144Q-9-151-3-155Q-6-145-17-144M-2-154Q8-147 17-146L10-144Q3-145-2-154
    M-25-123Q-10-131-4-139L-8-130L-14-129Q-18-122-25-123M0-133Q9-132 13-125L26-117Q17-116 12-121L7-120Z
    M-30-103Q-18-110-17-113Q-10-119-2-120L-8-113L-14-112Q-21-103-30-103M0-110Q8-108 16-102L29-96L21-96L19-94L7-102L3-100Z
    M-35-82Q-19-90-14-98L-4-102Q-9-93-15-92L-19-87L-26-87ZM1-95Q13-86 21-84L31-77L23-77L19-80L16-78L6-86L1-85Z
    M-40-60L-26-69Q-18-70-11-78L-4-79L-13-70L-20-67L-22-64ZM0-75L12-70Q21-59 36-56L25-56L22-59L18-58L11-63L8-62Z
    M-42-36Q-24-45-21-51L-11-55L-3-61L-7-52L-17-49L-24-42L-31-42ZM0-55L11-50Q17-45 22-45Q32-37 43-37L33-36L27-38L25-36L11-44L5-43Z
    M-46-15Q-32-23-26-31L-18-32L-8-40L0-40Q-4-33-13-31L-20-26L-26-26L-32-20ZM0-36L7-33L13-33L20-26Q36-22 47-14L33-18L30-17L18-22L11-22Z"/>`;
  function pineLine(x,y,n,spacing,ink) {
    return `<g fill="${ink}">${repeat(n,i=>`<use href="#fir" transform="translate(${x+i*spacing} ${y}) scale(${(i%2?-1:1)*spacing/50} .${16+(i*29+i*i*3)%32})"/>`)}</g>`;
  }

  function firstSnow() {
    return `<defs>
      <linearGradient id="dawn" x2="0" y2="1">
        <stop stop-color="#b2c8c5"/><stop offset=".3" stop-color="#eee2ce"/>
        <stop offset=".49" stop-color="#ffd9b0"/><stop offset=".8" stop-color="#f8f2e8"/>
      </linearGradient>
      <linearGradient id="needles" x2=".32" y2="1"><stop stop-color="#90a79a"/>
        <stop offset=".67" stop-color="#34594e"/><stop offset="1" stop-color="#557670"/></linearGradient>
      ${glow("mist","#fff7de")}
      <g id="fir">${spruce}</g><g id="snowy"><use href="#fir"/>${snowCaps}</g>
    </defs>
    <path d="M0 0H800V700H0Z" fill="url(#dawn)"/>
    <ellipse cx="685" cy="310" rx="270" ry="210" fill="url(#mist)"/>
    <path d="M0 218L51 215Q85 197 110 209L125 205Q151 204 170 214L273 219ZM532 293L651 282L693 287L800 284V292Z" fill="#fffcf2" opacity=".47"/>
    <path d="M0 331Q107 317 225 385T585 357Q720 259 800 308V515H0Z" fill="#d6d3c2"/>
    <path d="M0 349Q74 320 170 342T423 420Q730 357 800 319V495H0Z" fill="#b8c5bb"/>
    ${pineLine(0,461,51,16,"#9dafa5")}
    <path d="M0 426Q155 435 273 444T800 408V564H0Z" fill="#9dafa5"/>
    <ellipse cx="380" cy="427" rx="520" ry="88" fill="url(#mist)" opacity=".84"/>
    ${pineLine(-4,506,38,22,"#718f87")}
    <path fill="#dae3de" d="M0 446Q217 493 367 487T800 461V700H0Z"/>
    <path fill="#fffaf0" d="M0 483Q169 529 344 517T800 474V700H0Z"/>
    <path fill="#cedbd8" d="M0 567Q167 477 434 520Q330 504 190 547L88 581L0 592ZM800 512Q722 526 490 548Q691 542 800 526Z"/>
    <use href="#snowy" transform="translate(132 506) scale(-.87 1.02)" fill="#6f8c82"/>
    <use href="#snowy" transform="translate(678 517) scale(1.05 1.22)" fill="#577769"/>
    <use href="#snowy" transform="translate(731 550) scale(-.95 1.08)" fill="#78968c"/>
    <path fill="#abc1c0" d="M0 565L93 544L55 568L107 564L17 587H0ZM800 555L628 575L693 577L539 601L800 586Z"/>
    <use href="#snowy" transform="translate(35 581) scale(2.15 2.08)" fill="url(#needles)"/>
    <use href="#snowy" transform="translate(99 591) scale(-1.02 1.14)" fill="#4b6e60"/>
    <use href="#snowy" transform="translate(777 593) scale(-1.88 1.76)" fill="url(#needles)"/>
    <path fill="#c5d8d5" d="M0 575Q33 570 81 585Q205 577 360 625Q548 585 673 588Q756 577 800 566V700H0Z"/>
    <path fill="#edf0e9" d="M0 575Q61 570 221 606L36 587ZM800 576Q628 593 475 666L653 611L800 597Z"/>
    <path fill="#fdf9ed" d="M0 649Q154 584 336 615Q573 673 800 594V700H0Z"/>
    <path fill="#d5dfdf" d="M0 672Q64 629 265 609Q156 613 0 649ZM800 644Q699 680 548 692Q728 688 800 671Z"/>`;
  }

  function alpineDusk() {
    const chalet = (x,y,s) => `<g transform="translate(${x} ${y}) scale(${s})">
      <path d="M-18 0V-9L-10-17H14L20-9V0Z" fill="#281f3b"/>
      <path d="M-23-8L-11-19H14L24-8H-1L-11-16Z" fill="#e4c7bf"/>
      <path d="M-13-8h4v5h-4ZM2-8h4v5h-4ZM12-8h4v5h-4Z" fill="#ffce7a"/>
      <ellipse cy="-6" rx="25" ry="13" fill="url(#light)" opacity=".52"/>
    </g>`;
    return `<defs>
      <linearGradient id="sky" x2="0" y2="1">
        <stop stop-color="#182744"/><stop offset=".43" stop-color="#4a6483"/>
        <stop offset=".81" stop-color="#bd9298"/><stop offset="1" stop-color="#f8cdb6"/>
      </linearGradient>
      <linearGradient id="lake" x2=".1" y2="1">
        <stop stop-color="#b69eac"/><stop offset=".28" stop-color="#5c7493"/><stop offset="1" stop-color="#193453"/>
      </linearGradient>
      ${glow("haze","#ffdcb8")}${glow("light","#ffac55")}
      <g id="fir">${spruce}</g>
    </defs>
    <path d="M0 0H800V350H0Z" fill="url(#sky)"/>
    <ellipse cx="103" cy="329" rx="360" ry="147" fill="url(#haze)" opacity=".59"/>
    <path d="M0 256L74 261L98 260L170 267L80 266L0 263ZM571 210L674 204L707 206L800 196V202L739 208ZM650 215L726 207L763 211Z" fill="#fac7b3" opacity=".43"/>
    <path d="M0 314L56 278L86 303L112 296L169 328L233 289L269 322L402 248L453 279L521 212L603 298L669 250L711 256L800 211V438H0Z" fill="#887f96"/>
    <path d="M0 255L48 301L80 319L126 353L172 317L193 310L230 274L247 282L279 260L348 340L480 316L594 253L610 254L632 230L660 218L703 171L719 188L735 196L761 229L787 241L800 253V442H0Z" fill="#425574"/>
    <path d="M0 255L48 301L80 319L56 314L46 317L13 291L24 312L0 296ZM126 353L172 317L193 310L230 274L247 282L279 260L256 301L238 298L222 317L218 309L191 337L182 332Z
      M490 314L594 253L610 254L632 230L660 218L703 171L691 209L678 220L669 251L652 249L642 268L622 263L580 291L596 268Z
      M703 171L719 188L735 196L761 229L787 241L800 253L760 237L731 207L719 204L717 210Z" fill="#dfc4bd"/>
    <path d="M800 265L729 217L749 239L731 237L710 201L704 240L689 261L692 238L665 271L675 268L628 307L659 295L594 333L800 361Z" fill="#364767"/>
    <path d="M0 308Q132 376 328 395L800 266V434H0Z" fill="#56627e"/>
    <path d="M0 332C96 313 189 417 366 402Q597 381 800 303V452H0Z" fill="#344661"/>
    <path d="M0 432H800V700H0Z" fill="url(#lake)"/>
    ${pineLine(0,438,37,22,"#273952")}
    <path fill="#263651" d="M0 401Q63 414 151 404L389 433L674 399L800 406V442H0Z"/>
    ${chalet(45,408,.86)}${chalet(101,417,.53)}${chalet(130,419,.62)}${chalet(736,417,.72)}
    <path d="M0 407L94 419L24 418L213 439L33 434L0 439ZM800 405L715 420L615 433L704 427L665 434L800 427Z" fill="#8595b0"/>
    <path d="M0 442L209 445L127 450L145 454L101 458L119 461L72 467L76 472L0 479ZM800 442L621 445L665 450L641 453L762 467L720 472L800 487Z" fill="#293e60" opacity=".71"/>
    <path d="M25 448H88M54 454H76M45 460H65M48 466H53M100 455H110M122 446H137M713 449H751M727 457H747M730 462H744M739 471H743" fill="none" stroke="#ffc37a" stroke-width="2.3" opacity=".8"/>
    <path d="M47 491H210L127 496ZM93 513H183L144 517ZM627 487H779L730 491ZM687 530H800V532L631 535ZM30 559H219L136 563ZM565 587L755 582L634 591Z" fill="#97acc3" opacity=".47"/>
    <path d="M0 541Q42 528 91 554Q124 551 168 581L127 584L151 589L0 604Z" fill="#20324c"/>
    <use href="#fir" transform="translate(7 564) scale(1.18 1.27)" fill="#13283e"/>
    <use href="#fir" transform="translate(65 562) scale(-.67 .79)" fill="#13283e"/>
    <use href="#fir" transform="translate(96 572) scale(.37 .52)" fill="#20324c"/>
    <path d="M0 562L46 557L99 568L80 569L147 579L105 582L0 584ZM800 571L701 595L749 593L586 641L800 664Z" fill="#abb3c3"/>
    <path d="M0 591L125 589L84 596L132 601L0 610ZM800 613L680 614L630 634L668 640L577 651L800 657Z" fill="#22354e"/>
    <use href="#fir" transform="translate(778 613) scale(-1.15 1.33)" fill="#142840"/>
    <use href="#fir" transform="translate(715 616) scale(.55 .68)" fill="#152943"/>
    <path fill="#152841" d="M0 688Q113 657 255 695L463 704L800 642V700H0Z"/>`;
  }

  // Three botanical shapes, layered loosely at the corners like pressed stems.
  function winterberry() {
    const stem = (kind,x,y,angle,k) => `<use href="#${kind}" transform="translate(${x} ${y}) rotate(${angle}) scale(${k})"/>`;
    const leaf = (x,y,angle,k) => stem("leaf",x,y,angle,k);
    const berries = (x,y,angle,k) => stem("berry",x,y,angle,k);
    // Cut the needles in two passes, so the tips pick up a lighter ink.
    const needles = sign => repeat(23,i=>{
      const x = 4+6*i, y = Math.round(-.002*x*x);
      const w = 15+(i*11%12), h = sign*(20+(i*19%17)-Math.floor(i/2))-i/3;
      return `M${x} ${y}q8 ${Math.round(h*.8)} ${w} ${Math.round(h)}q-13 ${Math.round(h*-.23)} ${-w} ${Math.round(-h)+2}`;
    });
    return `<defs>
      ${glow("wash","#fffbed")}
      <linearGradient id="sage" x2=".72" y2=".65">
        <stop stop-color="#425c4e"/><stop offset="1" stop-color="#8d9e7d"/>
      </linearGradient>
      <radialGradient id="fruit" cx=".33" cy=".34" r=".71">
        <stop stop-color="#df654e"/><stop offset=".74" stop-color="#b03b34"/><stop offset="1" stop-color="#7f2e2b"/>
      </radialGradient>
      <g id="leaf">
        <path d="M0 0Q11-32 54-10Q39 13 0 0" fill="url(#sage)"/>
        <path d="M0 0Q11-32 54-10Q27-14 0 0" fill="#d6d7a5" opacity=".45"/>
        <path d="M0 0Q19-12 45-10" fill="none" stroke="#d3cfa5"/>
      </g>
      <g id="berry">
        <ellipse rx="7.9" ry="9" fill="url(#fruit)"/>
        <path d="M-5 0Q-6-5-1-6Q-4-3-5 0" fill="#ffd1a3"/>
        <ellipse cy="-8" rx="2.4" ry="1.2" fill="#603729"/>
      </g>
      <g id="cedar">
        <path d="M0 1Q80-3 159-51Q82-7 0-3" fill="#635839"/>
        <path fill="#315a4c" d="${needles(1)}"/>
        <path fill="#67816b" d="${needles(-1)}"/>
      </g>
      <g id="leaves">
        <path d="M0 1Q56-19 119-6Q64-24 0-3" fill="#6e6542"/>
        ${leaf(19,-6,-61,1.16)}${leaf(26,-8,55,1.16)}${leaf(55,-11,43,1)}
        ${leaf(64,-11,-39,.99)}${leaf(99,-9,56,.8)}${leaf(110,-8,2,1)}
      </g>
      <g id="spray">
        <path d="M0 0Q67-9 140-58M54-14L67-38L65-47M65-35L80-40M86-28L107-18L116-22M98-22L102-9
          M113-42L115-67M114-55L106-61M134-54L150-47M134-55L138-70"
          fill="none" stroke="#886442" stroke-width="2"/>
        ${berries(80,-40,60,1.16)}${berries(64,-49,-10,.92)}${berries(68,-33,4,.91)}
        ${berries(116,-21,42,1.1)}${berries(104,-8,157,1)}
        ${berries(117,-70,14,.94)}${berries(103,-65,-29,.74)}${berries(116,-59,98,.78)}
        ${berries(151,-47,108,.91)}${berries(138,-72,-8,.83)}${berries(152,-64,50,1)}${berries(138,-53,33,.95)}
      </g>
    </defs>
    <ellipse cx="389" cy="342" rx="485" ry="503" fill="url(#wash)"/>
    ${stem("cedar",-47,61,86,1.31)}${stem("leaves",-25,32,83,1.51)}
    ${stem("cedar",20,-12,54,1.4)}${stem("leaves",14,-22,24,1.3)}${stem("cedar",95,-18,26,1.24)}
    ${stem("spray",-27,12,81,1.25)}${stem("spray",50,-18,49,1)}
    ${stem("cedar",738,696,238,1.06)}${stem("leaves",814,702,252,1.47)}
    ${stem("cedar",810,651,290,1.21)}${stem("leaves",746,722,212,1.4)}
    ${stem("spray",811,695,245,1.42)}${stem("spray",701,713,217,.87)}
    ${stem("leaves",-23,711,-34,.95)}${stem("cedar",-7,710,-15,.89)}
    ${stem("spray",-31,695,-32,.78)}
    ${stem("cedar",827,-13,138,.96)}${stem("leaves",806,-18,163,1.09)}
    ${stem("spray",814,-6,170,.91)}`;
  }

  return [
    ["Candlelight","#ed9859","#ffe3b3",candlelight()],
    ["Northern lights","#101745","#008387",polarSky()],
    ["Velvet theatre","#361738","#241533",theatre()],
    ["First snow","#b2c8c5","#fdf9ed",firstSnow()],
    ["Alpine dusk","#182744","#193453",alpineDusk()],
    ["Winterberry","#e4d2af","#f0ddc3",winterberry()]
  ];
})();
