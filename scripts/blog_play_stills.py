"""Make the still a blog post's lesson Try it shows before a reader presses Play (seo.py, kind: lesson).

Each `kind: lesson` play in blog/*.md names a `still`. This opens the lesson, keeps only its Try it, and saves it as
web/blog-play/<still>-laptop.jpg and <still>-phone.jpg, at the width the card gives it on the post. Rerun it when a
lesson's Try it looks different. With the site up:

    uv run uvicorn server:app --port 8800
    uv run --with playwright python scripts/blog_play_stills.py
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import seo  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

TALL = 340  # the card shows the top 300px of the still and fades it out; keep a bit more

TRIM = """([sel, w]) => { const s = document.querySelector(sel).closest('.du-try'); s.classList.remove('du-later'); s.style.cssText += ';margin:0;border:0;border-radius:0;box-shadow:none';
  document.head.append(...document.body.querySelectorAll('style, link[rel=stylesheet]'));  // a unit's own <style> sits in the body
  document.body.replaceChildren(s); document.body.style.cssText = 'margin:0;padding:0;background:#fff;min-width:0';
  document.documentElement.style.cssText = 'background:#fff'; s.style.width = w + 'px'; return s.scrollHeight; }"""


def lesson_plays():
    for p in seo.posts():
        for name, f in (p.get("plays") or {}).items():
            if f["kind"] == "lesson":
                yield p["slug"], name, f


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default="http://localhost:8800")
    b = ap.parse_args().base.rstrip("/")
    seo.STILLS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for slug, name, f in lesson_plays():
            for dev, phone in (("laptop", False), ("phone", True)):
                view = {"width": 390, "height": 844} if phone else {"width": 1280, "height": 800}
                c = br.new_context(viewport=view, device_scale_factor=2, is_mobile=phone, has_touch=phone)
                pg = c.new_page()
                pg.goto(f"{b}/blog/{slug}")
                w = round(pg.locator(f"#play-{name} .pl-pre").bounding_box()["width"]) - 4  # inside its 2px border
                pg.goto(f"{b}/learn/{f['unit']}#{f['lesson']}")
                pg.wait_for_selector(f["sel"], state="attached")
                pg.wait_for_timeout(800)
                h = pg.evaluate(TRIM, [f["sel"], w])
                pg.set_viewport_size({"width": max(w, 320), "height": max(h, TALL)})
                out = seo.STILLS / f"{f['still']}-{dev}.jpg"
                pg.screenshot(path=str(out), type="jpeg", quality=72, clip={"x": 0, "y": 0, "width": w, "height": min(h, TALL)})
                print(f"{out.relative_to(ROOT)}: {w} wide, {out.stat().st_size // 1024} KB")
                c.close()
        br.close()


if __name__ == "__main__":
    main()
