"""The Playground menu's square tiles: web/art/tools-<key>-thumb.webp, cut from each tool's card print
(web/art/tools-<key>-hero.webp) around its subject, the owner's pick of layout C (2026-12-19). A print is 3 to 1, so a
plain centre crop cuts the padlock's key off or shows only paper: CROPS names the box to keep, in the 720-wide print's
pixels, and a box that isn't square is padded with the print's own ground. 96px square, so a 32 or 36px tile stays sharp
on a phone's 3x screen.
Run again after a print is redrawn: uv run python scripts/make_tool_thumbs.py
"""
import pathlib

import PIL.Image
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
ART = ROOT / "web" / "art"
SIZE = 96
# (left, top, right, bottom) in the 720 x 240 print
CROPS = {"rag": (250, 8, 470, 228), "trace": (226, 36, 406, 216), "redteam": (194, 16, 348, 192),
         "decide": (248, 10, 472, 234), "roi": (200, 12, 520, 236), "detective": (244, 4, 448, 208),
         "chef": (196, 0, 464, 228)}


def thumb(key: str) -> Image.Image:
    im = PIL.Image.open(ART / f"tools-{key}-hero.webp").convert("RGB")  # a picture: PIL.Image.open, which the encoding check skips
    k = im.width / 720
    box = tuple(round(v * k) for v in CROPS[key])
    part = im.crop(box)
    side = max(part.size)
    tile = Image.new("RGB", (side, side), im.getpixel((box[0], box[1])))  # the print's ground, at the box's corner
    tile.paste(part, ((side - part.width) // 2, (side - part.height) // 2))
    return tile.resize((SIZE, SIZE), Image.LANCZOS)


def main():
    for key in CROPS:
        out = ART / f"tools-{key}-thumb.webp"
        thumb(key).save(out, "WEBP", quality=86, method=6)
        print(out.relative_to(ROOT), out.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
