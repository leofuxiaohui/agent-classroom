"""The video and the slides at the top of a blog post that came from a talk (`deck:` in its front matter).

The slides are pictures in web/blog-deck/<post>/ (scripts/deck_slides.py makes them), with each slide's line in
slides.json. YouTube loads only when a reader presses play, so the page sets none of its cookies before that, and with no
script the picture is a link to the video. A `[step: key]` line in the body is a part's own row of links: its slides, its
moment in the video, and where to try it. seo.py calls this module; BLOG_SOP.md P14 is the rule.
"""
import html
import json
import re
from pathlib import Path

DECKS = Path(__file__).resolve().parent.parent / "web" / "blog-deck"
STEP = re.compile(r"^\[step: ([\w-]+)\]$", re.M)
e = html.escape


def slides(p: dict) -> list[dict]:
    """Each slide's picture, its line, and which part it belongs to."""
    folder, parts = DECKS / p["slug"], p["deck"]["parts"]
    rows = json.loads((folder / "slides.json").read_text(encoding="utf-8"))
    return [{"src": f"/static/blog-deck/{p['slug']}/{n:02d}.webp", "say": r["say"],
             "part": max(k for k, x in enumerate(parts) if x["slide"] <= n)} for n, r in enumerate(rows, 1)]


def clock(s: int) -> str:
    return f"{s // 60}:{s % 60:02d}"


def watch(p: dict, at: int = 0) -> str:
    return f"https://www.youtube.com/watch?v={p['deck']['video']['id']}" + (f"&t={at}s" if at else "")


def minutes(p: dict) -> int:
    return round(p["deck"]["video"]["seconds"] / 60)


def step_row(p: dict, key: str) -> str:
    x = next(x for x in p["deck"]["parts"] if x["key"] == key)
    name = e(x["name"])
    go = f'<a class="dk-go" href="{e(x["href"])}">{e(x["go"])} →</a>' if x.get("href") else ""
    return (f'\n<p class="dk-row"><a href="#slides" data-slide="{x["slide"]}" aria-label="Slides: {name}">Slides</a>'
            f'<a href="{e(watch(p, x["at"]))}" data-t="{x["at"]}" aria-label="Video at {clock(x["at"])}: {name}">Video {clock(x["at"])}</a>{go}</p>\n')


def steps(p: dict, body: str, *, text: bool = False, base: str = "") -> str:
    """Each [step: key] line as its row of links (StopIteration: the key isn't one of the deck's parts)."""
    if not p.get("deck"):
        return body

    def one(m):
        if not text:
            return step_row(p, m[1])
        x = next(x for x in p["deck"]["parts"] if x["key"] == m[1])
        lesson = f" · [{x['go']}]({base}{x['href']})" if x.get("href") else ""
        return f"[Video at {clock(x['at'])}]({watch(p, x['at'])}){lesson}"
    return STEP.sub(one, body)


def top(p: dict, head: str) -> str:
    """The title beside the video, then the slides at full width."""
    d, rows = p["deck"], slides(p)
    parts, v, folder = d["parts"], d["video"], f"/static/blog-deck/{p['slug']}"
    first = rows[0]
    segs = "".join(f'<button type="button" data-slide="{x["slide"]}" title="{e(x["name"])}" aria-label="{e(x["name"])}"><i></i></button>' for x in parts)
    data = e(json.dumps({"slides": rows, "parts": [x["name"] for x in parts]}, ensure_ascii=False))
    return f"""<section class="dk-hero"><div>{head}
<p class="dk-act"><a class="bl-btn" href="{e(d["button"]["href"])}">{e(d["button"]["text"])}</a><a href="#slides">See the slides ↓</a></p></div>
<div class="dk-vid" id="video" data-id="{e(v["id"])}" data-title="{e(v["title"])}"><a href="{e(watch(p))}" aria-label="Play the video, {minutes(p)} minutes"><img src="{folder}/video.webp" width="960" height="540" alt="" fetchpriority="high"><b>{minutes(p)} min</b></a></div></section>
<section class="dk" id="slides" aria-label="The slides" data-deck="{data}"><div class="dk-stage"><img src="{first["src"]}" width="1600" height="900" alt="{e(parts[0]["name"])}: {e(first["say"])}"><button type="button" class="dk-prev" tabindex="-1" aria-hidden="true" hidden></button><button type="button" class="dk-next" tabindex="-1" aria-hidden="true" hidden></button></div>
<p class="dk-say" aria-live="polite">{e(first["say"])}</p><div class="dk-segs" hidden>{segs}</div>
<div class="dk-bar" hidden><span class="dk-now"><b>{e(parts[0]["name"])}</b><small>1 of {len(rows)}</small></span><button type="button" class="dk-k dk-prev" aria-label="Previous slide" disabled>←</button><button type="button" class="dk-k dk-next" aria-label="Next slide">→</button><button type="button" class="dk-k dk-full">Full screen</button></div></section>"""


def ld(p: dict, url: str, base: str) -> dict:
    """The video for search engines, with each part as a key moment."""
    v, parts = p["deck"]["video"], p["deck"]["parts"]
    ends = [x["at"] for x in parts[1:]] + [v["seconds"]]
    return {"@type": "VideoObject", "name": v["title"], "description": p["description"], "uploadDate": v["date"].isoformat(),
            "thumbnailUrl": f"{base}/static/blog-deck/{p['slug']}/video.webp", "duration": f"PT{v['seconds'] // 60}M{v['seconds'] % 60}S",
            "embedUrl": f"https://www.youtube.com/embed/{v['id']}",
            "hasPart": [{"@type": "Clip", "name": x["name"], "startOffset": x["at"], "endOffset": end, "url": f"{url}?t={x['at']}"}
                        for x, end in zip(parts, ends)]}


CSS = """<style>
.dk-hero { display: grid; grid-template-columns: minmax(0,1fr) 440px; gap: 40px; align-items: center; margin-bottom: 34px; }
.dk-hero.on { grid-template-columns: minmax(0,1fr); gap: 24px; }
.dk-hero h1 { margin-bottom: 14px; } .dk-act { display: flex; flex-wrap: wrap; gap: 14px 20px; align-items: center; margin: 18px 0 0; }
.dk-act > a:not(.bl-btn) { display: inline-flex; min-height: 44px; align-items: center; font-weight: 600; }
.dk-vid { border: var(--pw) solid var(--ink); border-radius: 14px; overflow: hidden; box-shadow: var(--sd); aspect-ratio: 16/9; background: #17161c; scroll-margin-top: 78px; }
.dk-vid a { position: relative; display: block; height: 100%; } .dk-vid img, .dk-vid iframe { width: 100%; height: 100%; object-fit: cover; display: block; border: 0; }
.dk-vid b { position: absolute; right: 10px; bottom: 10px; display: flex; align-items: center; gap: 9px; background: var(--brand); color: #fff; border: var(--pw) solid var(--ink); border-radius: 999px; font: 700 15px/1 var(--round); padding: 10px 15px 10px 13px; }
.dk-vid b::before { content: ""; border-left: 12px solid #fff; border-block: 7px solid transparent; } .dk-vid a:hover b { background: #0c625b; }
.dk { border: var(--pw) solid var(--ink); border-radius: 14px; background: #17161c; color: #fff; box-shadow: var(--sd); overflow: hidden; margin-bottom: 40px; scroll-margin-top: 78px; }
.dk [hidden] { display: none; } .dk-stage { position: relative; background: #fbfaff; } .dk-stage img { display: block; width: 100%; height: auto; aspect-ratio: 16/9; object-fit: contain; }
.dk-stage button { position: absolute; inset: 0 auto 0 0; width: 38%; background: none; border: 0; cursor: w-resize; } .dk-stage .dk-next { inset: 0 0 0 auto; width: 62%; cursor: e-resize; }
.dk-segs { display: flex; gap: 4px; padding: 0 14px; } .dk-segs button { flex: 1; height: 26px; padding: 0; background: none; border: 0; cursor: pointer; display: flex; align-items: center; }
.dk-segs i { display: block; width: 100%; height: 5px; border-radius: 3px; background: linear-gradient(90deg, #f2b233 var(--p,0%), #4a4658 var(--p,0%)); } .dk-segs button:hover i { height: 9px; }
.dk-bar { display: flex; align-items: center; gap: 10px; padding: 0 14px 12px; } .dk-now { margin-right: auto; min-width: 0; display: flex; align-items: baseline; gap: 12px; }
.dk-now b { font: 700 16px/1.3 var(--round); } .dk-now small { color: #bdb8cc; font-size: 14px; white-space: nowrap; }
.dk-k { min-width: 44px; height: 44px; border-radius: 12px; border: 1.5px solid #8a859c; background: #26242f; color: #fff; font: 700 16px/1 var(--round); cursor: pointer; padding: 0 14px; white-space: nowrap; flex: none; }
.dk-k:hover { background: #38354a; } .dk-k:disabled { opacity: .4; cursor: default; } .dk button:focus-visible { outline: 3px solid #f2b233; outline-offset: 2px; }
.dk-say { display: none; margin: 0; }
article .dk-row { display: flex; flex-wrap: wrap; gap: 0 18px; margin: -4px 0 6px; font-size: 15px; } .dk-row a { display: inline-flex; align-items: center; min-height: 34px; } .dk-row .dk-go { font-weight: 650; }
article h3 + .dk-row { margin-top: -10px; }
.dk-on { overflow: hidden; } .dk.full { position: fixed; inset: 0; z-index: 50; border: 0; border-radius: 0; margin: 0; display: flex; flex-direction: column; justify-content: center; } .dk.full .dk-stage { background: #17161c; }
.dk.full .dk-stage img { width: auto; max-width: 100%; height: calc(100vh - 86px); margin: 0 auto; }
@media (max-width: 760px) {
  .dk-hero { grid-template-columns: minmax(0,1fr); gap: 20px; margin-bottom: 26px; } .dk-vid b { right: 8px; bottom: 8px; font-size: 13px; padding: 7px 11px 7px 10px; gap: 7px; } .dk-vid b::before { border-left-width: 10px; border-block-width: 6px; } .dk-row a { min-height: 44px; }
  .dk:not(.full) { margin-inline: -16px; border-radius: 0; border-inline: 0; box-shadow: none; }
  .dk-segs { gap: 3px; padding: 0 12px; } .dk-bar { padding: 0 12px 12px; gap: 8px; } .dk-now { display: block; } .dk-now b { font-size: 15px; display: block; } .dk-k { padding: 0 11px; font-size: 15px; }
  .dk:not(.full) .dk-say { display: block; font-size: 17px; line-height: 1.4; padding: 14px 14px 4px; min-height: 66px; }
}
@media (max-width: 760px) and (orientation: portrait) {  /* full screen on a phone held upright: the slide turned on its side, to fill it */
  .dk.full { inset: 0 auto auto 0; width: 100vh; width: 100dvh; height: 100vw; transform-origin: 0 0; transform: translateX(100vw) rotate(90deg); }
  .dk.full .dk-stage img { height: calc(100vw - 74px); } .dk.full .dk-now { display: flex; } .dk.full .dk-bar { padding-bottom: 4px; } .dk.full .dk-segs button { height: 20px; }
}
</style>"""

JS = """<script>(function () {
  const dk = document.querySelector(".dk"), D = JSON.parse(dk.dataset.deck), S = D.slides, $ = (q) => dk.querySelector(q), all = (q) => [...dk.querySelectorAll(q)];
  let i = 0;
  all("[hidden]").forEach((x) => { x.hidden = false; });
  function show(n) {
    i = Math.max(0, Math.min(S.length - 1, n));
    const s = S[i], img = $(".dk-stage img");
    img.src = s.src; img.alt = `${D.parts[s.part]}: ${s.say}`;
    $(".dk-say").textContent = s.say; $(".dk-now b").textContent = D.parts[s.part]; $(".dk-now small").textContent = `${i + 1} of ${S.length}`;
    $(".dk-bar .dk-prev").disabled = !i; $(".dk-bar .dk-next").disabled = i === S.length - 1;
    all(".dk-segs i").forEach((b, k) => {
      const mine = S.filter((x) => x.part === k).length, from = S.findIndex((x) => x.part === k);
      b.style.setProperty("--p", `${Math.max(0, Math.min(1, (i - from + 1) / mine)) * 100}%`);
    });
    if (S[i + 1]) new Image().src = S[i + 1].src;
  }
  const phone = () => innerWidth <= 760, isFull = () => dk.classList.contains("full");
  function full(on) {
    dk.classList.toggle("full", on); document.documentElement.classList.toggle("dk-on", on);
    $(".dk-full").textContent = on ? "Close" : "Full screen";
    if (phone()) return;
    if (on && dk.requestFullscreen) dk.requestFullscreen().catch(() => {});
    else if (!on && document.fullscreenElement) document.exitFullscreen();
  }
  document.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement && isFull() && !phone()) full(false); });
  dk.addEventListener("click", (ev) => {
    const b = ev.target.closest("button"); if (!b) return;
    if (b.classList.contains("dk-next")) show(i + 1);
    else if (b.classList.contains("dk-prev")) show(i - 1);
    else if (b.classList.contains("dk-full")) full(!isFull());
    else if (b.dataset.slide) show(b.dataset.slide - 1);
  });
  // the arrow keys turn the slides while they're on screen, never while you type or play the video
  let seen = false;
  new IntersectionObserver((es) => { seen = es[es.length - 1].isIntersecting; }, { threshold: 0.5 }).observe(dk);
  addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && isFull()) return full(false);
    if (!(seen || isFull()) || ev.altKey || ev.ctrlKey || ev.metaKey || /^(INPUT|TEXTAREA|SELECT)$/.test(ev.target.tagName)) return;
    if (ev.key === "ArrowRight") show(i + 1); else if (ev.key === "ArrowLeft") show(i - 1);
  });
  let x0 = null, y0 = 0;
  dk.addEventListener("touchstart", (ev) => { x0 = ev.touches.length === 1 ? ev.touches[0].clientX : null; y0 = ev.touches[0].clientY; }, { passive: true });
  dk.addEventListener("touchend", (ev) => {
    if (x0 === null) return;
    const t = ev.changedTouches[0], dx = t.clientX - x0, dy = t.clientY - y0, side = isFull() && innerHeight > innerWidth, d = side ? dy : dx;
    x0 = null; if (Math.abs(d) > 45 && Math.abs(d) > Math.abs(side ? dx : dy)) show(i + (d < 0 ? 1 : -1));
  });
  const soft = matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
  const vid = document.querySelector(".dk-vid");
  function play(at) {
    const f = document.createElement("iframe");
    f.src = `https://www.youtube-nocookie.com/embed/${vid.dataset.id}?autoplay=1&rel=0&start=${at}`;
    f.title = vid.dataset.title; f.allow = "autoplay; encrypted-media; fullscreen; picture-in-picture"; f.allowFullscreen = true;
    f.referrerPolicy = "strict-origin-when-cross-origin";
    vid.replaceChildren(f); vid.parentNode.classList.add("on");
    vid.scrollIntoView({ behavior: soft, block: "start" });
  }
  vid.addEventListener("click", (ev) => { if (ev.target.closest("a") && !ev.ctrlKey && !ev.metaKey) { ev.preventDefault(); play(0); } });
  document.querySelector("article").addEventListener("click", (ev) => {
    const a = ev.target.closest(".dk-row a"); if (!a || ev.ctrlKey || ev.metaKey) return;
    if (a.dataset.slide) { ev.preventDefault(); show(a.dataset.slide - 1); dk.scrollIntoView({ behavior: soft, block: "start" }); }
    else if (a.dataset.t) { ev.preventDefault(); play(+a.dataset.t); }
  });
  const t = parseInt(new URLSearchParams(location.search).get("t"), 10);  // a key moment opened from a search result
  if (t > 0) play(t);
})()</script>"""
