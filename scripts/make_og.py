"""Draw the blog's share pictures: the 1200 x 630 card a link shows on LinkedIn, Slack, X or in a chat app.

One per post (web/og/<slug>.jpg), one for the list (web/og/blog.jpg) and one for the course's own pages (web/og/home.jpg). Each card has the post's title, the small
line above it (seo.og_card) and Penny. The words go into the JPEG as well, as its comment, so
tests/test_blog.py can tell a picture that no longer matches its post. Rerun this after you change a title:

    uv run --with playwright python scripts/make_og.py           # every card
    uv run --with playwright python scripts/make_og.py <slug>    # just these
"""
import html
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import seo  # noqa: E402

PENNY = (ROOT / "web" / "art" / "penny.svg").read_text(encoding="utf-8")

PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; }}
html, body {{ width: 1200px; height: 630px; overflow: hidden; }}
body {{ background: #fbfaf7; color: #14213d; font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  display: grid; grid-template-columns: 1fr 360px; }}
.text {{ padding: 64px 0 56px 72px; display: flex; flex-direction: column; }}
.brand {{ font-size: 26px; font-weight: 700; display: flex; align-items: center; gap: 12px; }}
.brand i {{ width: 16px; height: 16px; border-radius: 50%; background: #0f766e; }}
.eyebrow {{ margin-top: auto; font-size: 24px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: #0f766e; }}
h1 {{ margin-top: 14px; font-size: var(--size); line-height: 1.12; letter-spacing: -.015em; font-weight: 800; max-width: 760px; }}
.line {{ margin-top: 28px; font-size: 23px; color: #5c677d; }}
.side {{ background: #0f766e; display: grid; place-items: center; position: relative; }}
.side::before {{ content: ""; position: absolute; inset: 0; background: radial-gradient(circle at 50% 46%, #14a394 0, transparent 62%); }}
.side svg {{ position: relative; width: 268px; height: 268px; border-radius: 50%; box-shadow: 0 0 0 10px #fbfaf7; }}
</style></head><body>
<div class="text"><div class="brand"><i></i>{site}</div>
<p class="eyebrow">{eyebrow}</p><h1 style="--size:{size}px">{title}</h1>
<p class="line">A free, hands-on course: build an AI support agent</p></div>
<div class="side">{penny}</div></body></html>"""


def stamp(jpg: bytes, text: str) -> bytes:
    """Put the card's words into the JPEG as a comment (a COM segment), right after its start marker."""
    data = text.encode("utf-8")
    return jpg[:2] + b"\xff\xfe" + struct.pack(">H", len(data) + 2) + data + jpg[2:]


def draw(page, card: dict) -> None:
    for size in (72, 66, 60, 54, 48):  # the biggest type that keeps the title to three lines
        page.set_content(PAGE.format(site=seo.SITE_NAME, eyebrow=html.escape(card["eyebrow"]),
                                     title=html.escape(card["title"]), size=size, penny=PENNY))
        lines = page.evaluate("() => { const h = document.querySelector('h1'); "
                              "return Math.round(h.getBoundingClientRect().height / parseFloat(getComputedStyle(h).lineHeight)); }")
        if lines <= 3:
            break
    jpg = page.screenshot(type="jpeg", quality=86, clip={"x": 0, "y": 0, "width": seo.OG_SIZE[0], "height": seo.OG_SIZE[1]})
    out = seo.OG / f"{card['name']}.jpg"
    out.write_bytes(stamp(jpg, seo.og_stamp(card)))
    print(f"{out.relative_to(ROOT)}  {size}px, {lines} lines, {out.stat().st_size // 1024} KB")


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
