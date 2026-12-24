"""A blog post's slides, as pictures: opens a slide deck in a browser, lights every part of a list or a line of code
(the deck dims what the speaker isn't on), and saves each slide's finished state to web/blog-deck/<post>/NN.webp with its
line in slides.json (seo.py draws them: `deck:` in blog/README.md).

    uv run --with playwright --with pillow python scripts/deck_slides.py <deck.html> <post> --skip 2,59
"""
import argparse
import io
import json
import pathlib
from concurrent.futures import ThreadPoolExecutor

import PIL.Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIT = (".fm .f,.fm .f.lit,.fm .code .l,.code.fm .l,.fm .rn,.rows.fm .tl.in{opacity:1!important}.fm .f.lit{transform:none!important}"
       "#help,#pos{display:none!important}")
META = """__deck.S.map(s=>{const b=s.beats[s.beats.length-1]||{};return {n:s.beats.length,name:s.name||'',kind:s.kind,
 say:(b.cap||(s.kind=='title'?s.sub:'')||s.name||'').replace(/<[^>]+>/g,'')}})"""


def shoot(url: str, out: pathlib.Path, skip: set[int], k: int, of: int) -> list[dict]:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1600, "height": 900})
        page.goto(url + "#1")
        page.wait_for_function("window.__deck")
        page.add_style_tag(content=LIT)
        meta = page.evaluate(META)
        keep = [i for i in range(len(meta)) if i + 1 not in skip]
        for at, i in list(enumerate(keep, 1))[k::of]:
            page.evaluate(f"__deck.show({i},{meta[i]['n'] - 1},false)")
            page.wait_for_timeout(1300)
            im = PIL.Image.open(io.BytesIO(page.screenshot()))
            im.convert("RGB").save(out / f"{at:02d}.webp", quality=80, method=6)
        browser.close()
    return [{"name": meta[i]["name"], "say": meta[i]["say"], "title": meta[i]["kind"] == "title"} for i in keep]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("deck", type=pathlib.Path)
    ap.add_argument("post")
    ap.add_argument("--skip", default="", help="slides to leave out, by their number in the deck")
    a = ap.parse_args()
    out = ROOT / "web" / "blog-deck" / a.post
    out.mkdir(parents=True, exist_ok=True)
    skip = {int(n) for n in a.skip.split(",") if n}
    with ThreadPoolExecutor(4) as pool:
        slides = list(pool.map(lambda k: shoot(a.deck.resolve().as_uri(), out, skip, k, 4), range(4)))[0]
    (out / "slides.json").write_text(json.dumps(slides, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(slides)} slides in {out.relative_to(ROOT).as_posix()}, "
          f"{sum(f.stat().st_size for f in out.glob('*.webp')) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
