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
  return [
    ["Candlelight","#ed9859","#ffe3b3",candlelight()],
    ["Northern lights","#101745","#008387",polarSky()],
    ["Velvet theatre","#361738","#241533",theatre()]
  ];
})();
