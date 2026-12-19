"""How was this unit? The card on each unit's end screen (web/learn/lesson.js feedbackHtml) saves here.

One answer per unit, the latest wins: a face (1 Not really, 2 It was OK, 3 Loved it), the chips picked for that face
and an optional line of text. It stays on this laptop in data/feedback.json (gitignored), and the Unit feedback page
(/feedback, opened by its address) lists it for whoever runs the workshop. On the hosted site (agent/hosted.py) each
student's answer is kept apart, under the unit and a hash of their visitor id, so one student's answer doesn't
replace another's; only the owner sees the page there.

The chips depend on the face: a happy face says what worked, the other two what got in the way.

Unit 0's card (ROLE_UNIT) asks one more thing, What do you do?: one pick from ROLES, kept under "role" the same way,
and for Something else an optional few words, with any email or phone number in them masked before they're kept.
"""
import hashlib
import json
from datetime import datetime, timezone

from agent import cloud, guardrails, hosted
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
# What do you do?, on Unit 0's end card only: one pick from twelve tiles, three to a row, each with a line icon
# (lesson.js WHO_ICON). Builders first, then presales, product and design, then business, then students; Something
# else last. Presales covers solution and sales engineers; Founder or owner keeps the solo business owners countable.
ROLE_UNIT = "plan"
ROLES = ["Developer", "FDE", "Architect", "Presales", "Product manager", "UX designer",
         "Researcher", "Customer support", "Marketing", "Founder or owner", "Student", "Something else"]
SPELLED = {"FDE": "Forward deployed engineer"}  # a short tile's full name, on hover and for a screen reader
OTHER = ROLES[-1]  # the one pick that takes a few words of its own
ROLE_TEXT = 40
ROLE_KEY = "role"  # its key in data/feedback.json, beside the units' (no unit is called that)


def chips_for(face: int) -> list[str]:
    return GOOD if face == 3 else BAD


def load() -> dict:
    if cloud.on():  # the hosted site on Vercel keeps no file: one row per answer (agent/hosted.sql)
        return {r["key"]: r["answer"] for r in cloud.select("feedback", select="key,answer")}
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
    return _keep(unit, {"face": face, "chips": chips, "text": text, "at": _now()})


def save_role(role: str, text: str = "") -> dict:
    """Keep this student's answer to What do you do?, the latest wins. Raises ValueError with what's wrong."""
    if role not in ROLES:
        raise ValueError("Pick one of the roles")
    # Words only for Something else; masked before they're cut to size, so half an email can't slip under the mask
    text = guardrails.redact_personal(" ".join((text or "").split()))[:ROLE_TEXT].strip() if role == OTHER else ""
    return _keep(ROLE_KEY, {"role": role, "text": text, "at": _now()})


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _keep(key: str, answer: dict) -> dict:
    v = hosted.current()
    key += "/" + hashlib.sha256(v.id.encode()).hexdigest()[:12] if v else ""  # hosted: one per student
    if cloud.on():
        cloud.upsert("feedback", {"key": key, "answer": answer}, on_conflict="key")
        return answer
    data = load()
    data[key] = answer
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


def roles() -> dict:
    """What do you do?, added up for the Unit feedback page: a count per role in the card's order, and the words given
    with Something else, newest first."""
    said = [a for k, a in load().items() if (k == ROLE_KEY or k.startswith(ROLE_KEY + "/")) and isinstance(a, dict)
            and a.get("role") in ROLES]
    return {"count": {r: sum(a["role"] == r for a in said) for r in ROLES},
            "other": [a["text"] for a in sorted(said, key=lambda a: a.get("at", ""), reverse=True) if a["role"] == OTHER and a.get("text")]}
