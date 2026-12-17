"""The certificate's share pack: a Skills line in job words, the course's link and a QR (only once COURSE_URL is set),
Add to LinkedIn profile, posts drafted for LinkedIn, X and Bluesky, and a 1200 x 627 picture. Your name never goes in
a link. The page is web/certificate.html; the browser side is UAT.md rows 438 to 440 (scripts/uat/certificate_share.py).
Run: uv run pytest -q tests/test_certificate_share.py
"""
import json
import re
from pathlib import Path

import segno
from fastapi.testclient import TestClient

import server

ROOT = Path(__file__).resolve().parents[1]
CERT = (ROOT / "web" / "certificate.html").read_text(encoding="utf-8")


def course_json(page):
    return json.loads(re.search(r'<script id="ct-course" type="application/json">(.*?)</script>', page, re.S).group(1))


def test_no_course_url_means_no_link_and_no_qr(monkeypatch):
    monkeypatch.delenv("COURSE_URL", raising=False)
    assert server.course_link() is None
    assert course_json(TestClient(server.app).get("/certificate").text) is None
    for bad in ("agentclassroom.example/start", "javascript:alert(1)", "ftp://x.example", 'https://x.example/"><b>', "https://"):
        monkeypatch.setenv("COURSE_URL", bad)
        assert server.course_link() is None, bad
    # the page draws the link and the QR only when there is one
    assert "${course ? `<div class=\"ct-course\">" in CERT and "course ? `${t.post} Build one too, free: ${course.url}` : t.post" in CERT


def test_a_course_url_gives_the_link_and_a_qr_that_encodes_it(monkeypatch):
    url = "https://agentclassroom.example/start"
    monkeypatch.setenv("COURSE_URL", f"  {url}  ")
    c = course_json(TestClient(server.app).get("/certificate").text)
    assert c["url"] == url and c["show"] == "agentclassroom.example/start"
    want = ["".join("1" if m else "0" for m in row) for row in segno.make(url, error="m", micro=False).matrix]
    assert c["qr"] == want and len(want) == len(want[0]) >= 21
    # a link can't close the script it sits in
    monkeypatch.setenv("COURSE_URL", "https://x.example/a</script>")
    assert server.course_link() is None
    assert '.replace("</", "<\\\\/")' in (ROOT / "server.py").read_text(encoding="utf-8")  # and the JSON can't close it either


def test_env_example_names_the_setting():
    env = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "\nCOURSE_URL=\n" in env


def test_the_paper_says_the_skills_in_job_words():
    assert '<ul class="ct-chips" aria-label="Skills">${t.skills.map((s) => `<li>${esc(s)}</li>`).join("")}</ul>' in CERT
    for s in ("retrieval (RAG)", "tool calling", "guardrails", "evals", "LLM judges", "monitoring", "voice agents", "OpenTelemetry"):
        assert f'"{s}"' in CERT
    # the picture has room for eight
    assert "card: BASIC_SKILLS.slice(0, 8)," in CERT and CERT.count("card: [") == 1


def test_the_buttons_go_to_linkedin_x_and_bluesky_and_the_name_never_goes_in_a_link():
    for href in ("https://www.linkedin.com/profile/add?startTask=CERTIFICATION_NAME", "https://www.linkedin.com/feed/?shareActive=true&text=",
                 "https://x.com/intent/post?text=", "https://bsky.app/intent/compose?text="):
        assert href in CERT
    links = CERT[CERT.index("function links(name)"):CERT.index("const next = t.key", CERT.index("function links(name)"))]
    assert "enc(name)" not in links and "${name" not in links and "certId=${enc(id(name))}" in links
    assert "Add to LinkedIn profile" in CERT and "Download image" in CERT and "You can edit it before it goes." in CERT
    # no name in the file name either
    assert "const file = `agent-classroom-${t.key}-certificate.png`;" in CERT
    # every way out waits for a name, like Print
    assert 'data-named' in CERT and 'if (!named()) e.preventDefault();' in CERT
    assert CERT.count("if (!named()) return;") == 2  # Download image and Share


def test_the_picture_is_linkedins_size_and_drawn_in_the_browser():
    assert "const W = 1200, H = 627" in CERT and 'cv.toBlob(ok, "image/png")' in CERT
    assert "fetch(" not in CERT[CERT.index("async function card("):CERT.index("function show()")]  # nothing is uploaded


def test_the_share_buttons_are_small_and_grouped_not_the_lessons_big_buttons():
    """The skins make every .du-go a 17px bold lesson button (web/skins.css), so the share row has its own small class."""
    form = CERT[CERT.index('<div class="ct-share">'):CERT.index('<details class="ct-post">')]
    assert "du-go" not in form and form.count('class="ct-grp"') == 2
    assert 'aria-label="Download image"' in form and 'aria-label="Print or save as PDF"' in form
    for say in ("Post on LinkedIn", "Post on X", "Post on Bluesky"):
        assert f'"{say}")' in form
    assert ".ct-b { display: inline-flex" in CERT and "height: 38px" in CERT and ".ct-b { height: 44px; }" in CERT


def test_the_picture_says_certificate_and_the_course_signs_its_foot():
    pic = CERT[CERT.index("async function card("):CERT.index("function show()")]
    assert '"AGENT CLASSROOM · CERTIFICATE OF COMPLETION"' in pic and "COPPER POT" not in pic
    assert "g.fillText(t.title, X, 288)" in pic, "what it is, under the name"
    assert 'fillText("Agent Classroom", X' in pic and '"ISSUED BY THE COURSE"' in pic
    assert '["DATE", when' in pic and '["CERTIFICATE ID", cid' in pic
