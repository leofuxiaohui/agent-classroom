"""The clips and the copyable prompts in a blog post on how an Art piece was made (`story:` in its front matter).

A `[clip: name]` line in the body puts one of the post's `clips:` there: a silent loop from web/blog-story/<post>/, or a
still picture when its file is a .webp. A clip loads and plays only while it's on screen, never by itself for a reader who
asked for less motion, and has a pause button. Every quote in such a post is a prompt, so each gets a Copy button.
seo.py calls this module; BLOG_SOP.md P15 is the rule.
"""
import hashlib
import html
import re
from pathlib import Path

CLIPS = Path(__file__).resolve().parent.parent / "web" / "blog-story"
CLIP = re.compile(r"^\[clip: ([\w-]+)\]$", re.M)
e = html.escape


def _src(p: dict, name: str) -> str:
    """The file's address, stamped with its content, so a clip filmed again is fetched again."""
    stamp = hashlib.sha1((CLIPS / p["slug"] / name).read_bytes()).hexdigest()[:8]
    return f"/static/blog-story/{p['slug']}/{name}?v={stamp}"


def _clip(p: dict, name: str) -> str:
    c = p["clips"][name]  # a KeyError: the name isn't in the post's `clips:`
    size = f'width="{c["w"]}" height="{c["h"]}"'
    if c["file"].endswith(".webp"):
        return (f'\n<figure class="st-clip"><img src="{_src(p, c["file"])}" alt="{e(c["text"])}" {size} loading="lazy" decoding="async"></figure>\n')
    still = c["file"].rsplit(".", 1)[0] + ".webp"
    return (f'\n<figure class="st-clip{" st-tall" if c["h"] >= c["w"] else ""}"><video src="{_src(p, c["file"])}" poster="{_src(p, still)}" '
            f'aria-label="{e(c["text"])}" {size} muted loop playsinline preload="none" controls></video></figure>\n')


def body(p: dict, text: str, *, plain: bool = False) -> str:
    """Each [clip: name] line as its clip, or in the .md copy as its words."""
    if not p.get("story"):
        return text
    return CLIP.sub(lambda m: f"*{p['clips'][m[1]]['text']}*" if plain else _clip(p, m[1]), text)


def prompts(page: str) -> str:
    """Every quote in the body as a prompt to copy. The button is drawn by the script, so without one it isn't there."""
    return re.sub(r"<blockquote>(.*?)</blockquote>", r'<div class="st-prompt"><blockquote>\1</blockquote></div>', page, flags=re.S)


CSS = """<style>
.st-clip { margin: 26px 0; position: relative; }
.st-clip :is(video, img) { display: block; width: 100%; height: auto; border: 2px solid var(--ink); border-radius: 14px; background: #0d1030; }
.st-tall { max-width: 480px; margin-inline: auto; }
.st-clip button { position: absolute; left: 10px; bottom: 10px; min-width: 44px; min-height: 44px; padding: 0 14px; border: 0; border-radius: 999px;
  background: rgba(20, 22, 26, .78); color: #fff; font: inherit; font-size: 14px; font-weight: 600; line-height: 1; cursor: pointer; }
.st-clip button:hover { background: rgba(20, 22, 26, .94); }
.st-clip button:focus-visible { outline: 3px solid #fff; outline-offset: 2px; }
.st-prompt { margin: 18px 0 26px; border: 2px solid var(--ink); border-radius: 14px; background: #fffdf5; box-shadow: 3px 3px 0 var(--ink); }
article .st-prompt blockquote { margin: 0; padding: 6px 18px; border: 0; color: var(--ink); }
.st-prompt button { display: block; margin: 0 18px 14px; min-height: 44px; padding: 0 18px; border: 2px solid var(--ink); border-radius: 999px;
  background: #fff; color: var(--ink); font: inherit; font-size: 15px; font-weight: 650; cursor: pointer; }
.st-prompt button:hover { background: #f1eee2; }
</style>"""

JS = """<script>
document.querySelectorAll('.st-prompt').forEach(box => {  // copy a prompt, its paragraphs kept apart
  const b = document.createElement('button'); b.type = 'button'; b.textContent = 'Copy prompt';
  b.setAttribute('aria-live', 'polite');
  let t; b.addEventListener('click', async () => {
    const words = [...box.querySelectorAll('blockquote p')].map(p => p.textContent.replace(/\\s+/g, ' ').trim()).join('\\n\\n');
    try { await navigator.clipboard.writeText(words); b.textContent = 'Copied'; }
    catch (e) { getSelection().selectAllChildren(box.querySelector('blockquote')); b.textContent = 'Selected. Press Ctrl+C'; }
    clearTimeout(t); t = setTimeout(() => { b.textContent = 'Copy prompt'; }, 2500);
  });
  box.append(b);
});
(() => {  // a clip plays while it's on screen, until the reader pauses it
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const watch = 'IntersectionObserver' in window && new IntersectionObserver(all => all.forEach(x => {
    const v = x.target; v.seen = x.isIntersecting;
    if (v.seen && !v.held) v.play().catch(() => {}); else if (!v.seen) v.pause();
  }), {threshold: .4});
  if (!watch) return;  // the browser's own controls stay
  document.querySelectorAll('.st-clip video').forEach(v => {
    v.controls = false; v.held = calm;
    const b = document.createElement('button'); b.type = 'button';
    const say = () => { b.textContent = v.paused ? 'Play' : 'Pause'; };
    b.addEventListener('click', () => { v.held = !v.paused; v.paused ? v.play().catch(() => {}) : v.pause(); });
    v.addEventListener('play', say); v.addEventListener('pause', say); say();
    v.after(b); watch.observe(v);
  });
})();
</script>"""
