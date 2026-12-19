"""Kai's face as the site's icon, in the sizes search engines and phones ask for, drawn from web/art/kai-paper.svg.

The tab already wears the SVG, and Google reads it, but Bing and many other crawlers fetch /favicon.ico and read no
SVG, a phone's home screen wants a 180 px PNG on a solid ground, and Google wants the Organization logo at 112 px or
more. Run it again after Kai's face changes:

    uv run --with playwright python scripts/make_icons.py

Writes web/art/kai.ico (16, 32 and 48 px, served at /favicon.ico), web/art/kai-180.png (apple-touch-icon, on the
Cream paper) and web/art/kai-512.png (the logo in search data). No other packages: Chromium draws the SVG, and the
.ico holds the PNGs as they are, which every browser and crawler reads.
"""
import base64
import struct
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "web" / "art"
PAPER = "#fdfaf4"  # body.site in web/style.css: the Cream paper


def draw(page, svg: str, px: int, ground: str = "transparent", pad: int = 0) -> bytes:
    src = "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode()
    page.set_viewport_size({"width": px, "height": px})
    page.set_content(f'<body style="margin:0;background:{ground}"><img src="{src}" '
                     f'style="display:block;box-sizing:border-box;width:{px}px;height:{px}px;padding:{pad}px"></body>')
    page.wait_for_function("document.images[0].complete")
    return page.screenshot(omit_background=ground == "transparent", type="png")


def ico(pngs: dict[int, bytes]) -> bytes:
    """An .ico whose images are PNGs: a 6-byte header, a 16-byte entry each, then the images."""
    head = struct.pack("<HHH", 0, 1, len(pngs))
    offset, entries, body = 6 + 16 * len(pngs), b"", b""
    for px, png in sorted(pngs.items()):
        entries += struct.pack("<BBBBHHII", px % 256, px % 256, 0, 0, 1, 32, len(png), offset + len(body))
        body += png
    return head + entries + body


def main() -> None:
    svg = (ART / "kai-paper.svg").read_text(encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(device_scale_factor=1)
        (ART / "kai.ico").write_bytes(ico({px: draw(page, svg, px) for px in (16, 32, 48)}))
        (ART / "kai-180.png").write_bytes(draw(page, svg, 180, PAPER, pad=10))  # iOS rounds the corners: keep Kai clear of them
        (ART / "kai-512.png").write_bytes(draw(page, svg, 512))
        browser.close()
    for name in ("kai.ico", "kai-180.png", "kai-512.png"):
        print(name, (ART / name).stat().st_size, "bytes")


if __name__ == "__main__":
    main()
