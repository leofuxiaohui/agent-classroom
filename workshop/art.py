"""Art: pieces that aren't about agents, at /art (the owner, 2026-12-19: "a new tab called Art where we can store art
work which is not very agent related"): the Gesture Tree (/art/gesture-tree; the Starlight Tree until 2026-12-20), the Christmas card maker (/art/christmas-card) and Alice's Paper Wonderland
(/art/paper-wonderland), a papercut world to walk that came from the owner's Saylia app with no sign-in (the owner,
2026-12-19), and Jingle Bell Jazz (/art/jingle-bell-jazz), a Christmas music room to play along in (the owner,
2026-12-20: "deploy this music art into prod"). The first three opened under /tools first, and those
addresses redirect here, keeping a shared card's #hash (the owner moved the last two here the same day: "Move them to
Art"). The Pop-up Tree Card that stood beside them came off the site the same day (the owner: "remove this from the
website"); its addresses land on /art. The first Gesture Tree came off on 2026-12-20 (the owner: "remove this art,
because we have starlight tree"); the Starlight Tree kept its six gift pictures (web/tools/tree/) and, the same day, took
its name (the owner: "rename starlight tree to be gesture tree ... because it's more about gesture").

Art sits beside Tools in every bar (seo._bar, web/landing.html): where a pointer can hover, a box under it names
each piece with a small tile and a line, and the phone menu folds them under it, as the free tools are. Unlike the
tools' engraved prints, each piece shows how it really looks (the owner): web/art/art-<key>.webp on its card,
art-<key>-thumb.webp in the menus and art-<key>-og.jpg when its link is shared, all three screenshots of the live
page taken by scripts/uat/art_shots.py.
"""
import functools
import hashlib
import importlib
import html
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

import seo

def _piece(name: str):
    """A piece's module, or None where it isn't here: the public copy of the course leaves the pieces out,
    as each has its own repo (scripts/art_export.py). Any other missing import still fails."""
    try:
        return importlib.import_module(f"workshop.{name}")
    except ModuleNotFoundError as e:
        if e.name != f"workshop.{name}":
            raise
        return None


starlight, holiday_card, paper_wonderland, jingle_bell_jazz = (
    _piece(n) for n in ("starlight", "holiday_card", "paper_wonderland", "jingle_bell_jazz"))

router = APIRouter()
for _piece in (starlight, holiday_card, paper_wonderland, jingle_bell_jazz):
    if _piece:
        router.include_router(_piece.router)
PATH = "/art"
LIVE = "https://agentclassroom.dev"
# Each piece's address: its page here, or on the live site where this copy hasn't got it.
TREE = starlight.PATH if starlight else LIVE + "/art/gesture-tree"
CARD = holiday_card.PATH if holiday_card else LIVE + "/art/christmas-card"
WONDERLAND = paper_wonderland.PATH if paper_wonderland else LIVE + "/art/paper-wonderland"
JAZZ = jingle_bell_jazz.PATH if jingle_bell_jazz else LIVE + "/art/jingle-bell-jazz"
TITLE = "Art: holiday toys, a papercut world and a music room you play in the browser"
DESCRIPTION = ("Free pieces to play with, not about agents: a Christmas tree you can steer with your hand, a "
               "pop-up card you decorate, fold and send, a papercut Wonderland to walk and a jazz room to jam in.")
# One line each, at most two on a phone (the owner, 2026-12-20: "shorten the description"); the piece's own page says
# the rest. None needs a sign-in, so no card says so (one did, which hinted the others did).
# (path, name, what it is, its open button, its key, the menu's short line). The key names its pictures, web/art/art-<key>*.
PIECES = [(TREE, "Gesture Tree", "Scatter a starry tree with your hand or a tap, and open six gifts.", "Create a tree",
           "starlight", "Scatter a tree into stars"),
          (CARD, "Christmas card maker", "Decorate a pop-up card, hide a note in each gift and send it.", "Design a card",
           "card", "Notes in gifts, a card that opens"),
          (WONDERLAND, "Alice's Paper Wonderland", "Walk Alice through a papercut world and open 25 doors.", "Enter Wonderland",
           "wonderland", "Walk a papercut Wonderland"),
          (JAZZ, "Jingle Bell Jazz", "Jam along to a swing Jingle Bells on guitar, piano and drums.", "Start jamming",
           "jazz", "Jam in a Christmas music room")]
# Each piece's own public repo (scripts/art_export.py), by its key: the card's View code button opens it, for anyone who
# wants to see how it's made (the owner, 2026-12-20: "put github link to the art page instead of inside of the art").
CODE = {"starlight": "gesture-tree", "card": "christmas-card-maker", "wonderland": "paper-wonderland",
        "jazz": "jingle-bell-jazz"}  # the owner, 2026-12-20: "Make the repo"
# The owner's article on how a piece was made, with the prompts to build one, by its key: its post on the blog, and the
# same article on X, where a reader can reply. The words open the post and the X logo the article, before the GitHub mark
# (the owner, 2026-12-23: "how i made first, and then show X and Github logo"; 2026-12-25: words to the blog, logo to X).
STORY = {"starlight": ("/blog/interactive-christmas-tree-with-ai", f"{seo.X_URL}/status/2135638243341431217")}
# What each piece does, in motion (the owner, 2026-12-20: "Clips that play", not a carousel of stills): three clips
# per card, recorded from the live piece by scripts/uat/art_demos.py (Jingle Bell Jazz's by scripts/uat/jazz_clips.py)
# into web/art/clips/<repo>-<clip>.webp (an animated WebP, a frame every 120 ms) with a still of its first frame beside
# it (.jpg). A card plays them in turn while you point at it, or on a phone while it's on screen, and its labels jump to
# one (web/art-clips.js). By key: (clip, label).
CLIPS = {"starlight": [("looks", "Colors"), ("gifts", "Gifts"), ("sky", "Snow")],
         "card": [("design", "Design"), ("decorate", "Decorate"), ("message", "Write")],
         "wonderland": [("lands", "Five lands"), ("door", "Doors"), ("map", "Map")],
         "jazz": [("play", "Play"), ("views", "Views"), ("presents", "Presents")]}
CLIP_DIR = seo.ROOT / "web" / "art" / "clips"


@functools.cache
def _clip(file: Path, mtime: int) -> tuple[str, int]:
    """A clip's version stamp and how long it plays (ms): its frames' own times, added up. Counting frames falls short,
    since a still moment is saved as one long frame (a Tools clip of 8.4 s has 17)."""
    data = file.read_bytes()
    ms, at = 0, 12  # a WebP is RIFF chunks after a 12-byte head: a name, a size, then the data padded to an even length
    while at + 8 <= len(data):
        size = int.from_bytes(data[at + 4:at + 8], "little")
        if data[at:at + 4] == b"ANMF":
            ms += int.from_bytes(data[at + 20:at + 23], "little")  # after its x, y, width and height, 3 bytes each
        at += 8 + size + size % 2
    return hashlib.sha256(data).hexdigest()[:10], ms


def clips(key: str, name: str) -> str:
    """A card's clip layer (over its picture, never in the way of a click) and the labels that pick a clip. Empty where
    the clips aren't here."""
    return clip_layer(CLIP_DIR, [(f"{CODE[key]}-{clip}", label) for clip, label in CLIPS.get(key, [])], name)


def clip_layer(folder: Path, files: list[tuple[str, str]], name: str) -> str:
    """The layer and labels for (file, label) clips in a folder under web/art. The Tools page's cards use it too
    (workshop/free_tools.py CLIPS)."""
    tabs = []
    for stem, label in files:
        f = folder / f"{stem}.webp"
        if not f.is_file() or not (folder / f"{stem}.jpg").is_file():
            continue
        v, ms = _clip(f, f.stat().st_mtime_ns)
        url = f"/static/art/{folder.name}/{stem}"
        tabs.append(f'<button type="button" aria-pressed="false" data-clip="{url}.webp?v={v}" '
                    f'data-still="{url}.jpg?v={v}" data-ms="{ms}">{html.escape(label)}</button>')
    if not tabs:
        return ""
    return ('<span class="ac-clip" aria-hidden="true" hidden><img class="ac-bg" alt=""><img class="ac-fg" alt=""></span>'
            f'<div class="ac-tabs" role="group" aria-label="See {html.escape(name)} in motion">{"".join(tabs)}</div>')


# Where each piece lived before (2026-12-19): a 301 to its new address. A browser keeps the #hash a shared card is in.
OLD = {"/tools/starlight-tree": TREE,
       # the Gesture Tree was the Starlight Tree until 2026-12-20; a shared tree's #hash rides along
       "/art/starlight-tree": TREE,
       "/tools/christmas-card": CARD,
       # the Pop-up Tree Card, taken off the site (2026-12-19): both its addresses land on Art
       "/tools/popup-card": PATH, "/art/popup-card": PATH,
       # the first Gesture Tree's old /tools address (it came off the site on 2026-12-20)
       "/tools/gesture-tree": TREE}


def thumb(key: str) -> str:
    """A piece's square tile for the menus (96 px, shown at 32 or 36)."""
    return seo.stamp_art(f"/static/art/art-{key}-thumb.webp")


def og(key: str, base: str, alt: str) -> str:
    """og:image and twitter:image for a piece's page: a screenshot of it (1200 x 630)."""
    src = base + seo.stamp_art(f"/static/art/art-{key}-og.jpg")
    return (f'<meta property="og:image" content="{src}"><meta property="og:image:width" content="1200">'
            f'<meta property="og:image:height" content="630"><meta property="og:image:alt" content="{html.escape(alt)}">'
            f'<meta name="twitter:image" content="{src}">')


def track(piece: str) -> str:
    """The <head> tag that counts what people do in a piece (web/tools/art-track.js, for scripts/art_report.py). It
    sends through web/telemetry.js, so on a laptop, for the owner or for a crawler it loads but sends nothing."""
    stamp = hashlib.sha256((seo.ROOT / "web" / "tools" / "art-track.js").read_bytes()).hexdigest()[:10]
    return f'<script src="/static/tools/art-track.js?v={stamp}" data-piece="{html.escape(piece)}"></script>'


def _card(path: str, name: str, desc: str, go: str, key: str, _line: str) -> str:
    small, big = (seo.stamp_art(f"/static/art/art-{key}{w}.webp") for w in ("-600", ""))
    pic = (f'<img class="bl-pic" alt="" src="{small}" srcset="{small} 600w, {big} 1200w" '
           'sizes="(max-width: 700px) calc(100vw - 32px), 520px" width="600" height="450" decoding="async">')
    # Each piece's tile carries its name as an id, so a piece's ‹ Art lands back on it (/art#christmas-card), under
    # the site bar, not at the top of the page (the owner, 2026-12-20).
    slug = path.rsplit("/", 1)[1]
    # just the GitHub mark, in the card's lower right corner (the owner, 2026-12-20: "just shorten to be github logo. no
    # need for view code"); its name stays for screen readers, and a pointer's tip says it
    code = (f'<a class="bl-code" href="{seo.GITHUB_ME}/{CODE[key]}" rel="noopener" aria-label="View the code of '
            f'{html.escape(name)} on GitHub" title="View the code on GitHub">{seo.GH_MARK}</a>')
    story = (f'<a class="bl-story" href="{STORY[key][0]}" aria-label="How I made it: the {html.escape(name)}">How I made it</a>'
             f'<a class="bl-onx" href="{STORY[key][1]}" rel="noopener" aria-label="How I made the {html.escape(name)}, on X" '
             f'title="Read it on X">{seo.X_MARK}</a>') if key in STORY else ""
    return (f'<li id="{slug}" style="scroll-margin-top:84px"><a href="{path}">{pic}<span><b>{html.escape(name)}</b><span class="bl-stat">{html.escape(desc)}</span></span></a>'
            f'{clips(key, name)}<p class="bl-open"><a class="bl-btn" href="{path}">{html.escape(go)} <span aria-hidden="true">→</span></a>{story}{code}</p></li>')


def render(base: str) -> str:
    url = f"{base}{PATH}"
    ld = seo._ld(
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Art", "url": url, "description": DESCRIPTION,
         "publisher": seo.publisher(base), "mainEntity": {"@type": "ItemList", "itemListElement": [
             {"@type": "ListItem", "position": n, "url": path if "://" in path else f"{base}{path}", "name": name}
             for n, (path, name, *_) in enumerate(PIECES, 1)]}},
        seo._crumbs(base, ("Home", "/"), ("Art", PATH)))
    head = seo._head(f"{TITLE} | {seo.SITE_NAME}", DESCRIPTION, url, extra="",
                     image=og("starlight", base, "A Christmas tree of lights standing in a glowing galaxy, under the Milky Way"), ld=ld)
    cards = "".join(_card(*p) for p in PIECES)
    return (head + f"""<body>{seo._bar("art")}<main class="bl-wrap bl-tools bl-art">
<nav class="bl-crumb" aria-label="Breadcrumb"><a href="/">Home</a> › Art</nav>
<h1>Art</h1>
<ul class="bl-list bl-grid">{cards}</ul></main>{seo.FOOT}{player()}</body></html>""")


def player() -> str:
    """web/art-clips.js, stamped so a changed player is fetched again."""
    stamp = hashlib.sha256((seo.ROOT / "web" / "art-clips.js").read_bytes()).hexdigest()[:10]
    return f'<script src="/static/art-clips.js?v={stamp}" defer></script>'



@router.get(PATH, response_class=HTMLResponse)
def page(request: Request):
    return HTMLResponse(render(seo.base_url(request)))


@router.get("/tools/gesture-tree")
@router.get("/art/starlight-tree")
@router.get("/tools/popup-card")
@router.get("/art/popup-card")
@router.get("/tools/starlight-tree")
@router.get("/tools/christmas-card")
def moved(request: Request):
    return RedirectResponse(OLD[request.url.path], status_code=301)


if not starlight:  # the public copy of the course: a piece's own address opens it on the live site
    @router.get("/art/{piece}")
    def elsewhere(piece: str):
        return RedirectResponse(f"{LIVE}/art/{piece}", status_code=307)
