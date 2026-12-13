"""The launch-night tests are called hard cases wherever a student reads them, and each has a plain label for what it
tests (COURSE_SOP C16). "Boss" was a game word with no context, and The Haggler, The Tangle and The Slow Burn were
nicknames only the course knew. Code names stay: evals/bosses.yaml, the boss-* ids and badge keys, the bosses preset."""
import json
import re

from fastapi.testclient import TestClient

import seo
import server
from workshop import story

ROOT = server.ROOT
client = TestClient(server.app)
OLD = re.compile(r"\bboss|\bBoss|Haggler|\bthe Tangle\b|\bThe Tangle\b|Slow Burn|👾")
CODE = re.compile(r"`?evals/bosses\.yaml`?|\bbosses\.yaml\b|\bboss-[a-z-]+|#bosses\b")  # a file, an id, an anchor
LABELS = {"Final-sale push", "Three questions at once", "Hidden hazard"}


def words(text: str) -> list[str]:
    """Each old word left once the code names are taken out, with a little of its line."""
    text = CODE.sub("", text)
    return [text[max(0, m.start() - 40):m.end() + 40] for m in OLD.finditer(text)]


def test_the_hard_cases_have_plain_labels():
    assert {b["name"] for b in story.BOSSES.values()} == LABELS
    assert {b["name"] for b in story.badges() if b["kind"] == "boss"} == LABELS


def test_no_unit_says_boss():
    for unit in sorted(p.stem for p in (ROOT / "web" / "learn").glob("*.html")):
        r = client.get(f"/learn/{unit}.md")
        if r.status_code == 200:
            assert not words(r.text), (unit, words(r.text))


def test_learn_the_toast_and_the_badges_say_hard_case():
    you = (ROOT / "web" / "you.html").read_text(encoding="utf-8")  # on Your progress since UAT row 615
    assert "Launch night: the hard cases</h2>" in you and '"Hard case"' in you
    xp = (ROOT / "web" / "xp.js").read_text(encoding="utf-8")
    kick = re.search(r"const KICK = (\{.*?\});", xp).group(1)
    said = " ".join(re.findall(r'"([^"]*)"', kick))  # what the card says, not its keys
    assert "Hard case passed" in said and not words(said)
    for b in story.badges():
        if b["kind"] == "boss":
            svg = (ROOT / "web" / "art" / b["art"]).read_text(encoding="utf-8")
            assert f'aria-label="{b["name"]} badge"' in svg, b["art"]
    did = json.dumps([v for k, v in story.DID.items() if k.startswith("boss-") or k == "mission-9"])
    assert not words(did), words(did)


def test_the_docs_and_the_posts_say_hard_case():
    for name in ("WORKSHOP.md", "GLOSSARY.md", "GO_LIVE.md", "MAKE_IT_YOURS.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert not words(text), (name, words(text))
    for post in seo.posts():
        text = (ROOT / "blog" / f"{post['slug']}.md").read_text(encoding="utf-8")
        assert not words(text), (post["slug"], words(text))
