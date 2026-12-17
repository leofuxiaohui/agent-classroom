"""The Dark look's colors for the hard-coded ones (web/skins.css sets the rest through variables).

style.css and the pages' own <style> blocks name about 1,600 colors by hand: a white card, a pale yellow chip, a
dark gray label. Writing a dark twin for each by hand would drift the day someone adds a rule, so this file makes
them: for every rule that names a color it writes the same selector again, under <html data-skin="dark">, with the
color turned for a dark page. server.py serves the one for style.css at /skin/dark.css (loaded after style.css and
before skins.css, so a hand-written Dark rule in skins.css still wins) and adds the one for a page's own styles right
after them (dark_page). Nothing here applies to the store's page or the landing page: every selector is scoped to
a workshop page, and only the store's sidebar.

How a color turns, by what it paints:
- a background: a pale one (white, a pastel) becomes a dark surface, keeping its hue; a strong one (the teal,
  the yellow) stays, and so do the words on it in the same rule.
- words: anything under 4.5:1 on the dark card is lifted, keeping its hue, until it reads.
- a line: pale lines become a quiet dark line; a black outline becomes a gray one.
- a shadow: pale shadows go dark; black ones stay.
Penny's picture never changes, and the round frames behind the faces stay light (skins.css), so the drawings read.
"""
from __future__ import annotations

import colorsys
import functools
import re
from html import unescape

SCOPE = ':where([data-skin="dark"] :is(body:not(.site), body.site .side))'
SHEET = (30, 34, 40)  # --sheet in the Dark look: the card every color is checked against
TINT = .045  # the brightest a turned pastel may be (relative luminance), so words of any color read on any tint
UNDER = (61, 61, 61)  # a gray that bright: words with no background of their own are checked against it

_HEX = r"#[0-9a-fA-F]{3,8}(?![0-9a-zA-Z])"
_FUNC = r"(?:rgba?|hsla?)\([^()]*\)"
COLOR = re.compile(rf"{_HEX}|{_FUNC}|(?<![-\w])(?:white|black)(?![-\w])")
# Classes a workshop page's <body> carries (server.py's body_class, and the ones web/*.js toggle): a rule that starts
# on one of them, like `.crm .ok`, is matched on the body itself too (a test keeps the list in step with server.py).
BODY = {"agent", "cert", "crm", "desk", "fbp", "gloss", "learn", "monitor", "owp", "review", "traces", "units", "you",
        "kai-open", "as-bot", "pp-bar-on", "stale"}
# Rules about a face's frame or Penny's button keep their colors: the drawings sit on a light circle in every look.
# So do the certificate's paper and what's on it (web/certificate.html): it's a sheet of paper in both looks, the
# same one that prints and saves as an image, and that page gives it the light ink back in Dark. (The skill chips
# went dark on the cream paper, 2.37 to 1, until chips joined the list: UAT row 696.)
KEEP = re.compile(r"\.face\b|kai-face|cl-launch|penny"
                  r"|\.ct-(?:paper|kick|level|t|name|list|foot3?|seal|sign|ghost|veil|ring|arc|lock|stamps|st|togo|skills|course|chips)\b", re.I)


# ---- colors ----------------------------------------------------------------------------------------------------

def parse(tok: str):
    """A CSS color as (r, g, b, a), r g b from 0 to 255; None for one it can't read."""
    t = tok.strip().lower()
    if t == "white":
        return (255, 255, 255, 1.0)
    if t == "black":
        return (0, 0, 0, 1.0)
    if t.startswith("#"):
        h = t[1:]
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) not in (6, 8):
            return None
        a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)
    m = re.match(r"(rgba?|hsla?)\((.*)\)$", t)
    if not m:
        return None
    parts = [p for p in re.split(r"[\s,/]+", m.group(2).strip()) if p]
    if len(parts) < 3 or any("var" in p or "calc" in p for p in parts):
        return None
    def num(p, scale):
        return float(p[:-1]) / 100 * scale if p.endswith("%") else float(p.rstrip("deg"))
    try:
        a = num(parts[3], 1) if len(parts) > 3 else 1.0
        if m.group(1).startswith("rgb"):
            return (num(parts[0], 255), num(parts[1], 255), num(parts[2], 255), a)
        h, s, l = num(parts[0], 1) / 360, num(parts[1], 1), num(parts[2], 1)
        s, l = (s / 100 if s > 1 else s), (l / 100 if l > 1 else l)
        r, g, b = colorsys.hls_to_rgb(h % 1, l, s)
        return (r * 255, g * 255, b * 255, a)
    except ValueError:
        return None


def fmt(c) -> str:
    r, g, b = (round(min(255, max(0, v))) for v in c[:3])
    a = c[3]
    return f"#{r:02x}{g:02x}{b:02x}" if a >= 1 else f"rgba({r},{g},{b},{round(a, 3):g})"


def lum(c) -> float:
    ch = [v / 255 for v in c[:3]]
    ch = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in ch]
    return .2126 * ch[0] + .7152 * ch[1] + .0722 * ch[2]


def contrast(a, b) -> float:
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


def hls(c):
    return colorsys.rgb_to_hls(*(v / 255 for v in c[:3]))


def from_hls(h, l, s, a=1.0):
    r, g, b = colorsys.hls_to_rgb(h, max(0, min(1, l)), max(0, min(1, s)))
    return (r * 255, g * 255, b * 255, a)


def pale(c) -> bool:
    _, l, s = hls(c)
    return l >= .78 or (s < .15 and lum(c) > .45)


def blend(c, under=SHEET):
    a = c[3]
    return tuple(c[i] * a + under[i] * (1 - a) for i in range(3)) + (1.0,)


# ---- what each color turns into --------------------------------------------------------------------------------

def surface(c):
    """A background. Pale turns dark: white becomes the card, a pale gray a step lighter (it sat on white), a pastel
    a dark tint of its own hue. A strong color or one that's already dark stays."""
    if c[3] < 1:
        if max(c[:3]) < 60 and c[3] < .3:  # a faint black wash (a hover, a stripe) becomes a faint white one
            return (255, 255, 255, round(min(c[3] * 1.3, .3), 3))
        if min(c[:3]) > 200 and c[3] >= .5:  # a mostly white panel becomes a card as see-through (a fainter white is a track on a fill)
            return SHEET + (c[3],)
        return c
    if not pale(c):
        return c
    h, l, s = hls(c)
    if s < .15:
        return from_hls(215 / 360, .137 + (1 - l) * .9 if l < .995 else .137, .14)
    out = from_hls(h, min(.16 + (1 - l) * .55, .28), min(s, .5))
    while lum(out) > TINT:  # a yellow is brighter than a blue at the same lightness: darken it until it's as dim
        h2, l2, s2 = hls(out)
        out = from_hls(h2, l2 - .01, s2)
    return out


def line(c):
    """A border or an outline. Pale lines become a quiet dark line (a pastel keeps its hue); a black outline grays."""
    if c[3] < 1:
        if max(c[:3]) < 60:  # a see-through black line becomes a see-through white one
            return (255, 255, 255, round(min(max(c[3], .08) * 1.2, .35), 3))
        return c
    h, l, s = hls(c)
    if pale(c):
        return from_hls(215 / 360, .245, .12) if s < .15 else from_hls(h, .3, min(s, .45))
    if lum(c) < .03 and s < .25:
        return (74, 81, 92, 1.0)
    return c


def ink(c, need=4.5, under=SHEET):
    """Words (or a drawn mark, need 3): lift the color, keeping its hue, until it reads on the dark card (or on the
    rule's own background, once that has turned dark)."""
    if c[3] < 1 and lum(c[:3] + (1,)) < .2:  # see-through dark words become see-through light ones
        return (255, 255, 255, max(c[3], .72))
    if contrast(blend(c, under), under) >= need:
        return c
    h, l, s = hls(c)
    for step in range(60):
        l2 = l + (1 - l) * step / 59
        out = from_hls(h, l2, s * (1 - .35 * step / 59), c[3])
        out = tuple(round(v) for v in out[:3]) + (out[3],)  # judged as it will be written, in whole numbers
        if contrast(blend(out, under), under) >= need:
            return out
    return (233, 231, 226, c[3])


def shadow(c):
    if c[3] < 1 or not pale(c):
        return c
    return surface(c)


def _var_role(name: str):
    n = name.lower()
    if re.search(r"ink|text|fg|font|label|title|num", n):
        return "text"
    if re.search(r"line|edge|border|rule|ring|stroke", n):
        return "line"
    if re.search(r"sd|shadow|lip", n):
        return "shadow"
    return "bg"


def role(prop: str):
    p = prop.lower()
    if p.startswith("--"):
        return _var_role(p)
    if p in ("color", "-webkit-text-fill-color", "caret-color"):
        return "text"
    if p.startswith("background"):
        return "bg"
    if p.startswith(("border", "outline", "column-rule", "text-decoration")) or p == "stroke":
        return "line"
    if p in ("box-shadow", "text-shadow", "filter"):
        return "shadow"
    if p == "fill":
        return "fill"
    return None


def turn(value: str, kind: str, under=SHEET) -> str:
    """The value with each color turned for the Dark look; colors inside url() stay as they are."""
    if "url(" in value:
        return value
    def one(m):
        c = parse(m.group(0))
        if c is None:
            return m.group(0)
        if kind == "bg":
            out = surface(c)
        elif kind == "line":
            out = line(c)
        elif kind == "shadow":
            out = shadow(c)
        elif kind == "fill":  # an SVG shape: pale is a surface, dark is a mark that has to show; a see-through
            # dark fill is a shade over the page (the tour's dim), which stays dark
            out = surface(c) if pale(c) else c if c[3] < .6 else ink(c, 3, under)
        else:
            out = ink(c, 4.5, under)
        return m.group(0) if out == c else fmt(out)
    return COLOR.sub(one, value)


# ---- CSS in, Dark CSS out --------------------------------------------------------------------------------------

def _split(text: str, sep: str):
    """Split on sep outside brackets and quotes."""
    out, depth, quote, buf = [], 0, "", []
    for ch in text:
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "\"'":
            quote = ch
        elif ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        elif ch == sep and depth == 0:
            out.append("".join(buf))
            buf = []
            continue
        buf.append(ch)
    out.append("".join(buf))
    return out


def _blocks(css: str):
    """Top-level (prelude, inside) pairs of a CSS text, comments removed."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    i, n, out = 0, len(css), []
    while i < n:
        j = css.find("{", i)
        if j < 0:
            break
        depth, k, quote = 1, j + 1, ""
        while k < n and depth:
            ch = css[k]
            if quote:
                quote = "" if ch == quote else quote
            elif ch in "\"'":
                quote = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            k += 1
        prelude = css[i:j].strip()
        if ";" in prelude:  # an @import or a stray declaration before the rule
            prelude = prelude.rsplit(";", 1)[1].strip()
        out.append((prelude, css[j + 1:k - 1]))
        i = k
    return out


def scope(selectors: str) -> str:
    """Each selector again, under the Dark look on a workshop page; selectors on html or :root are dropped."""
    out = []
    for sel in _split(selectors, ","):
        s = " ".join(sel.split())
        if not s or s.startswith((":root", "html")) or KEEP.search(s):
            continue
        if s.startswith(":where([data-skin"):  # a skins.css rule: every look's own, or one look's
            if s.startswith(":where([data-skin])"):
                out.append(':where([data-skin="dark"])' + s[len(":where([data-skin])"):])
            continue
        m = re.match(r"body((?:[.#:\[][^\s>+~]*)?)(.*)$", s)
        if m:
            if ".site" in m.group(1):
                continue
            out.append(f':where([data-skin="dark"]) body{m.group(1)}:where(:not(.site)){m.group(2)}')
        else:
            out.append(f"{SCOPE} {s}")
            first = re.match(r"\.([\w-]+)((?:[.:\[][^\s>+~]*)?)(\s*[>+~]\s*\S.*|\s+\S.*)$", s)
            if first and first.group(1) in BODY and "::" not in first.group(2):  # `.crm .ok`: the <body> is the .crm
                out.append(f':where([data-skin="dark"]) body.{first.group(1)}{first.group(2)}:where(:not(.site)){first.group(3)}')
    return ", ".join(out)


# Words in the brand teal or the red and green of a verdict: the light look's shade is too dark on a dark page, so
# the Dark look gives words their own lighter shade (skins.css sets these). A fill in the same color stays.
TEXT_VAR = {"--brand": "--brand-text", "--brand-deep": "--brand-text", "--bad": "--bad-text", "--ok": "--ok-text"}
# Backgrounds that stay bright in the Dark look, so the words a rule puts on them keep their color.
STRONG_VAR = re.compile(r"var\(--(?:sun|brand|brand-hi|pop|accent|violet)(?![\w-])")


def _rule(prelude: str, body: str) -> str:
    decls = [d.strip() for d in _split(body, ";") if ":" in d]
    pairs = []
    for d in decls:
        prop, _, val = d.partition(":")
        pairs.append((prop.strip(), val.strip()))
    # A strong background (the teal, the yellow) stays, so the words this rule puts on it stay too.
    strong_bg = any(role(p) == "bg" and not p.startswith("--") and (
                        STRONG_VAR.match(v) or COLOR.search(v) and turn(v, "bg") == v
                        and any((c := parse(t)) and c[3] >= 1 and not pale(c) for t in COLOR.findall(v)))
                    for p, v in pairs)
    under = UNDER  # words with no background of their own may sit on the card or on any tint
    for p, v in pairs:  # words are checked against the rule's own background, once that has turned dark
        if role(p) == "bg" and not p.startswith("--") and "url(" not in v:
            solid = [c for t in COLOR.findall(turn(v, "bg")) if (c := parse(t)) and c[3] >= 1]
            if solid:
                under = tuple(solid[0][:3])
    out = []
    for prop, val in pairs:
        kind = role(prop)
        if kind == "text" and not strong_bg and not prop.startswith("--"):
            m = re.fullmatch(r"var\((--[\w-]+)(?:,[^)]*)?\)(\s*!important)?", val)
            if m and m.group(1) in TEXT_VAR:
                out.append(f"{prop}: var({TEXT_VAR[m.group(1)]}){m.group(2) or ''}")
                continue
        if not kind or not COLOR.search(val) or (kind == "text" and strong_bg):
            continue
        new = turn(val, kind, under)
        if new != val:
            out.append(f"{prop}: {new}")
    if not out:
        return ""
    sel = scope(prelude)
    return f"{sel} {{ {'; '.join(out)}; }}" if sel else ""


def dark_css(css: str) -> str:
    """The Dark look's rules for a stylesheet: only the declarations that name a color, each color turned."""
    out = []
    for prelude, inside in _blocks(css):
        if prelude.startswith("@"):
            at = prelude.split()[0].lower()
            if at in ("@media", "@supports", "@container", "@layer"):
                inner = dark_css(inside)
                if inner:
                    out.append(f"{prelude} {{\n{inner}\n}}")
            continue  # @keyframes, @font-face, @view-transition: leave them
        r = _rule(prelude, inside)
        if r:
            out.append(r)
    return "\n".join(out)


@functools.lru_cache(maxsize=256)
def dark_block(css: str) -> str:
    return dark_css(css)


_STYLE = re.compile(r"(<style\b[^>]*>)(.*?)(</style>)", re.S | re.I)
_ATTR = re.compile(r'\b(fill|stroke)="([^"]+)"')
_INLINE = re.compile(r'\bstyle="([^"]*)"')


@functools.lru_cache(maxsize=256)
def dark_page(body: str) -> str:
    """A page's body with the Dark rules for its own styles: one after each <style> block, and one at the end for its
    SVG fill and stroke attributes and its inline style="" attributes (both matched by their exact text)."""
    def after(m):
        extra = dark_block(m.group(2))
        return m.group(0) + (f'<style data-dark>{extra}</style>' if extra else "")
    body = _STYLE.sub(after, body)
    rules = []
    for attr, val in sorted(set(_ATTR.findall(body))):
        if COLOR.fullmatch(val.strip()):
            new = turn(val, "fill" if attr == "fill" else "line")
            if attr == "stroke" and new == val:  # a dark stroke (an arrow, an outline) has to show on the dark card
                new = turn(val, "fill")
            if new != val:
                rules.append(f'{SCOPE} [{attr}="{val}"] {{ {attr}: {new}; }}')
    for val in sorted(set(_INLINE.findall(body))):
        if "${" in val or not COLOR.search(val):
            continue
        r = _rule("X", val)
        if r:
            decls = r[r.index("{") + 1:r.rindex("}")].strip().rstrip(";")
            important = "; ".join(d + " !important" for d in decls.split("; ") if d)
            rules.append(f'{SCOPE} [style="{unescape(val).replace(chr(92), chr(92) * 2).replace(chr(34), chr(92) + chr(34))}"] {{ {important}; }}')
    if rules:
        body += f'<style data-dark>{chr(10).join(rules)}</style>'
    return body


MARK = "/* ---- Dark:"


def skins(css: str) -> str:
    """skins.css with the Dark look's turn of every look's own rules (":where([data-skin]) ...") put in just before
    its hand-written Dark section, which comes after them and so has the last word."""
    at = css.index(MARK)
    made = dark_css(css[:at])
    return f"{css[:at]}/* ---- made by workshop/dark.py: every look's rules, their colors turned for Dark ---- */\n{made}\n\n{css[at:]}"
