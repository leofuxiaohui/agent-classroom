"""Take the real screenshots blog posts show (seo.py, kind: shot).

Each `kind: shot` figure in blog/*.md names a `shot`, the `page` it comes from, and `sel`, the part of the page to
keep (its top 700px, or `tall:`). This opens the page on a laptop (1280 wide) and a phone (390 wide), presses each of `click:` in turn, and saves
that part as web/blog-shots/<shot>-laptop.jpg and <shot>-phone.jpg. Rerun it when a page looks different. With the
site up:

    uv run uvicorn server:app --port 8800
    uv run --with playwright python scripts/blog_shots.py            # every shot
    uv run --with playwright python scripts/blog_shots.py traces-row # one
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import seo  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

TALL = 700  # a shot is part of a page, not a scroll of it: the top 700px of `sel`, or `tall:` if the figure says


def shots():
    for p in seo.posts():
        for name, f in (p.get("figures") or {}).items():
            if f["kind"] == "shot":
                yield p["slug"], name, f


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("only", nargs="*", help="shot names to take (default: all)")
    ap.add_argument("--base", default="http://localhost:8800")
    args = ap.parse_args()
    b = args.base.rstrip("/")
    seo.SHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for slug, name, f in shots():
            if args.only and f["shot"] not in args.only:
                continue
            for dev, phone in (("laptop", False), ("phone", True)):
                view = {"width": 390, "height": 844} if phone else {"width": 1280, "height": 900}
                c = br.new_context(viewport=view, device_scale_factor=2, is_mobile=phone, has_touch=phone,
                                   reduced_motion="reduce")
                pg = c.new_page()
                pg.goto(f"{b}{f['page']}")
                for sel in f.get("click") or []:
                    pg.locator(sel).first.click()
                    pg.wait_for_timeout(400)
                el = pg.locator(f["sel"]).first
                el.wait_for(state="visible")
                pg.wait_for_timeout(600)
                el.scroll_into_view_if_needed()
                box = el.bounding_box()
                out = seo.SHOTS / f"{f['shot']}-{dev}.jpg"
                pg.screenshot(path=str(out), type="jpeg", quality=78, full_page=True,
                              clip={"x": box["x"], "y": box["y"] + pg.evaluate("scrollY"),
                                    "width": box["width"], "height": min(box["height"], f.get("tall", TALL))})
                print(f"{out.relative_to(ROOT)}: {round(box['width'])} wide, {out.stat().st_size // 1024} KB")
                c.close()
        br.close()


if __name__ == "__main__":
    main()
