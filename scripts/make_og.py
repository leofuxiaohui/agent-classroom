"""Draw the share pictures: the 1200 x 630 card a link shows on LinkedIn, Slack, X or in a chat app.

One per post (web/og/<slug>.jpg), one per free tool (web/og/tool-<key>.jpg: a post's layout with a chip over the title,
"Free game"), one for the list (web/og/blog.jpg) and one for the course's own pages (web/og/home.jpg),
in the home page's look: cream paper, the dot grid, ink outlines, hard shadows, and Kai beside the name as in the bar.
A post's card is its own hero print, whole, in a sticker frame, with its title under it (seo.og_card). The home and
blog cards say what the home page's hero says, its three lines on their pink and mint stickers. The words, and the
print's file, go into the JPEG as its comment, so tests/test_blog.py can tell a picture that no longer matches its post.
Rerun this after you change a title or a print:

    uv run --with playwright python scripts/make_og.py           # every card
    uv run --with playwright python scripts/make_og.py <slug>    # just these
"""
import base64
import html
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import seo  # noqa: E402

KAI = "data:image/svg+xml;base64," + base64.b64encode((ROOT / "web" / "art" / "kai-paper.svg").read_bytes()).decode()

CSS = """* { box-sizing: border-box; margin: 0; }
html, body { width: 1200px; height: 630px; overflow: hidden; }
body { position: relative; color: #22252a; font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  background: #f8f5ec radial-gradient(#b7ab8f66 1.3px, transparent 1.3px) 0 0 / 24px 24px; }
.corner { display: inline-flex; align-items: center; gap: 14px; flex: none; white-space: nowrap; color: #22252a;
  font-family: ui-rounded, "SF Pro Rounded", "Arial Rounded MT Bold", system-ui, sans-serif; font-weight: 700; }
h1 { font-weight: 850; letter-spacing: -.035em; line-height: 1.08; }
"""

# A post: the print is 3:1 (1440 x 480), so in a 1080 frame it's 360 tall and nothing of it is cut.
POST = """<!doctype html><html><head><meta charset="utf-8"><style>{css}
.frame {{ position: absolute; top: 34px; left: 57px; width: 1086px; height: 366px; border: 3px solid #22252a; border-radius: 18px;
  overflow: hidden; box-shadow: 6px 8px 0 #22252a; background: #f1eee2; }}
.frame img {{ width: 100%; height: 100%; display: block; }}
.low {{ position: absolute; inset: 414px 0 0 0; padding: 0 60px 6px 64px; display: flex; align-items: center; gap: 40px; justify-content: space-between; }}
h1 {{ font-size: var(--size); }}
.corner {{ font-size: 35px; gap: 16px; }} .corner img {{ width: 64px; height: 64px; }}
.chip {{ display: inline-block; margin-bottom: 10px; border: 2.5px solid #22252a; border-radius: 100px; padding: 2px 16px 5px;
  background: #ffdc6c; font-weight: 750; font-size: 24px; box-shadow: 2px 3px 0 #22252a; }}
</style></head><body><div class="frame"><img src="{pic}" alt=""></div>
<div class="low"><div>{chip}<h1 style="--size:{size}px">{title}</h1></div><span class="corner"><img src="{kai}" alt="">{site}</span></div></body></html>"""

# The home page's card and the blog's: the hero's three lines, nothing beside them.
HERO = """<!doctype html><html><head><meta charset="utf-8"><style>{css}
body {{ padding: 44px 72px 46px; display: flex; flex-direction: column; justify-content: space-between; }}
h1 {{ font-size: 108px; line-height: 1.14; letter-spacing: -.05em; }}
h1 span {{ display: inline-block; margin-top: 12px; padding: 0 20px 9px; border: 3px solid #22252a; border-radius: 15px;
  box-shadow: 5px 7px 0 #22252a; line-height: 1.08; }}
h1 .bk {{ background: #f6c0c4; }} h1 .pv {{ background: #a8e8c2; }}
.foot {{ display: flex; align-items: center; gap: 22px; }}
.corner {{ font-size: 35px; }} .corner img {{ width: 60px; height: 60px; }}
.chip {{ border: 2.5px solid #22252a; border-radius: 100px; padding: 4px 16px 6px; background: #ffdc6c; font-weight: 750; font-size: 24px;
  box-shadow: 2px 3px 0 #22252a; }}
p {{ margin-left: auto; font-size: 31px; color: #414641; font-weight: 500; }}
</style></head><body><h1>{one}<br><span class="bk">{two}</span><br><span class="pv">{three}</span></h1>
<div class="foot"><span class="corner"><img src="{kai}" alt="">{site}</span>{chip}<p>{lede}</p></div></body></html>"""


def stamp(jpg: bytes, text: str) -> bytes:
    """Put the card's words into the JPEG as a comment (a COM segment), right after its start marker."""
    data = text.encode("utf-8")
    return jpg[:2] + b"\xff\xfe" + struct.pack(">H", len(data) + 2) + data + jpg[2:]


def lines(page) -> int:
    return page.evaluate("() => { const h = document.querySelector('h1'); "
                         "return Math.round(h.getBoundingClientRect().height / parseFloat(getComputedStyle(h).lineHeight)); }")


def page_for(card: dict, size: int) -> str:
    site = html.escape(seo.SITE_NAME)
    chip = f'<span class="chip">{html.escape(card["chip"])}</span>' if card.get("chip") else ""
    if card["kind"] == "hero":
        one, two, three = (html.escape(x) for x in card["lines"])
        return HERO.format(css=CSS, kai=KAI, site=site, chip=chip, one=one, two=two, three=three, lede=html.escape(card["lede"]))
    pic = seo.ROOT / "web" / "art" / card["print"].split("?")[0]
    src = "data:image/webp;base64," + base64.b64encode(pic.read_bytes()).decode()
    return POST.format(css=CSS, kai=KAI, site=site, pic=src, size=size, chip=chip, title=html.escape(card["title"]))


def draw(page, card: dict) -> None:
    sizes = (108,) if card["kind"] == "hero" else (56, 52, 48, 44, 40, 36, 33)  # a post: the biggest that keeps 2 lines
    for size in sizes:
        page.set_content(page_for(card, size))
        page.wait_for_load_state()
        n = lines(page)
        if n <= (3 if card["kind"] == "hero" else 2):
            break
    for quality in (76, 72, 68, 64):  # a busy print can top the 150 KB a link preview should load (tests/test_blog.py)
        jpg = page.screenshot(type="jpeg", quality=quality, clip={"x": 0, "y": 0, "width": seo.OG_SIZE[0], "height": seo.OG_SIZE[1]})
        if len(jpg) < 148_000:
            break
    out = seo.OG / f"{card['name']}.jpg"
    out.write_bytes(stamp(jpg, seo.og_stamp(card)))
    print(f"{out.relative_to(ROOT)}  {size}px, {n} lines, {out.stat().st_size // 1024} KB")


def main(only: list[str]) -> None:
    from playwright.sync_api import sync_playwright
    seo.OG.mkdir(parents=True, exist_ok=True)
    cards = seo.og_cards()
    keep = {c["name"] for c in cards}
    for stale in seo.OG.glob("*.*"):  # a card whose post is gone
        if stale.stem not in keep:
            stale.unlink()
            print(f"removed {stale.relative_to(ROOT)}")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": seo.OG_SIZE[0], "height": seo.OG_SIZE[1]}, device_scale_factor=1)
        for card in cards:
            if not only or card["name"] in only:
                draw(page, card)
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1:])
