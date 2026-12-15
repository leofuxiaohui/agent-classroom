"""Unit 17's From chat to test, made easy to follow (COURSE_SOP I14, UAT row 569). The lesson's link opens d25 in
Review with the eval case filled in (its id and the words the reply must say), so no one types YAML; Add the case
is a brand button you can see (it was white on white, so no case got saved and Run stayed off); a link brings you
back to the lesson; and the fix waits in a second Try it until a run of your own case has failed."""
import re
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

import server
from evals import review
from test_overlap_units_16_20 import lesson

ROOT = Path(__file__).resolve().parent.parent
client = TestClient(server.app)
WORDS = ["US only", "U.S. only", "United States", "within the US"]


def test_a_draft_takes_the_id_and_the_words(monkeypatch, tmp_path):
    # Your own evals/my_cases.yaml may hold this very id (it's the lesson's example): check against an empty one.
    monkeypatch.setattr(review, "MY_CASES", tmp_path / "my_cases.yaml")
    draft = review.draft_case("day_one", "d25", "my-canada-shipping", WORDS)
    case, warnings = review.validate_case(draft)
    assert case["id"] == "my-canada-shipping" and case["expect"] == {"mentions_any": WORDS} and not warnings
    plain = review.draft_case("day_one", "d25")  # without them, the draft is as before: you fill them in
    assert "- id: my-d25" in plain and "mentions_any: []" in plain and 'e.g. ["US only", "United States"]' in plain


def test_the_draft_endpoint_fills_in_from_the_link():
    r = client.get("/api/cases/draft", params=[("set", "day_one"), ("id", "d25"), ("case", "My Canada shipping!"),
                                               *[("mention", w) for w in WORDS]])
    assert r.status_code == 200
    case = yaml.safe_load(r.json()["yaml"])[0]
    assert case["id"] == "my-canada-shipping" and case["expect"]["mentions_any"] == WORDS
    assert client.get("/api/cases/draft", params={"set": "day_one", "id": "d25", "case": "x" * 61}).status_code == 422
    nine = [("set", "day_one"), ("id", "d25"), *[("mention", f"w{i}") for i in range(9)]]
    assert client.get("/api/cases/draft", params=nine).status_code == 422


def test_review_fills_in_the_case_and_links_back_only_to_a_lesson():
    html = (ROOT / "web" / "review.html").read_text(encoding="utf-8")
    back = re.search(r'const back = /(.+?)/\.test', html).group(1)
    pat = re.compile(back.replace("\\/", "/"))
    assert pat.match("/learn/prove#red") and pat.match("/learn/prove")
    for bad in ("https://evil.example/learn/prove", "//evil.example/learn/x", "/learn/prove#red\"><b>", "javascript:alert(1)"):
        assert not pat.match(bad), bad
    assert 'params.getAll("mention")' in html and 'params.get("case")' in html
    assert "Back to the lesson" in html and "It's yours from before" in html
    mine = html[html.index("/already a case/"):html.index("// ---------- your labels")]
    assert "Pick another id" not in mine and mine.index("It's yours from before") < mine.index("err.message)}"), "from a lesson: yours from before"


def test_add_the_case_is_a_brand_button():
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    # #case-panel button (white, 1-0-1) outranked a bare #case-save (1-0-0): the press read white on white
    rule = re.search(r"#case-panel #case-save \{([^}]*)\}", css).group(1)
    assert "background: var(--brand)" in rule and "color: var(--brand-ink)" in rule
    assert ".rv-back {" in css and "min-height: 44px" in css[css.index(".rv-back {"):]
    assert re.search(r"#case-panel button \{ min-height: 44px; \}", css), "Add the case was 38.8pt on a phone"


def test_from_chat_to_test_fills_in_the_case_and_the_fix_waits():
    red = lesson("prove", "red")
    first, second = red.split("waits: true", 1)
    assert "taskHere: true" in first and 'caseLink("d25", "my-canada-shipping", ["US only", "U.S. only", "United States", "within the US"], "/learn/prove#red")' in first
    assert "Turn into an eval case" in first and "Add the case" in first and "say: {" not in red, "no id or words to paste"
    assert "Add a line about Canada" in second and "Add a line about Canada" not in first, "the fix waits for the red run"
    assert 'e.kind === "run" && e.preset === "mine"' in red
    page = (ROOT / "web" / "learn" / "prove.html").read_text(encoding="utf-8")
    assert '["case", cid]' in page and '["from", back]' in page and '["mention", w]' in page
    runs = (ROOT / "web" / "learn" / "runs.js").read_text(encoding="utf-8")
    assert 'addEventListener("pageshow"' in runs, "a same-tab Back to the lesson asks again, so Run turns on"
