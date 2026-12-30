"""Draws the workshop art: the cast's avatars and every badge, as small original SVGs in web/art/.

    uv run python scripts/make_art.py

The files are committed, so you only need this if you change the cast or the badges in workshop/story.py.
The four customers use the brush ink portraits in web/art/<name>.svg. We copy them to the
paper filenames for Light and Dark so they match the unthemed tools and video slides.
Penny uses separate artwork. web/art/penny.svg holds her yellow puppet portrait and web/art/penny/ holds
her poses for the chat header (web/widget.js).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from workshop import story, tool_quiz  # noqa: E402

OUT = ROOT / "web" / "art"

# ---------- icons: 24x24, drawn with a white stroke ----------

ICONS = {
    "bubble": '<path d="M4 5h16v10H10l-5 4v-4H4z"/><path d="M8 9.5h8M8 12h5"/>',
    "loop": '<path d="M19.5 12a7.5 7.5 0 1 1-2.6-5.7"/><path d="M19.5 3.5v4.5H15"/>',
    "page": '<path d="M6 3h8.5L18 6.5V21H6z"/><path d="M9 10h6M9 13.5h6M9 17h4"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/><path d="M12 15v2"/>',
    "toggle": '<rect x="2.5" y="7.5" width="19" height="9" rx="4.5"/><circle cx="7.5" cy="12" r="2.4"/>',
    "eye": '<path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="2.8"/>',
    "wrench": '<path d="M14.7 3.6a5 5 0 0 0-4.9 6.6L3.5 16.5 6 19l6.3-6.3a5 5 0 0 0 6.6-4.9l-3 3-2.6-.6-.6-2.6z"/>',
    "headset": '<path d="M4 14.5V12a8 8 0 0 1 16 0v2.5"/><rect x="3" y="14" width="4" height="6" rx="1.5"/>'
               '<rect x="17" y="14" width="4" height="6" rx="1.5"/><path d="M19 20c0 1.5-2 2-5 2"/>',
    "compass": '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
    "rocket": '<path d="M12 2.5c3.2 2.2 5 6 5 10.5l-1.8 3.5H8.8L7 13c0-4.5 1.8-8.3 5-10.5z"/><circle cx="12" cy="9.5" r="1.8"/>'
              '<path d="M9.5 16.5 8 21M14.5 16.5 16 21M12 17v4"/>',
    "no-echo": '<path d="M4 12.5a6.5 6.5 0 0 1 11-4.7"/><path d="M15.5 3.8v4.4h-4.4"/><path d="M4.5 19.5 19.5 4.5"/>'
               '<path d="M20 11.5a6.5 6.5 0 0 1-8.5 6.2"/>',
    "quote": '<path d="M5.5 17.5c0-4.5 1.3-8 4.5-10"/><circle cx="7.5" cy="15.5" r="2.4"/>'
             '<path d="M13.5 17.5c0-4.5 1.3-8 4.5-10"/><circle cx="15.5" cy="15.5" r="2.4"/>',
    "hash": '<path d="M10 4 8 20M16 4l-2 16M4.5 9h15M4 15h15"/>',
    "tag": '<path d="M3 12V3.5h8.5L21 13l-8 8z"/><circle cx="7.6" cy="8" r="1.6"/>',
    "flag": '<path d="M5 21V3.5M5 4h12.5l-2.5 4.5 2.5 4.5H5"/>',
    "question": '<path d="M8.8 9a3.3 3.3 0 1 1 4.6 3c-1 .5-1.4 1.1-1.4 2.4"/><path d="M12 18.6v.2"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 6.8V12l3.4 2.2"/>',
    "branch": '<path d="M6 3v10.5a5 5 0 0 0 5 5h8"/><path d="M6 8.5h7a5 5 0 0 1 5 5V15"/><path d="M16 16l3 2.5-3 2.5"/>',
    "coin": '<circle cx="12" cy="12" r="9"/><path d="M15 8.8c-.5-.9-1.6-1.5-3-1.5-1.7 0-3 .9-3 2.3 0 3 6 1.6 6 4.6 0 1.4-1.3 2.3-3 2.3-1.4 0-2.6-.6-3.1-1.6M12 5.5v13"/>',
    "knot": '<path d="M3 8c3-3 5 3 9 0s6-3 9 0"/><path d="M3 16c3 3 5-3 9 0s6 3 9 0"/><path d="M8 4.5c-2 5 2 10 0 15M16 4.5c2 5-2 10 0 15"/>',
    "flame": '<path d="M12 2.8c.8 3.8 6 6 6 11.2a6 6 0 0 1-12 0c0-2.8 1.5-4.2 2-6.6 1.8 1.2 2.6 2.9 2.8 4.6 1.3-2.4 1.6-5.6 1.2-9.2z"/>',
    # Units 1, 4, 8 and 10's badges (story.py DAYS 10 to 13): a prompt you wrote, an order, a trace's rows, a case
    "pencil": '<path d="M4 20l1.2-4.6L15.6 5a2.1 2.1 0 0 1 3 3L8.2 18.8z"/><path d="M13.6 7l3 3"/>',
    "box": '<path d="M3.5 7.5 12 3l8.5 4.5v9L12 21l-8.5-4.5z"/><path d="M3.5 7.5 12 12l8.5-4.5M12 12v9"/>',
    "steps": '<path d="M9.5 6H20M9.5 12H20M9.5 18H20"/><circle cx="5" cy="6" r="1.4"/><circle cx="5" cy="12" r="1.4"/><circle cx="5" cy="18" r="1.4"/>',
    # The free tools' quizzes
    "search": '<circle cx="11" cy="11" r="7"/><path d="M16 16l5 5"/>', "spans": '<path d="M3 6h9M8 12h10M13 18h8"/>',
    "shieldx": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9.5 9.5l5 5M14.5 9.5l-5 5"/>', "cutoff": '<path d="M3 12h18M8 7v10M16 7v10"/>',
    "chart": '<path d="M3 20h18M4 15l5-5 4 3 7-8"/>',
    "clipboard": '<rect x="5" y="4.5" width="14" height="17" rx="2"/><path d="M9 4.5V3h6v1.5"/><path d="M8.5 11.5l2 2 4-4M8.5 17h7"/>',
}

BADGE_ICON = {
    "mission-0": "bubble", "mission-1": "loop", "mission-2": "page", "mission-3": "lock", "mission-4": "toggle",
    "mission-5": "eye", "mission-6": "wrench", "mission-7": "headset", "mission-8": "compass", "mission-9": "rocket",
    "mission-10": "pencil", "mission-11": "box", "mission-12": "steps", "mission-13": "clipboard",
    "challenge-1": "no-echo", "challenge-2": "quote", "challenge-3": "hash", "challenge-4": "tag",
    "challenge-5": "flag", "challenge-6": "question", "challenge-7": "clock", "challenge-8": "branch",
    "boss-boss-the-haggler": "coin", "boss-boss-the-tangle": "knot", "boss-boss-the-slow-burn": "flame",
}

# ---------- badges: 120x120. Missions are round, challenges are hexagons, bosses are shields, tools are squares ----------

KIND = {
    "mission": {"dark": "#0b5e57", "main": "#14a394", "light": "#5eead4"},
    "challenge": {"dark": "#9a4a06", "main": "#f0a020", "light": "#fde68a"},
    "tool": {"dark": "#3b2a7a", "main": "#7657d6", "light": "#cbbcff"},
    "boss": {"dark": "#4c1d95", "main": "#7c3aed", "light": "#c4b5fd"},
}


def _shape(kind: str, inset: float) -> str:
    c, r = 60, 56 - inset
    if kind == "mission":
        return f'<circle cx="{c}" cy="{c}" r="{r}"/>'
    if kind == "tool":
        return f'<rect x="{4 + inset}" y="{4 + inset}" width="{112 - 2 * inset}" height="{112 - 2 * inset}" rx="{30 - inset}"/>'
    if kind == "challenge":
        import math
        pts = " ".join(f"{c + r * math.cos(math.radians(a)):.1f},{c + r * math.sin(math.radians(a)):.1f}"
                       for a in range(-90, 270, 60))
        return f'<polygon points="{pts}" stroke-linejoin="round"/>'
    top, bot, side = 6 + inset, 116 - inset, 10 + inset
    return (f'<path d="M60 {top} L{120 - side} {top + 14} V58 C{120 - side} 86 84 {bot - 12} 60 {bot} '
            f'C36 {bot - 12} {side} 86 {side} 58 V{top + 14} Z" stroke-linejoin="round"/>')


def badge(key: str, kind: str, name: str, icon: str = "") -> str:
    k = KIND[kind]
    icon = ICONS[icon or BADGE_ICON[key]]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" role="img" aria-label="{name} badge">
<g fill="{k['dark']}">{_shape(kind, 0)}</g>
<g fill="{k['main']}">{_shape(kind, 7)}</g>
<g fill="none" stroke="{k['light']}" stroke-width="2" opacity=".55">{_shape(kind, 12)}</g>
<g transform="translate(32 32) scale(2.333)" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{icon}</g>
</svg>
"""


# ---------- avatars: 96x96 portraits ----------

def person(bg: str, skin: str, shirt: str, hair: str, hair_color: str, extra: str = "", mouth: str = "smile") -> str:
    mouths = {"smile": '<path d="M42 54q6 5 12 0"/>', "grin": '<path d="M41 53q7 7 14 0z" fill="#7a2e2e"/>',
              "flat": '<path d="M43 55h10"/>', "smirk": '<path d="M42 55q7 2 12-3"/>'}
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" role="img">
<defs><clipPath id="c"><circle cx="48" cy="48" r="48"/></clipPath></defs>
<g clip-path="url(#c)">
<rect width="96" height="96" fill="{bg}"/>
<path d="M12 98c2-19 17-28 36-28s34 9 36 28z" fill="{shirt}"/>
<rect x="42" y="56" width="12" height="16" rx="5" fill="{skin}"/>
<path d="M42 68q6 5 12 0v4H42z" fill="#000" opacity=".12"/>
<ellipse cx="48" cy="44" rx="17" ry="19" fill="{skin}"/>
<g fill="{hair_color}">{hair}</g>
<g fill="#1f2937"><circle cx="41.5" cy="45" r="2.1"/><circle cx="54.5" cy="45" r="2.1"/></g>
<g fill="none" stroke="#7a2e2e" stroke-width="2" stroke-linecap="round">{mouths[mouth]}</g>
<g fill="#f472b6" opacity=".25"><circle cx="37" cy="51" r="3"/><circle cx="59" cy="51" r="3"/></g>
{extra}
</g></svg>
"""


HAIR = {
    "bun": '<path d="M30 44c-1-15 7-23 18-23s19 8 18 23c-3-8-9-12-18-12s-15 4-18 12z"/><circle cx="48" cy="20" r="7.5"/>',
    "short": '<path d="M30.5 42c-.5-14 7-21 17.5-21s18 7 17.5 21c-2-6-6-9-9-9.5-3 2-8 3-14 2-6 1-10 3-12 7.5z"/>',
    "long": '<path d="M27 72c-6-30 1-51 21-51s27 21 21 51h-7c2-14 1-26-4-33-6 4-14 5-23 4-3 7-4 17-2 29z"/>',
    "swoop": '<path d="M30.5 43c-1-15 7-22 17.5-22 9 0 16 5 17.5 14-6-1-12-4-15-8-4 6-11 11-20 16z"/>',
    "crop": '<path d="M31 43c-2-14 6-21 17-21s19 7 17 21c-1-5-3-8-7-9-6 3-15 3-21 1-3 2-5 5-6 8z"/>',
}
AVATARS = {
    "kai": person("#fde2c8", "#c98a5d", "#0f766e", HAIR["bun"], "#3b2418",
                   '<path d="M37 74h22v24H37z" fill="#f7f4ec"/><path d="M40 74l-4-6M56 74l4-6" stroke="#f7f4ec" stroke-width="3"/>'
                   '<path d="M44 84h8" stroke="#0f766e" stroke-width="2"/>'),
    "you": person("#e0e7ff", "#c68a62", "#15803d", HAIR["crop"], "#1c1917",
                  '<rect x="54" y="80" width="16" height="9" rx="2" fill="#fff"/><path d="M57 84.5h10" stroke="#15803d" stroke-width="2"/>',
                  mouth="grin"),
}

LABELS = {"you": "You, on the Support team"}  # what a screen reader says, where it isn't the cast name

# You on the Help desk, in Support's green shirt and name badge on a blue ground, so Support never wears Riley's face.
# No headset (the owner, 2026-12-12). More looks: press your face there to pick one (web/faces.js, TEAM_LOOKS). The shirt
# and the badge stay, so every look still reads as Support; the person in them changes. you.svg is the first.
HAIR["puff"] = '<path d="M27 46c-6-20 4-32 21-32s27 12 21 32c-2-7-6-11-10-12-6 2-16 2-22 0-4 1-8 5-10 12z"/>'
HAIR["scarf"] = ('<path d="M48 20c-13 0-21 10-21 24 0 9 2 16 6 22l-6 12h42l-6-12c4-6 6-13 6-22 0-14-8-24-21-24z"/>'
                 '<ellipse cx="48" cy="46" rx="13.5" ry="16" fill="{skin}"/>')
HAIR["beard"] = HAIR["short"] + '<path d="M32 46c0 13 7 20 16 20s16-7 16-20c-2 5-5 8-8 9-4-2-12-2-16 0-3-1-6-4-8-9z"/>'
# Straight hair, a blunt fringe and a high ponytail with a red tie (the owner picked it, 2026-12-13; UAT row 616).
HAIR["bangs"] = ('<path d="M60.5 25.5c9-4.5 17 .5 17 10 0 8-4 14-9 18 2-7.5 1-14-4.5-18z"/>'
                 '<path d="M30.5 43c-1.5-14 6.5-21.5 17.5-21.5s19 7.5 17.5 21.5c-.4-2-1-3.8-1.8-5.3H32.3c-.8 1.5-1.4 3.3-1.8 5.3z"/>'
                 '<path d="M62 25.5l3 4.2" stroke="#ef4444" stroke-width="2.6" stroke-linecap="round"/>')
# Box braids: a close cap, a braid down each side and a gold bead at each end (the owner picked it, 2026-12-13).
BRAID = "".join(f'<ellipse cx="{x}" cy="{y}" rx="3.3" ry="4"/>' for x in (29.6, 66.4) for y in (48, 55, 62, 69, 76))
HAIR["braids"] = ('<path d="M30 47c-2-17 6-26 18-26s20 9 18 26c-3-9-9-14-18-14s-15 5-18 14z"/>' + BRAID
                  + '<g fill="#f0a020"><circle cx="29.6" cy="81.5" r="2.2"/><circle cx="66.4" cy="81.5" r="2.2"/></g>')
# Straight black hair parted in the middle, a curtain fringe either side (the owner asked for a Chinese man, 2026-12-19).
HAIR["part"] = ('<path d="M31 42c-1-15 6.5-22 17-22s18 7 17 22c-.8-2.6-2-4.6-3.6-6-4-1-8.6-3.4-13.4-7.6-4.8 4.2-9.4 6.6-13.4 7.6-1.6 1.4-2.8 3.4-3.6 6z"/>')
GLASSES = ('<g fill="none" stroke="#1f2937" stroke-width="1.6"><circle cx="41.5" cy="45" r="4.6"/><circle cx="54.5" cy="45" r="4.6"/>'
           '<path d="M46.1 45h3.8"/></g>')
LOOKS = {  # key: (label, skin, hair, hair colour, extra)
    "you-long": ("Long hair", "#f3cfb3", "long", "#9a3412", ""),
    "you-puff": ("Curly hair", "#6b4226", "puff", "#1c1917", ""),
    "you-scarf": ("Headscarf", "#d9a37a", "scarf", "#0e7490", ""),
    "you-swoop": ("Side part", "#f6d5bd", "swoop", "#c08a1e", ""),
    "you-beard": ("Beard and glasses", "#a86b48", "beard", "#6b7280", GLASSES),
    "you-bangs": ("Straight bangs", "#f3d2b4", "bangs", "#111827", ""),
    "you-braids": ("Braids", "#5c3a24", "braids", "#1c1917", ""),
    "you-part": ("Middle part", "#f2cba6", "part", "#111827", ""),
}
BADGE = '<rect x="54" y="80" width="16" height="9" rx="2" fill="#fff"/><path d="M57 84.5h10" stroke="#15803d" stroke-width="2"/>'


def look(skin: str, hair: str, hair_color: str, extra: str) -> str:
    """A Support look in the classic skin: you.svg with another person in the shirt."""
    return person("#e0e7ff", skin, "#15803d", HAIR[hair].replace("{skin}", skin), hair_color, BADGE + extra, mouth="grin")


def look_soft(skin: str, hair: str, hair_color: str, extra: str, paper: bool = False) -> str:
    """The same look drawn like you-soft.svg (or you-paper.svg: ink outlines): 120x120, the 96x96 hair scaled up 1.25."""
    ink = ' stroke="#1f1f27" stroke-width="2.6" stroke-linejoin="round"' if paper else ""
    dark, blush, eye = ("#1f1f27", "#ff8fa3", 2.8) if paper else ("#2b2b33", "#ff6b9d", 4)
    hair_ink = ' stroke="#1f1f27" stroke-width="2.08" stroke-linejoin="round"' if paper else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" role="img">'
            f'<circle cx="60" cy="60" r="56" fill="#a0c4ff"{ink}/>'
            f'<rect x="52" y="68" width="16" height="24" rx="7" fill="{skin}"{ink}/>'
            f'<path d="M14 118C16 98 34 88 50 87Q60 95 70 87C86 88 104 98 106 118Z" fill="#2ec27e"{ink}/>'
            f'<rect x="70" y="97" width="18" height="11" rx="2.5" fill="#fff"{ink}/>'
            '<path d="M74 102.5h10" stroke="#15803d" stroke-width="2.4" stroke-linecap="round"/>'
            f'<ellipse cx="60" cy="55" rx="22" ry="24" fill="{skin}"{ink}/>'
            f'<g transform="scale(1.25)" fill="{hair_color}"{hair_ink}>{HAIR[hair].replace("{skin}", skin)}</g>'
            f'<circle cx="46" cy="64" r="4.5" fill="{blush}"/><circle cx="74" cy="64" r="4.5" fill="{blush}"/>'
            f'<circle cx="51" cy="56" r="{eye}" fill="{dark}"/><circle cx="69" cy="56" r="{eye}" fill="{dark}"/>'
            f'<path d="M52 65Q60 74 68 65Z" fill="#7a2e2e"{" stroke=\"#1f1f27\" stroke-width=\"2.4\" stroke-linejoin=\"round\"" if paper else ""}/>'
            f'{f"<g transform=\"scale(1.25)\">{extra}</g>" if extra else ""}</svg>')


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    written = 0
    for customer in story.WHOS_WHO:
        portrait = ROOT / "web" / "art" / customer["art"]
        (OUT / f"{portrait.stem}-paper.svg").write_bytes(portrait.read_bytes())
        written += 1
    for key, svg in AVATARS.items():
        assert story.CAST[key]["art"] == f"{key}.svg"
        name = LABELS.get(key, story.CAST[key]["name"])
        (OUT / f"{key}.svg").write_text(svg.replace('role="img">', f'role="img" aria-label="{name}">', 1), encoding="utf-8")
        written += 1
    label = LABELS["you"]
    for key, (_, skin, hair, color, extra) in LOOKS.items():
        for suffix, svg in (("", look(skin, hair, color, extra)), ("-soft", look_soft(skin, hair, color, extra)),
                            ("-paper", look_soft(skin, hair, color, extra, paper=True))):
            (OUT / f"{key}{suffix}.svg").write_text(svg.replace('role="img">', f'role="img" aria-label="{label}">', 1), encoding="utf-8")
            written += 1
    for b in story.badges():
        (OUT / b["art"]).write_text(badge(b["key"], b["kind"], b["name"]), encoding="utf-8")
        written += 1
    for b in tool_quiz.badges():  # the free tools' quizzes (workshop/tool_quiz.py)
        (OUT / b["art"]).write_text(badge(b["key"], b["kind"], b["name"], b["icon"]), encoding="utf-8")
        written += 1
    print(f"wrote {written} SVGs to {OUT}")


if __name__ == "__main__":
    main()
