"""Code peeks: a lesson that names the agent's code, like `prompt_values()` in `agent/loop.py`, opens that code right
on the page (web/learn/code.js, from /api/learn/code in workshop/learn.py).

The route reads files off disk, so it opens only the workshop's own code and docs, never `.env`, customer data, traces
or tickets. Every "name() in file" a unit writes must be a name that file really has: the peek would show an error.
"""
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from workshop import learn

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"


@pytest.fixture(scope="module")
def client():
    return TestClient(server.app)


def test_the_index_lists_the_code_and_its_names(client):
    files = client.get("/api/learn/code").json()["files"]
    assert "prompt_values" in files["agent/loop.py"] and "check_return" in files["agent/guardrails.py"]
    assert "ALERTS" in files["evals/monitor.py"]  # a module-level constant
    assert "business.yaml" in files and "data/articles/damaged-or-missing-items.md" in files
    for f in files:
        assert not f.startswith(("data/orders", "traces", ".")) and ".env" not in f, f
        assert not f.endswith(".json"), f  # orders, tickets, returns, conversations: all .json


@pytest.mark.parametrize("bad", [".env", "../.env", "agent/../.env", "data/orders.json", "data/helpdesk.json",
                                 "/etc/passwd", "solutions/day-1-challenge.patch", "traces/x.json", "agent/../../.env"])
def test_it_never_opens_a_file_off_the_list(client, bad):
    r = client.get("/api/learn/code", params={"file": bad})
    assert r.status_code == 404 and "own code" in r.json()["detail"]


def test_a_name_comes_back_with_its_real_lines(client):
    d = client.get("/api/learn/code", params={"file": "agent/loop.py", "name": "prompt_values"}).json()
    lines = (ROOT / "agent" / "loop.py").read_text(encoding="utf-8").splitlines()
    assert d["source"].startswith("def prompt_values(") and lines[d["start"] - 1].startswith("def prompt_values(")
    assert d["source"].splitlines() == lines[d["start"] - 1:d["end"]] and d["total"] == len(lines)
    r = client.get("/api/learn/code", params={"file": "agent/loop.py", "name": "nope"})
    assert r.status_code == 404 and r.json()["detail"] == "No nope in agent/loop.py"


def test_a_whole_file_opens_from_line_one(client):
    d = client.get("/api/learn/code", params={"file": "business.yaml"}).json()
    assert d["start"] == 1 and d["end"] == d["total"] and "returns" in d["source"]


# <code> or <code data-cp="1"> (a name that opens its code): both pin a name to a file
PAIRS = [r"<code[^>]*>(\w+)\(\)</code>\s*(?:in|,|:)\s*<code[^>]*>([\w./-]+)</code>",       # X() in file
         r"<code[^>]*>([\w./-]+\.py)</code>\s*(?:,|:|\()\s*<code[^>]*>(\w+)(?:\(\))?</code>"]  # file: X()


def test_every_name_a_unit_pins_to_a_file_is_in_that_file():
    files = learn._code_files()
    names = {}
    seen, wrong = 0, []
    for page in sorted(LEARN.glob("*.html")):
        text = page.read_text(encoding="utf-8")
        found = [(n, f) for n, f in re.findall(PAIRS[0], text)] + [(n, f) for f, n in re.findall(PAIRS[1], text)]
        for name, file in found:
            if file not in files:
                continue
            seen += 1
            if file.endswith(".py"):
                names.setdefault(file, learn._names(files[file].read_text(encoding="utf-8")))
                if name not in names[file]:
                    wrong.append((page.name, name, file))
    # 9 since 2026-12-04: Unit 12's alerts box dropped evals/monitor.py (ALERTS), a code file in a unit that reads no code.
    assert seen >= 9 and not wrong, wrong


def test_unit_1_names_the_code_that_really_fills_the_blanks():
    html = (LEARN / "prompt.html").read_text(encoding="utf-8")
    assert "<code>prompt_values()</code> in <code>agent/loop.py</code>" in html
    assert "<code>fill()</code> in <code>agent/loop.py</code>" not in html


def test_unit_16s_hand_off_names_the_chat_that_checks_for_a_ticket():
    # A bare chat() means agent/llm.py (Penny's own code wins, code.js), the model call: the hand-off's Read opened that,
    # not the chat() in server.py that skips the model while a ticket is open (found in the 2026-12-09 review). Now the
    # Try it holds the code: two tabs, create_ticket() open on load and chat() in server.py the press (UAT row 543).
    html = (LEARN / "fix.html").read_text(encoding="utf-8")
    hand = html[html.index('id: "handoff"'):html.index("quiz: [")]
    assert 'chipHtml("agent/tools.py", "create_ticket"' in hand and 'chipHtml("server.py", "chat"' in hand
    assert "openCode(tabs)" in hand
    marks = (LEARN / "marks.js").read_text(encoding="utf-8")
    assert re.search(r'\["Try it", "Takeaway"\]\.map\(\(blk\) => \["fix", "handoff", blk, \{ file: "server\.py", name: "chat", top: /\^# Handed off', marks)


def test_unit_16s_loop_and_hand_off_open_their_code_in_the_try_it():
    """The loop in code and Hand-off in code had two ways into the same code (a chip in the Read, another in the Do).
    The Try it opens it on load, and the Read's names stay plain (data-cp), so the one press is in the code's bar."""
    html = (LEARN / "fix.html").read_text(encoding="utf-8")
    for sid, plain in (("loop", ["run_turn()"]), ("handoff", ["create_ticket()", "chat()", "server.py"])):
        part = html[html.index(f'id: "{sid}"'):]
        part = part[:part.index("check:")]
        body = part[:part.index("lab:")]
        for name in plain:
            assert f'<code data-cp="1">{name}</code>' in body, (sid, name)
            assert f"<code>{name}</code>" not in body, (sid, name)
        assert "mount:" in part and "openCode(" in part, sid
        do = re.search(r"do: `([^`]*)`", part).group(1)
        assert "Tap " not in do, f"{sid}: the code opens on its own, so the task starts at the press: {do}"


def test_a_peek_opened_in_a_challenge_brief_spans_the_row():
    """A brief row is a grid (a 6.5em label, then the words). A peek opened from a chip in it landed in the label
    column, 89px wide, with its key one word a line (row 358, Unit 16's business.yaml in For builders)."""
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert re.search(r"\.ch-brief > li > \.cp-peek\s*\{[^}]*grid-column:\s*1\s*/\s*-1", css)


def test_a_challenge_brief_styles_only_its_own_rows():
    """The brief's rules reach only its own rows (> li). As .ch-brief li they also hit the key list of a peek opened
    in the brief, so each key sample sat in a 6.5em column and a long name ran into its text (row 358, Unit 16's
    purchased_from and own_channels)."""
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert not re.search(r"\.ch-brief li\b", css)


def test_every_unit_page_loads_the_peeks():
    assert 'asset("learn/code.js")' in (ROOT / "server.py").read_text(encoding="utf-8")
    js = (LEARN / "code.js").read_text(encoding="utf-8")
    assert "/api/learn/code" in js and ".du-note" in js


def test_ask_kai_sends_the_code_but_the_chat_shows_only_the_question():
    js = (ROOT / "web" / "kai.js").read_text(encoding="utf-8")
    assert "window.Kai = {" in js and "opts.context" in js
    assert re.search(r"content: e\.context \? `\$\{e\.text\}\\n\\n\$\{e\.context\}` : e\.text", js)
    peek = (LEARN / "code.js").read_text(encoding="utf-8")
    # Kai reads 4,000 characters a message (server.py): the code is cut well under that, with the question beside it
    assert "src.length <= 3400" in peek and "[:4000]" in (ROOT / "server.py").read_text(encoding="utf-8")


def test_the_full_path_goes_only_to_the_students_own_computer():
    q = {"file": "agent/loop.py", "name": "prompt_values"}
    local = TestClient(server.app, base_url="http://localhost:8800").get("/api/learn/code", params=q).json()
    assert local["path"] == str(ROOT / "agent" / "loop.py")
    hosted = TestClient(server.app, base_url="https://copperpot.example.com").get("/api/learn/code", params=q).json()
    assert hosted["path"] == ""  # a site on a host never shows its folders


def test_the_foot_says_no_coding_needed_until_the_units_in_your_editor():
    js = (LEARN / "code.js").read_text(encoding="utf-8")
    editor = re.search(r"const EDITOR = \[([^\]]*)\]", js).group(1)
    names = [u[0] for u in learn.UNITS]
    assert re.findall(r'"(\w+)"', editor) == names[15:]  # Units 16 to 20
    assert learn.UNITS[15][1] == "Penny's code" and "in Unit 16 (Penny's code)." in js
    assert "Reading it is enough" in js and "Open in VS Code" in js
    assert "Open it in your editor to change it" not in js


def test_every_unit_has_the_same_buttons_and_copy_path_is_gone():
    # Copy path repeated the name and line the foot already gives, and Open in VS Code stopped at Unit 16. The owner
    # asked for one pattern: Open in VS Code (your own computer only), then View on GitHub, in every unit (E9).
    js = (LEARN / "code.js").read_text(encoding="utf-8")
    foot = js[js.index("function foot(d)"):js.index("// Marks on a peek")]
    assert foot.count("acts(") == 1 and "acts(vscode(d), github(d))" in foot  # one foot for every unit
    assert "Copy path" not in js and "cp-copy" not in js and "clipboard" not in js
    assert "cp-path" not in (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert re.search(r"const vscode = \(d\) => \(d\.path \?", js)  # no path (a hosted site), no button


# ---- View on GitHub: every peek links the same lines in the course's public repo -----------------------------------
@pytest.fixture
def fresh():
    learn._release.cache_clear(); learn._published.cache_clear()
    yield
    learn._release.cache_clear(); learn._published.cache_clear()


def test_a_peek_links_its_lines_in_the_public_repo(client):
    import seo
    d = client.get("/api/learn/code", params={"file": "agent/loop.py", "name": "run_turn"}).json()
    assert d["github"] == f"{seo.REPO}/blob/{learn._release()}/agent/loop.py#L{d['start']}-L{d['end']}"
    whole = client.get("/api/learn/code", params={"file": "business.yaml"}).json()["github"]
    assert whole == f"{seo.REPO}/blob/{learn._release()}/business.yaml"  # a whole file: no lines to pick
    # a hosted site links them too: the repo is public, unlike the folder the code sits in
    hosted = TestClient(server.app, base_url="https://copperpot.example.com")
    assert hosted.get("/api/learn/code", params={"file": "agent/loop.py", "name": "run_turn"}).json()["github"] == d["github"]


def test_the_link_opens_the_release_this_copy_came_from(fresh, monkeypatch):
    path = ROOT / "agent" / "loop.py"
    monkeypatch.setattr(learn, "_git", lambda *a: "v2026.12.09\n" if a[0] == "describe" else None)
    assert "/blob/v2026.12.09/agent/loop.py#L1-L9" in learn.github_url(path, 1, 9)  # a clone of the public repo
    learn._release.cache_clear()
    monkeypatch.setattr(learn, "_git", lambda *a: None)
    assert "/blob/main/agent/loop.py" in learn.github_url(path)  # a zip download, or a copy with no release tags


def test_a_file_the_public_repo_doesnt_hold_has_no_link(fresh, monkeypatch, tmp_path):
    monkeypatch.setattr(learn, "ROOT", tmp_path)
    (tmp_path / "scripts").mkdir()
    for rel in ("agent.py", "scripts/run.py", "scripts/publish.py", "notes.md", "mine.py"):
        (tmp_path / rel).write_text("x = 1\n", encoding="utf-8")
    monkeypatch.setattr(learn, "_git", lambda *a: "agent.py\0scripts/run.py\0scripts/publish.py\0notes.md\0" if a[0] == "ls-files" else None)
    # the private source: scripts/publish.py says what stays back (a file, and a top-level entry not in PUBLIC)
    (tmp_path / "scripts" / "publish.py").write_text('PUBLIC = {"agent.py", "scripts"}\nPRIVATE = {"scripts/publish.py"}\n', encoding="utf-8")
    links = {rel: learn.github_url(tmp_path / rel) for rel in ("agent.py", "scripts/run.py", "scripts/publish.py", "notes.md", "mine.py")}
    assert [rel for rel, url in links.items() if url] == ["agent.py", "scripts/run.py"]  # mine.py: git doesn't track it
    assert learn.github_url(tmp_path.parent / "elsewhere.py") == ""  # outside the course's folder
    # a student's clone of the public repo has no scripts/publish.py: everything git tracks is there
    learn._published.cache_clear(); (tmp_path / "scripts" / "publish.py").unlink()
    assert learn.github_url(tmp_path / "notes.md") and not learn.github_url(tmp_path / "mine.py")
    # no git at all (a zip download): every file on the list is linked
    learn._published.cache_clear(); monkeypatch.setattr(learn, "_git", lambda *a: None)
    assert learn.github_url(tmp_path / "mine.py")


@pytest.mark.private
def test_the_links_follow_what_publish_keeps_back(client, fresh):
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import publish
    tracked = learn._git("ls-files", "-z")
    if tracked is None:  # a copy of the files with no .git (test_challenges.py runs the suite in one)
        pytest.skip("no git here to say which files are tracked")
    tracked = tracked.split("\0")
    assert learn._published() == {r for r in tracked if r and not publish.private(r) and r.split("/")[0] in publish.PUBLIC}
    assert client.get("/api/learn/code", params={"file": "scripts/publish.py"}).json()["github"] == ""


def test_the_benchmarks_open_too(client):
    d = client.get("/api/learn/code", params={"file": "benchmarks/penny.py"}).json()  # Unit 17 names it
    assert d["start"] == 1 and d["github"].endswith("/benchmarks/penny.py")


def test_every_peeks_foot_has_the_link():
    js = (LEARN / "code.js").read_text(encoding="utf-8")
    foot = js[js.index("function foot(d)"):js.index("// Marks on a peek")]
    assert foot.count("github(d)") == 1  # every unit's foot, on a host or on your computer
    assert 'target="_blank" rel="noopener" aria-label="View on GitHub"' in js and "${GH_MARK}GitHub<span aria-hidden=\"true\"> ↗</span>" in js
    assert '<svg class="cp-ghi" viewBox="0 0 16 16" aria-hidden="true">' in js, "E9: the GitHub mark, then GitHub ↗ (the owner, 2026-12-11)"


def test_a_hosted_foot_links_the_steps_to_get_the_code():
    """On a hosted site the student may have no copy of the code yet, so "your own copy of the code" links the README's
    Quick start in the same public repo. The anchor is GitHub's slug of that heading: rename it and the link breaks."""
    js = (LEARN / "code.js").read_text(encoding="utf-8")
    anchor = re.search(r'const QUICK = "#([a-z0-9-]+)"', js).group(1)
    heads = [h for h in (ROOT / "README.md").read_text(encoding="utf-8").splitlines() if h.startswith("## ")]
    slug = lambda h: re.sub(r"[^a-z0-9 -]", "", h[3:].strip().lower()).replace(" ", "-")  # GitHub's heading anchors
    assert anchor in [slug(h) for h in heads] and anchor.startswith("quick-start")
    assert re.search(r"open <code>\$\{esc\(d\.file\)\}</code> in \$\{copy\(d\)\}", js)
    assert 'd.github.split("/blob/")[0]' in js  # the repo the peek's own link points at, so a fork links its own README


def test_unit_16s_loop_press_keeps_a_bar_of_its_own():
    """Show the loop's four parts sits in a bar of its own above the code, with its key under it; Open in VS Code and
    View on GitHub stay in the foot. It moved into the foot's row once, and the owner put it back (2026-12-09)."""
    html = (LEARN / "fix.html").read_text(encoding="utf-8")
    loop = html[html.index('name !== "run_turn"'):html.index("btn.addEventListener")]
    assert 'bar.className = "fx-parts"' in loop and "pre.before(bar)" in loop
    assert '<ul class="hv-key" hidden>' in loop and ".cp-foot" not in loop


def test_line_numbers_stay_put_when_code_scrolls_sideways():
    """A long line scrolled the numbers off with it: 143 read 43 once its 1 slid away, under a foot saying line 104."""
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    rule = re.search(r"\.cp-l::before\s*\{([^}]*)\}", css).group(1)
    assert re.search(r"position:\s*sticky", rule) and re.search(r"left:\s*0", rule)
    assert "background: var(--cp-bg)" in rule and "opacity" not in rule  # opaque, or the code shows through the numbers
    assert re.search(r"\.cp-src\s*\{[^}]*--cp-bg:", css)


def test_a_peek_key_keeps_its_padding_on_units_with_their_own_key():
    """fix, beyond, connect and guardrails (.gr-test .hv-key) style their own key (margin 8px 0 0, padding 0). The peek's
    key is ul.hv-key.cp-key inside .cp-peek, so its rule needs three classes to win, or every peek key on those units sat
    flush to the box's edge (row 358)."""
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert re.search(r"^\.cp-peek \.hv-key\.cp-key, \.cp-mk \.hv-key\.cp-key\s*\{[^}]*padding:\s*8px 12px", css, re.M)
    units = [f.name for f in (ROOT / "web" / "learn").glob("*.html")
             if re.search(r"(?:^|[\s,}])(?:\.[\w-]+ ){2,}\.hv-key\s*\{[^}]*padding", f.read_text(encoding="utf-8"), re.M)]
    assert units == [], units  # a unit's own key rule with three classes or more would beat the peek's again
