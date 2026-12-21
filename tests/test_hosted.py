"""The hosted site (agent/hosted.py, ROADMAP item 1): two students on one server each get a copy of their own, every
model call counts against a budget, a folder goes after 30 days, and the owner sees what it cost. Off (the laptop),
nothing here changes anything."""
import json
import os
import threading
import time

import pytest
from fastapi.testclient import TestClient

import server
from agent import guardrails, hosted, knowledge, llm, trace
from agent.config import ROOT
from workshop import progress, runs


@pytest.fixture
def site(tmp_path, monkeypatch):
    """The hosted site, with the visitors' folders and the owner's numbers in a temp folder."""
    monkeypatch.setattr(hosted, "HOSTED", True)
    # conftest.py moves traces, data/ and data/mine/ into tmp_path, so tmp_path stands in for the repo here
    monkeypatch.setattr(hosted, "ROOT", tmp_path)
    monkeypatch.setattr(hosted, "VISITORS", tmp_path / "visitors")
    monkeypatch.setattr(hosted, "USAGE", tmp_path / "usage.json")
    monkeypatch.setattr(hosted, "BUDGET", guardrails.Budget())
    monkeypatch.setattr(hosted, "_sent", {})
    monkeypatch.setattr(hosted, "_sent_day", {})
    monkeypatch.setattr(hosted, "_switches", {})
    monkeypatch.setattr(hosted, "_last_sweep", [time.time()])
    monkeypatch.delenv("TRUST_PROXY", raising=False)
    return tmp_path


def visitor_id(client: TestClient) -> str:
    return hosted.verify(client.cookies.get(hosted.COOKIE))


def as_visitor(vid: str, ip: str = "1.2.3.4"):
    return hosted.CURRENT.set(hosted.Visitor(vid, ip, hosted.VISITORS / vid))


def two(site):
    a, b = TestClient(server.app), TestClient(server.app)
    a.get("/health"), b.get("/health")
    return a, b


# ---- a copy each -------------------------------------------------------------------------------------------------

def test_each_visitor_gets_a_signed_cookie_and_a_folder(site):
    a, b = two(site)
    ida, idb = visitor_id(a), visitor_id(b)
    assert ida and idb and ida != idb
    a.get("/health"), b.get("/health")
    assert (hosted.VISITORS / ida).is_dir() and (hosted.VISITORS / idb).is_dir()
    raw = a.get("/health").headers.get("set-cookie", "")
    assert hosted.verify(raw.split(";")[0].split("=", 1)[1]) == ida  # a known visitor keeps their id


def test_a_first_request_that_changes_nothing_leaves_no_folder(site):
    # A search engine's crawler sends no cookie, so every request it makes is a new visitor.
    for _ in range(3):
        TestClient(server.app).get("/health")
    assert hosted.copies() == 0
    # A page that only reads (Traces) makes an empty traces/ in the copy; that goes too.
    assert TestClient(server.app).get("/api/traces").status_code == 200
    assert hosted.copies() == 0 and not any(hosted.VISITORS.glob("*"))


def test_every_visit_renews_the_cookie_for_thirty_days(site):
    # Set only on the first visit, a cookie would end 30 days after it, and a student who came back every week
    # would lose their copy on day 31.
    c = TestClient(server.app)
    c.get("/health")
    raw = c.get("/health").headers.get("set-cookie", "").lower()
    assert f"max-age={30 * 86400}" in raw and "httponly" in raw


def test_the_cookie_is_http_only_and_lasts_thirty_days(site):
    c = TestClient(server.app)
    raw = c.get("/health").headers["set-cookie"].lower()
    assert "httponly" in raw and "samesite=lax" in raw and f"max-age={30 * 86400}" in raw


def test_a_made_up_or_changed_cookie_gets_a_new_id(site):
    a, _ = two(site)
    ida = visitor_id(a)
    forged = TestClient(server.app, cookies={hosted.COOKIE: ida + ".0123456789abcdef0123456789abcdef"})
    given = forged.get("/health").headers["set-cookie"].split(";")[0].split("=", 1)[1]
    assert hosted.verify(given) not in (None, ida)  # someone else's id without its signature opens nothing
    assert hosted.verify("../../etc.abc") is None and hosted.verify("") is None


def test_two_visitors_carts_dont_mix(site):
    a, b = two(site)
    product = next(p["name"] for p in server.tools.catalog() if not p.get("variants") and p.get("stock", 1) > 0)
    added = a.post("/api/cart/add", json={"customer_id": "cust_you", "product": product}).json()
    assert added["added"], added
    assert len(a.get("/api/cart", params={"customer_id": "cust_you"}).json()["items"]) == 1
    assert b.get("/api/cart", params={"customer_id": "cust_you"}).json()["items"] == []
    assert (hosted.VISITORS / visitor_id(a) / "carts.json").exists()  # tmp_path is data/ here (conftest.py)
    assert not (hosted.VISITORS / visitor_id(b) / "carts.json").exists()


def test_two_visitors_have_their_own_switches(site):
    a, b = two(site)
    assert a.post("/api/config", json={"tools": False}).json()["switches"]["tools"] is False
    assert b.get("/api/config").json()["switches"]["tools"] is True  # one student's switch is theirs alone
    saved = json.loads((hosted.VISITORS / visitor_id(a) / "switches.json").read_text(encoding="utf-8"))
    assert saved["tools"] is False
    hosted._switches.clear()  # a restart: the switch comes back from their folder
    assert a.get("/api/config").json()["switches"]["tools"] is False
    assert server.SWITCHES._shared.tools is True  # and the laptop's set was never touched


def test_two_visitors_have_their_own_article_copies(site):
    a, b = two(site)
    slug = "air-fryer-guide"
    text = a.get(f"/api/learn/article/{slug}").json()["text"] + "\nMine.\n"
    assert a.post(f"/api/learn/article/{slug}", json={"text": text}).json()["mine"] is True
    assert b.get(f"/api/learn/article/{slug}").json()["mine"] is False
    assert not (knowledge.MINE_DIR / f"{slug}.md").exists()  # the shared copy is untouched
    assert (hosted.VISITORS / visitor_id(a) / "mine" / "articles" / f"{slug}.md").exists()
    token = as_visitor(visitor_id(a))
    try:
        assert hosted.VISITORS / visitor_id(a) / "mine" / "articles" / f"{slug}.md" in knowledge.article_paths()
    finally:
        hosted.CURRENT.reset(token)


def test_badges_are_each_visitors_own(site, monkeypatch):
    monkeypatch.setattr(progress, "PROGRESS_FILE", site / "data" / "progress.json")
    token = as_visitor("a" * 16)
    try:
        progress.latch(["first_chat"])
    finally:
        hosted.CURRENT.reset(token)
    token = as_visitor("b" * 16)
    try:
        earned, _ = progress.latch([])
    finally:
        hosted.CURRENT.reset(token)
    assert earned == {}  # b sees none of a's badges
    assert (hosted.VISITORS / ("a" * 16) / "data" / "progress.json").exists()
    assert not (site / "data" / "progress.json").exists()


def test_traces_and_chats_land_in_the_visitors_folder(site):
    a, b = two(site)
    ida, idb = visitor_id(a), visitor_id(b)
    token = as_visitor(ida)
    try:
        t = trace.Trace("conv_00000001", "cust_you", "hi", {}, "stub")
        t.finish("hello", "answered")
        server.conversations.start("conv_00000001", "cust_you")["history"].append({"role": "user", "content": "hi"})
        server.conversations.save()
        assert [r["trace_id"] for r in trace.recent(5)] == [t.id]
    finally:
        hosted.CURRENT.reset(token)
    assert list((hosted.VISITORS / ida / "traces").glob("*.jsonl"))
    assert (hosted.VISITORS / ida / "conversations.json").exists()
    token = as_visitor(idb)
    try:
        assert trace.recent(5) == [] and server.conversations.get("conv_00000001") is None
    finally:
        hosted.CURRENT.reset(token)


def test_a_thread_started_in_a_request_writes_to_the_same_copy(site):
    token = as_visitor("a" * 16)
    try:
        seen = []
        t = threading.Thread(target=hosted.carry(lambda: seen.append(hosted.own(trace.TRACE_DIR))))
        t.start(), t.join()
        bare = []
        t = threading.Thread(target=lambda: bare.append(hosted.current()))
        t.start(), t.join()
    finally:
        hosted.CURRENT.reset(token)
    assert seen == [hosted.VISITORS / ("a" * 16) / "traces"]
    assert bare == [None]  # which is why carry() is there


def test_someone_elses_eval_run_is_a_404(site):
    a, b = two(site)
    job = {"id": "job0000001", "owner": visitor_id(a), "preset": "returns", "line": "in", "label": "Returns",
           "state": "done", "done": 1, "chats": 1, "model": "stub", "started": time.time()}
    runs._jobs[job["id"]] = job
    try:
        assert a.get("/api/learn/evals/job0000001").status_code == 200
        assert "owner" not in a.get("/api/learn/evals/job0000001").json()
        assert b.get("/api/learn/evals/job0000001").status_code == 404
        assert b.get("/api/learn/evals").json()["last"] == {}
    finally:
        runs._jobs.pop(job["id"])


def test_css_and_scripts_set_no_cookie_so_the_cdn_keeps_them(site):
    """Vercel's CDN never keeps a response that sets a cookie: the files every page loads send none."""
    import re
    c = TestClient(server.app)
    page = c.get("/learn/prompt").text
    urls = re.findall(r'(?:src|href)="(/(?:static|skin)/[^"]+\?v=[^"]+)"', page)
    assert any(u.startswith("/skin/") for u in urls) and any(u.startswith("/static/") for u in urls)
    for u in urls:
        r = TestClient(server.app).get(u)
        assert r.status_code == 200 and "set-cookie" not in r.headers and r.headers["cache-control"] == server.KEEP, u


def test_laptop_mode_changes_nothing(monkeypatch):
    monkeypatch.setattr(hosted, "HOSTED", False)
    c = TestClient(server.app)
    assert "set-cookie" not in c.get("/health").headers
    assert hosted.own(ROOT / "traces") == ROOT / "traces"
    assert hosted.key("cust_you") == "cust_you"
    hosted.allow()  # never raises
    assert hosted.messages_ok()


# ---- limits ------------------------------------------------------------------------------------------------------

def test_budget_counts_visitor_ip_and_site_and_starts_over_each_day(monkeypatch):
    monkeypatch.setattr(guardrails, "VISITOR_TOKENS_DAY", 100)
    monkeypatch.setattr(guardrails, "IP_TOKENS_DAY", 250)
    monkeypatch.setattr(guardrails, "SITE_TOKENS_DAY", 400)
    b = guardrails.Budget()
    assert b.over("v1", "ip1", "2026-12-08") == ""
    b.spend("v1", "ip1", 100, "2026-12-08")
    assert b.over("v1", "ip1", "2026-12-08") == "visitor"
    assert b.over("v2", "ip1", "2026-12-08") == ""  # a classmate on the same network still has theirs
    b.spend("v2", "ip1", 150, "2026-12-08")
    assert b.over("v3", "ip1", "2026-12-08") == "ip"
    b.spend("v4", "ip2", 150, "2026-12-08")
    assert b.over("v5", "ip3", "2026-12-08") == "site"  # spent: nobody's own budget matters
    assert b.over("v1", "ip1", "2026-12-09") == ""  # a new day


def test_every_limit_has_words_for_the_page():
    assert set(guardrails.LIMIT_WORDS) == {"visitor", "ip", "site", "anon", "messages", "rag", "rag_ip", "trace", "trace_ip", "embeds",
                                            "voice", "voice_ip", "voice_site"}
    assert all(w.strip().endswith(".") for w in guardrails.LIMIT_WORDS.values())


def test_the_model_is_never_called_over_budget(site, monkeypatch):
    monkeypatch.setattr(guardrails, "VISITOR_TOKENS_DAY", 0)
    called = []
    monkeypatch.setattr(llm, "_create", lambda kw: called.append(kw))
    token = as_visitor("b" * 16)
    try:
        with pytest.raises(hosted.OverLimit, match="today"):
            llm.chat([{"role": "user", "content": "hi"}], model="stub")
    finally:
        hosted.CURRENT.reset(token)
    assert called == []


def test_a_call_counts_its_tokens_and_the_owner_sees_hashes_not_ids(site, monkeypatch):
    class Usage:
        prompt_tokens, completion_tokens, cost = 30, 12, 0.0004

    class Msg:
        content, tool_calls = "hi", None

    class Resp:
        model, usage = "stub-model", Usage()
        choices = [type("C", (), {"message": Msg(), "finish_reason": "stop"})()]

    monkeypatch.setattr(llm, "_create", lambda kw: Resp())
    vid = "c" * 16
    token = as_visitor(vid)
    try:
        llm.chat([{"role": "user", "content": "hi"}], model="stub")
        llm.chat([{"role": "user", "content": "hi"}], model="stub")
    finally:
        hosted.CURRENT.reset(token)
    assert hosted.BUDGET.visitor[vid] == 84 and hosted.BUDGET.ip["1.2.3.4"] == 84 and hosted.BUDGET.site == 84
    raw = hosted.USAGE.read_text(encoding="utf-8")
    assert vid not in raw  # the id is the key to their copy: the file keeps a hash
    [row] = hosted.usage()
    assert row["tokens"] == 84 and row["calls"] == 2 and row["visitors"] == 1 and row["cost"] == pytest.approx(0.0008)
    assert row["models"] == {"stub-model": 84}


def test_after_a_restart_the_sites_budget_goes_on_from_the_file(site, monkeypatch):
    day = hosted._day()
    hosted.USAGE.write_text(json.dumps({day: {"tokens": guardrails.SITE_TOKENS_DAY, "calls": 1, "cost": 0,
                                              "visitors": [], "models": {}}}), encoding="utf-8")
    token = as_visitor("d" * 16)
    try:
        with pytest.raises(hosted.OverLimit) as exc:
            hosted.allow()
    finally:
        hosted.CURRENT.reset(token)
    assert str(exc.value) == guardrails.LIMIT_WORDS["site"]


def test_chat_over_budget_is_a_429_with_the_reason(site, monkeypatch):
    monkeypatch.setattr(guardrails, "VISITOR_TOKENS_DAY", 0)
    c = TestClient(server.app)
    r = c.post("/api/chat", json={"customer_id": "cust_you", "message": "hi"})
    assert r.status_code == 429 and r.json()["detail"] == guardrails.LIMIT_WORDS["visitor"]


def test_messages_twenty_in_ten_minutes_and_two_hundred_a_day(site):
    token = as_visitor("e" * 16)
    try:
        t = 1_000_000.0
        assert all(hosted.messages_ok(t + i) for i in range(guardrails.VISITOR_MESSAGES))
        assert not hosted.messages_ok(t + 30)
        assert hosted.messages_ok(t + guardrails.VISITOR_WINDOW + 30)  # ten minutes on
        sent = guardrails.VISITOR_MESSAGES + 1
        now = t + guardrails.VISITOR_WINDOW + 30
        while sent < guardrails.VISITOR_MESSAGES_DAY:
            now += guardrails.VISITOR_WINDOW / guardrails.VISITOR_MESSAGES + 1
            assert hosted.messages_ok(now)
            sent += 1
        assert not hosted.messages_ok(now + guardrails.VISITOR_WINDOW)  # the day's are spent
        assert hosted.messages_ok(t + 86400 + 60 + guardrails.VISITOR_WINDOW * 30)  # a day on
    finally:
        hosted.CURRENT.reset(token)


def test_another_visitors_messages_dont_count(site):
    for vid in ("f" * 16, "0" * 16):
        token = as_visitor(vid)
        try:
            assert all(hosted.messages_ok(5000.0 + i) for i in range(guardrails.VISITOR_MESSAGES))
        finally:
            hosted.CURRENT.reset(token)


# ---- expiry ------------------------------------------------------------------------------------------------------

def test_a_folder_goes_thirty_days_after_the_last_visit(site):
    now = time.time()
    old, recent = hosted.VISITORS / ("1" * 16), hosted.VISITORS / ("2" * 16)
    for folder, days in ((old, 31), (recent, 29)):
        (folder / "data").mkdir(parents=True)
        (folder / "data" / "carts.json").write_text("{}", encoding="utf-8")
        os.utime(folder, (now - days * 86400, now - days * 86400))
    hosted._switches["1" * 16] = object()
    assert hosted.sweep(now) == ["1" * 16]
    assert not old.exists() and recent.exists()
    assert "1" * 16 not in hosted._switches


def test_a_folder_with_no_file_goes_an_hour_after_the_last_visit(site):
    # A crawler that keeps the cookie across a redirect isn't new on the second request, so the middleware leaves
    # its empty folder; the sweep takes it, and keeps an empty copy visited in the last hour and any with a file.
    now = time.time()
    empty, fresh, kept = (hosted.VISITORS / (c * 16) for c in "345")
    for folder, age in ((empty, 7200), (fresh, 60), (kept, 7200)):
        (folder / "traces").mkdir(parents=True)
        os.utime(folder, (now - age, now - age))
    (kept / "traces" / "t.json").write_text("{}", encoding="utf-8")
    hosted._switches["3" * 16] = object()
    assert hosted.sweep(now) == ["3" * 16]
    assert fresh.exists() and kept.exists()
    assert "3" * 16 in hosted._switches  # switches live in memory, so an empty copy's stay


def test_a_visit_keeps_the_folder(site):
    c = TestClient(server.app)
    c.get("/health"), c.get("/health")
    folder = hosted.VISITORS / visitor_id(c)
    os.utime(folder, (time.time() - 40 * 86400,) * 2)
    c.get("/health")
    assert hosted.sweep() == [] and folder.exists()


# ---- the owner's pages -------------------------------------------------------------------------------------------

def test_the_owners_pages_are_a_404_for_a_student(site, monkeypatch):
    monkeypatch.setenv("OWNER_KEY", "k" * 24)
    c = TestClient(server.app)
    for url in ("/api/owner/usage", "/feedback", "/api/learn/feedback"):
        assert c.get(url).status_code == 404, url
    for url in ("/owner", "/owner?key=wrong"):  # the key form, and nothing the owner sees
        r = c.get(url)
        assert r.status_code == 200 and 'name="key"' in r.text and "What the site costs" not in r.text, url
    wrong = c.post("/owner", data={"key": "wrong"}, follow_redirects=False)
    assert wrong.status_code == 403 and "didn&#39;t open it" in wrong.text and hosted.OWNER_COOKIE not in wrong.cookies


def test_no_owner_key_set_means_nobody(site, monkeypatch):
    monkeypatch.delenv("OWNER_KEY", raising=False)
    c = TestClient(server.app)
    assert c.get("/owner?key=", follow_redirects=False).status_code == 404
    assert not hosted.owner_ok("")


def test_the_key_posted_once_sets_a_cookie_and_never_rides_in_the_address(site, monkeypatch):
    key = "k" * 24
    monkeypatch.setenv("OWNER_KEY", key)
    c = TestClient(server.app)
    r = c.post("/owner", data={"key": key}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/owner"
    raw = r.headers["set-cookie"]
    assert key not in raw and "httponly" in raw.lower()  # a signature of the key, not the key
    page = c.get("/owner")
    assert page.status_code == 200 and "What the site costs" in page.text and 'content="noindex"' in page.text
    assert c.get("/api/owner/usage").json()["hosted"] is True
    assert c.get("/feedback").status_code == 200


def test_every_visit_renews_the_owners_cookie_and_only_the_owners(site, monkeypatch):
    """It ran out 30 days after the key, so the owner's devices were counted again (the owner, 2026-12-20)."""
    key = "k" * 24
    monkeypatch.setenv("OWNER_KEY", key)
    c = TestClient(server.app)
    first = c.post("/owner", data={"key": key}, follow_redirects=False)
    assert sum(h.startswith(hosted.OWNER_COOKIE + "=") for h in first.headers.get_list("set-cookie")) == 1
    later = [h for h in c.get("/shop").headers.get_list("set-cookie") if h.startswith(hosted.OWNER_COOKIE + "=")]
    assert len(later) == 1 and f"Max-Age={hosted.OWNER_DAYS * 86400}" in later[0] and "httponly" in later[0].lower()
    assert hosted.owner_token() in later[0] and key not in later[0]
    student = TestClient(server.app)
    assert not any(h.startswith(hosted.OWNER_COOKIE + "=") for h in student.get("/shop").headers.get_list("set-cookie"))
    student.cookies.set(hosted.OWNER_COOKIE, "forged")
    assert not any(h.startswith(hosted.OWNER_COOKIE + "=") for h in student.get("/shop").headers.get_list("set-cookie"))


def test_a_key_in_the_address_opens_nothing_any_more(site, monkeypatch):
    """/owner?key= put the key in Vercel's request logs and the browser's history (security review, 2026-12-18)."""
    key = "k" * 24
    monkeypatch.setenv("OWNER_KEY", key)
    c = TestClient(server.app)
    r = c.get(f"/owner?key={key}", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/owner" and hosted.OWNER_COOKIE not in r.cookies
    assert c.get("/api/owner/usage").status_code == 404


def test_the_cost_view_shows_tokens_dollars_and_visitors_per_day(site, monkeypatch):
    monkeypatch.setenv("OWNER_KEY", "k" * 24)
    hosted._usage_add("2026-12-07", "a" * 16, tokens=1200, calls=3, cost=0.0123, model="m")
    hosted._usage_add("2026-12-07", "b" * 16, tokens=800, calls=1, cost=0.0077, model="m")
    hosted._usage_add("2026-12-06", "a" * 16, tokens=500, calls=1, cost=0.0, model="m")
    c = TestClient(server.app)
    c.post("/owner", data={"key": "k" * 24})
    data = c.get("/api/owner/usage").json()
    assert [(d["day"], d["visitors"], d["tokens"], d["calls"]) for d in data["days"]] == [
        ("2026-12-07", 2, 2000, 4), ("2026-12-06", 1, 500, 1)]
    html = c.get("/owner").text
    assert "<th scope=\"row\">2026-12-07</th><td>2</td><td>4</td><td>2,000</td><td>$0.02</td>" in html
    assert "not sent" in html  # a day the API sent no cost for isn't shown as $0
    assert "All 2 days" in html


def test_on_a_laptop_the_owner_page_opens_and_says_nothing_is_counted(monkeypatch):
    monkeypatch.setattr(hosted, "HOSTED", False)
    c = TestClient(server.app)
    text = c.get("/owner").text
    assert "This is the laptop app" in text and "HOSTED=1" in text
    assert c.get("/feedback").status_code == 200


def test_hosted_feedback_keeps_each_students_answer(site, monkeypatch, tmp_path):
    from workshop import feedback, learn
    monkeypatch.setattr(feedback, "FILE", tmp_path / "feedback.json")
    unit = learn.UNITS[0][0]
    for vid, face in (("a" * 16, 3), ("b" * 16, 1)):
        token = as_visitor(vid)
        try:
            feedback.save(unit, face, [], "")
        finally:
            hosted.CURRENT.reset(token)
    assert sorted(r["face"] for r in feedback.rows()) == [1, 3]  # the second student didn't replace the first
    assert "a" * 16 not in (tmp_path / "feedback.json").read_text(encoding="utf-8")


def test_hosted_each_student_has_their_own_role(site, monkeypatch, tmp_path):
    from workshop import feedback
    monkeypatch.setattr(feedback, "FILE", tmp_path / "feedback.json")
    for vid, role in (("a" * 16, "Developer"), ("b" * 16, "Student"), ("a" * 16, "Marketing")):
        token = as_visitor(vid)
        try:
            feedback.save_role(role)
        finally:
            hosted.CURRENT.reset(token)
    count = feedback.roles()["count"]
    assert (count["Marketing"], count["Student"], count["Developer"]) == (1, 1, 0)  # a changed pick replaces only theirs
    assert "a" * 16 not in (tmp_path / "feedback.json").read_text(encoding="utf-8")


def test_www_redirects_to_the_bare_domain_at_every_path_and_the_root():
    """www.agentclassroom.dev is one site with the bare domain: a 308 to it, or search sees two copies. Vercel's
    /:path* missed the bare root (www served the home page with a 200, 2026-12-18), so "/" has a rule of its own."""
    rules = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))["redirects"]
    www = [r for r in rules if r.get("has") == [{"type": "host", "value": "www.agentclassroom.dev"}]]
    assert {r["source"] for r in www} == {"/", "/:path*"} and all(r["permanent"] for r in www)
    assert all(r["destination"].startswith("https://agentclassroom.dev/") for r in www)


# ---- security headers and the API map ------------------------------------------------------------------------------

def test_every_answer_carries_the_security_headers(site):
    """Security review, 2026-12-18: only HSTS (from Vercel) was sent, so another site could frame the course."""
    c = TestClient(server.app)
    for url in ("/", "/shop", "/units", "/api/me", "/static/style.css"):
        h = c.get(url).headers
        assert h["x-content-type-options"] == "nosniff", url
        assert "frame-ancestors 'self'" in h["content-security-policy"] and h["x-frame-options"] == "SAMEORIGIN", url
        assert "camera=()" in h["permissions-policy"] and h["referrer-policy"] == "strict-origin-when-cross-origin", url


def test_the_roi_calculator_embed_may_sit_in_another_sites_frame(site):
    h = TestClient(server.app).get("/tools/roi/embed").headers
    assert "frame-ancestors" not in h["content-security-policy"] and "x-frame-options" not in h


def test_a_laptop_may_be_framed_and_the_hosted_site_lists_no_api_map():
    assert "frame-ancestors" not in server.security_headers("/", hosted_site=False)["Content-Security-Policy"]
    src = (ROOT / "server.py").read_text(encoding="utf-8")
    assert '{"docs_url": None, "redoc_url": None, "openapi_url": None} if hosted.HOSTED' in src
