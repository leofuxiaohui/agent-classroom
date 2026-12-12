"""How was this unit? The card on each unit's end screen (web/learn/lesson.js feedbackHtml) saves here.

One answer per unit, the latest wins: a face (1 Not really, 2 It was OK, 3 Loved it), the chips picked for that face
and an optional line of text. It stays on this laptop in data/feedback.json (gitignored), and the Unit feedback page
(/feedback, linked from Learn) lists it for whoever runs the workshop. On the hosted site (agent/hosted.py) each
student's answer is kept apart, under the unit and a hash of their visitor id, so one student's answer doesn't
replace another's; only the owner sees the page there.

The chips depend on the face: a happy face says what worked, the other two what got in the way.
"""
import hashlib
import json
from datetime import datetime, timezone

from agent import hosted
from agent.config import ROOT
from workshop import learn

FILE = ROOT / "data" / "feedback.json"
FACES = {1: "Not really", 2: "It was OK", 3: "Loved it"}
# Each face's emoji, the one list: the card (lesson.js), the Unit feedback page and course_next.py show these.
EMOJI = {1: "👎", 2: "👌", 3: "❤️"}
GOOD = ["Clear", "The Try it", "The quick checks", "Ask Kai", "Right pace"]
BAD = ["Confusing", "Too long", "Too basic", "Too hard", "Try it didn't work", "A typo or bug"]
PROMPTS = {"good": "What worked? Pick any.", "bad": "What got in the way? Pick any."}
MAX_TEXT = 500


def chips_for(face: int) -> list[str]:
    return GOOD if face == 3 else BAD


def load() -> dict:
    try:
        data = json.loads(FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save(unit: str, face: int, chips: list[str], text: str) -> dict:
    """Check an answer and keep it as this unit's. Raises ValueError with what's wrong."""
    units = dict(learn.UNITS)
    if unit not in units:
        raise ValueError("No such unit")
    if face not in FACES:
        raise ValueError("face is 1, 2 or 3")
    allowed = chips_for(face)
    if any(c not in allowed for c in chips):
        raise ValueError("Those chips aren't for that face")
    chips = [c for c in allowed if c in chips]  # in the card's order, once each
    text = " ".join((text or "").split())[:MAX_TEXT]
    answer = {"face": face, "chips": chips, "text": text, "at": datetime.now(timezone.utc).replace(microsecond=0).isoformat()}
    data = load()
    v = hosted.current()
    data[unit + ("/" + hashlib.sha256(v.id.encode()).hexdigest()[:12] if v else "")] = answer  # hosted: one per student
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
    tmp.replace(FILE)  # atomic: a crash mid-write never leaves half a file
    return answer


def rows() -> list[dict]:
    """Every answer, in course order, with the unit's name, for the Unit feedback page."""
    data = load()
    out = []
    for slug, name in learn.UNITS:
        said = [a for k, a in data.items() if k == slug or k.startswith(slug + "/")]  # one, or one per student
        for a in sorted((a for a in said if isinstance(a, dict) and a.get("face") in FACES), key=lambda a: a.get("at", "")):
            out.append({"unit": slug, "name": name, **a})
    return out
