"""The hosted site on Vercel (agent/cloud.py, docs/HOSTED.md): several short-lived server copies, none with a disk
that lasts, so a student's copy, the day's counts, the Run buttons' runs and Sign in with Google go through Supabase.

These tests never reach Supabase: FakeCloud stands in for it, in memory, with the same functions agent/hosted.sql
defines. Two server copies are two folders (`instance`): what one saves, the other must find."""
import threading
import time
from pathlib import Path
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

import server
from agent import accounts, cloud, guardrails, hosted
from workshop import feedback, runs


PHOTO = "https://lh3.googleusercontent.com/a/ACg8ocRiley=s96-c"  # what Google gives as a profile photo


class FakeCloud:
    """Supabase's tables and agent/hosted.sql's functions, in memory, behind agent/cloud.py's own functions."""

    def __init__(self):
        self.t = {"visitors": [], "visitor_files": [], "counts": [], "eval_runs": [], "feedback": []}
        self.users = {}  # id_token -> the user Supabase Auth would give back
        self.traded = []  # each code traded with Google: (redirect_uri, client id, client secret)
        self.photos = []  # each Google photo fetched for a browser
        self.calls = []
        self.turns = {}  # visitor -> (holder, until): the turns table
        self.mail = {}  # email -> (code, link token): the sign-in emails Supabase sent
        self.lock = threading.Lock()

    @staticmethod
    def _match(row, filters):
        for col, f in filters.items():
            if col in ("select", "order"):
                continue
            op, _, want = f.partition(".")
            have = row.get(col)
            if op == "eq" and str(have) != want:
                return False
            if op == "in" and str(have) not in [w.strip('"') for w in want.strip("()").split(",")]:
                return False
            if op == "gte" and not str(have) >= want:
                return False
        return True

    def select(self, table, **filters):
        self.calls.append(("select", table))
        rows = [dict(r) for r in self.t[table] if self._match(r, filters)]
        if "select" in filters:
            rows = [{k: r.get(k) for k in filters["select"].split(",")} for r in rows]
        return rows

    def upsert(self, table, rows, on_conflict=""):
        keys = on_conflict.split(",") if on_conflict else []
        for row in rows if isinstance(rows, list) else [rows]:
            old = next((r for r in self.t[table] if keys and all(r.get(k) == row.get(k) for k in keys)), None)
            if old:
                old.update(row)
            else:
                self.t[table].append({"version": 0, "user_id": None, **row} if table == "visitors" else dict(row))

    def update(self, table, values, **filters):
        for r in self.t[table]:
            if self._match(r, filters):
                r.update(values)

    def delete(self, table, **filters):
        self.t[table] = [r for r in self.t[table] if not self._match(r, filters)]

    def _bump(self, day, kind, who, n):
        row = next((r for r in self.t["counts"] if (r["day"], r["kind"], r["who"]) == (day, kind, who)), None)
        if row is None:
            row = {"day": day, "kind": kind, "who": who, "n": 0}
            self.t["counts"].append(row)
        row["n"] += n
        return row["n"]

    def rpc(self, name, **a):
        self.calls.append(("rpc", name))
        if name == "bump":
            return self._bump(a["p_day"], a["p_kind"], a["p_who"], a["p_n"])
        if name == "spend":
            for kind, who in (("tokens", ""), ("tokens:ip", a["p_ip"]), ("tokens:visitor", a["p_visitor"])):
                self._bump(a["p_day"], kind, who, a["p_tokens"])
            self._bump(a["p_day"], "calls", "", 1)
            self._bump(a["p_day"], "cost", "", a["p_micro"])
            if a["p_model"]:
                self._bump(a["p_day"], "model", a["p_model"], a["p_tokens"])
            return None
        if name == "take_run":
            n = {(r["kind"], r["who"]): r["n"] for r in self.t["counts"] if r["day"] == a["p_day"]}
            if n.get((a["p_kind"] + ":visitor", a["p_visitor"]), 0) >= a["p_max_visitor"]:
                return "visitor"
            if n.get((a["p_kind"] + ":ip", a["p_ip"]), 0) >= a["p_max_ip"]:
                return "ip"
            self._bump(a["p_day"], a["p_kind"] + ":visitor", a["p_visitor"], 1)
            self._bump(a["p_day"], a["p_kind"] + ":ip", a["p_ip"], 1)
            return ""
        if name == "next_version":
            row = next((r for r in self.t["visitors"] if r["id"] == a["p_id"]), None)
            if row is None:
                row = {"id": a["p_id"], "version": 0, "user_id": None}
                self.t["visitors"].append(row)
            row["version"] += 1
            return [{"version": row["version"], "was": row["version"] - 1}]
        if name == "sweep":
            return 0
        if name == "take_turn":
            with self.lock:
                t = self.turns.get(a["p_visitor"])
                if t and t[0] != a["p_holder"] and t[1] > time.time():
                    return False
                self.turns[a["p_visitor"]] = (a["p_holder"], time.time() + a["p_secs"])
                return True
        if name == "end_turn":
            with self.lock:
                if self.turns.get(a["p_visitor"], ("",))[0] == a["p_holder"]:
                    del self.turns[a["p_visitor"]]
            return None
        raise AssertionError(f"no function {name}")

    def google_code(self, code, redirect_uri, client_id, client_secret):
        """Google's code flow: here a code is the id_token it trades for, if Google knows it."""
        self.traded.append((redirect_uri, client_id, client_secret))
        if code not in self.users:
            raise cloud.CloudError("invalid_grant")
        return code

    def photo_bytes(self, url):
        self.photos.append(url)
        return b"\x89PNG-photo", "image/png"

    def google_user(self, id_token, nonce):
        user = self.users.get(id_token)
        if not user or user["nonce"] != nonce:
            raise cloud.CloudError("bad token")
        return {"id": user["id"], "email": user["email"],
                "user_metadata": {"full_name": user["name"], "avatar_url": user.get("picture", PHOTO)}}

    def email_code(self, email):
        """Supabase Auth's email: a code and the link's token for this address (the account comes with them)."""
        self.mail[email] = ("482913", f"hash-{abs(hash(email)) % 10**12:012d}")
        self.users.setdefault("email:" + email, {"id": "u-" + email, "email": email})

    def email_user(self, email="", code="", token_hash=""):
        for addr, (c, h) in self.mail.items():
            if (token_hash and token_hash == h) or (not token_hash and addr == email and code == c):
                del self.mail[addr]  # once
                return self.users["email:" + addr]
        raise cloud.CloudError("bad code")

    def files(self, vid):
        return {r["path"]: r["body"] for r in self.t["visitor_files"] if r["visitor"] == vid}


@pytest.fixture
def fake(tmp_path, monkeypatch):
    """The hosted site in cloud mode, on FakeCloud, with this test's own folders."""
    f = FakeCloud()
    monkeypatch.setattr(hosted, "HOSTED", True)
    monkeypatch.setattr(hosted, "ROOT", tmp_path)
    monkeypatch.setattr(hosted, "VISITORS", tmp_path / "copy-a")
    monkeypatch.setattr(accounts, "PROGRESS", tmp_path / "data" / "course-progress.json")  # inside this test's repo
    monkeypatch.setattr(hosted, "_switches", {})
    monkeypatch.setattr(hosted, "_seen", {})
    monkeypatch.setattr(hosted, "_last_sweep", [time.time()])
    monkeypatch.setattr(cloud, "on", lambda: True)
    for name in ("select", "upsert", "update", "delete", "rpc", "google_code", "google_user", "email_code", "email_user", "photo_bytes"):
        monkeypatch.setattr(cloud, name, getattr(f, name))
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "test-client.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "test-secret")
    monkeypatch.setenv("SITE_URL", "https://agentclassroom.dev")
    monkeypatch.delenv("TRUST_PROXY", raising=False)
    return f


def instance(name: str, tmp_path, monkeypatch):
    """Switch which server copy answers: each has its own folder, as each Vercel instance has its own /tmp."""
    monkeypatch.setattr(hosted, "VISITORS", tmp_path / name)


def vid(client) -> str:
    return hosted.verify(client.cookies.get(hosted.COOKIE))


# ---- a copy that follows the student from one server copy to another ------------------------------------------------

def test_what_one_server_copy_saves_the_next_one_finds(fake, tmp_path, monkeypatch):
    c = TestClient(server.app)
    c.get("/health")
    me = vid(c)
    assert c.post("/api/learn/article/returns-and-refunds", json={"text": "---\ntitle: Mine\n---\nA new line.\n"}).status_code == 200
    saved = fake.files(me)
    assert any(p.endswith("returns-and-refunds.md") for p in saved), saved
    instance("copy-b", tmp_path, monkeypatch)  # the next request lands on another server copy, with an empty /tmp
    got = c.get("/api/learn/article/returns-and-refunds").json()
    assert got["mine"] and "A new line." in got["text"]


def test_a_server_copy_fetches_again_when_another_changed_the_copy(fake, tmp_path, monkeypatch):
    c = TestClient(server.app)
    c.get("/health")
    put = lambda text: c.post("/api/learn/article/returns-and-refunds", json={"text": f"---\ntitle: T\n---\n{text}\n"})
    put("First.")
    instance("copy-b", tmp_path, monkeypatch)
    put("Second, saved on copy B.")
    instance("copy-a", tmp_path, monkeypatch)  # copy A still holds "First." in its /tmp, an older version
    assert "Second, saved on copy B." in c.get("/api/learn/article/returns-and-refunds").json()["text"]


def test_a_streamed_chat_is_saved_before_its_answer_arrives(fake, tmp_path, monkeypatch):
    # The stream's first line goes out while Penny still works (server.py, live()). The copy must be saved after her
    # turn, not when the first line went, and before the answer: then the next server copy finds the chat.
    import json
    from agent import llm
    monkeypatch.setattr(server, "SWITCHES", server.Switches())
    replies = iter([{"tool_calls": [{"id": "c1", "name": "list_my_orders", "arguments": "{}"}], "content": ""},
                    {"tool_calls": [], "content": "Your kettle is on its way."}])
    monkeypatch.setattr(llm, "chat", lambda messages, tools=None, model="": {
        "model": "fake", "finish_reason": "stop", "input_tokens": 1, "output_tokens": 1, "latency_ms": 0, **next(replies)})
    c = TestClient(server.app)
    c.get("/health")
    with c.stream("POST", "/api/chat", json={"message": "Where is my kettle?", "customer_id": "cust_you", "stream": True}) as r:
        lines = r.iter_lines()
        first = json.loads(next(lines))
        ending = [json.loads(x) for x in lines if x.strip()]
    assert first == {"step": "list_my_orders"} and ending[-1]["done"]["answer"] == "Your kettle is on its way."
    saved = {p: b for p, b in fake.files(vid(c)).items() if p.endswith("conversations.json")}
    assert saved and "Your kettle is on its way." in json.dumps(saved), "the chat as it ended, in the saved copy"
    instance("copy-b", tmp_path, monkeypatch)  # the next request lands on another server copy
    cid = ending[-1]["done"]["conversation_id"]
    assert c.get(f"/api/chat/{cid}/updates", params={"customer_id": "cust_you"}).status_code == 200, "copy B knows the chat"


def test_a_request_that_only_reads_saves_nothing(fake):
    c = TestClient(server.app)
    c.get("/health")
    c.get("/health")
    assert fake.t["visitor_files"] == [] and fake.t["visitors"] == []  # a crawler leaves nothing behind


def test_a_deleted_file_is_deleted_in_the_saved_copy_too(fake):
    c = TestClient(server.app)
    c.get("/health")
    c.post("/api/learn/article/returns-and-refunds", json={"text": "---\ntitle: T\n---\nMine.\n"})
    c.delete("/api/learn/article/returns-and-refunds")
    assert not any(p.endswith("returns-and-refunds.md") for p in fake.files(vid(c)))


def checks(fake) -> int:
    return fake.calls.count(("select", "visitors"))


def test_a_page_soon_after_a_check_skips_the_next_one(fake):
    # The version check is a trip to Supabase on every page and its API calls: 50 ms of 205 (2026-12-20).
    c = TestClient(server.app)
    c.get("/health")
    c.post("/api/learn/article/returns-and-refunds", json={"text": "---\ntitle: T\n---\nMine.\n"})
    assert c.cookies.get(hosted.HINT), "a save leaves what it saw"
    n = checks(fake)
    assert "Mine." in c.get("/api/learn/article/returns-and-refunds").json()["text"]
    c.get("/health")
    assert checks(fake) == n, "two GETs, no check"
    c.post("/api/learn/article/returns-and-refunds", json={"text": "---\ntitle: T\n---\nAgain.\n"})
    assert checks(fake) > n, "a write always checks"


def test_a_visitor_with_nothing_saved_skips_the_check_until_they_save(fake, tmp_path, monkeypatch):
    # Most visitors save nothing for a while, and each of their pages asked Supabase for a copy that isn't there.
    c = TestClient(server.app)
    c.get("/health")
    c.get("/health")  # checks: no saved copy, and says so
    assert c.cookies.get(hosted.HINT).startswith(hosted.NONE + ".")
    n = checks(fake)
    c.get("/health")
    assert checks(fake) == n, "no copy, no check"
    instance("copy-b", tmp_path, monkeypatch)
    c.post("/api/learn/article/returns-and-refunds", json={"text": "---\ntitle: T\n---\nFirst save.\n"})
    assert not c.cookies.get(hosted.HINT).startswith(hosted.NONE + "."), "the first save names its version"
    instance("copy-a", tmp_path, monkeypatch)
    assert "First save." in c.get("/api/learn/article/returns-and-refunds").json()["text"]


def test_a_save_that_failed_leaves_no_hint(fake, monkeypatch):
    c = TestClient(server.app)
    c.get("/health")
    c.post("/api/learn/article/returns-and-refunds", json={"text": "---\ntitle: T\n---\nMine.\n"})
    assert c.cookies.get(hosted.HINT)
    def down(*a, **k):
        raise cloud.CloudError("down")
    monkeypatch.setattr(cloud, "upsert", down)
    c.post("/api/learn/article/returns-and-refunds", json={"text": "---\ntitle: T\n---\nNot saved.\n"})
    assert not c.cookies.get(hosted.HINT)


def test_a_change_from_this_browser_shows_on_every_server_copy_at_once(fake, tmp_path, monkeypatch):
    c = TestClient(server.app)
    c.get("/health")
    put = lambda text: c.post("/api/learn/article/returns-and-refunds", json={"text": f"---\ntitle: T\n---\n{text}\n"})
    put("First.")
    c.get("/api/learn/article/returns-and-refunds")  # copy A holds version 1, and the hint names it
    instance("copy-b", tmp_path, monkeypatch)
    put("Second, saved on copy B.")  # the hint moves on to version 2
    instance("copy-a", tmp_path, monkeypatch)
    assert "Second, saved on copy B." in c.get("/api/learn/article/returns-and-refunds").json()["text"]


def test_a_change_from_another_device_shows_once_the_hint_is_old(fake, tmp_path, monkeypatch):
    c = TestClient(server.app)
    c.get("/health")
    c.post("/api/learn/article/returns-and-refunds", json={"text": "---\ntitle: T\n---\nFirst.\n"})
    me, folder = vid(c), hosted.VISITORS / vid(c)
    hint = c.cookies.get(hosted.HINT)
    row = next(v for v in fake.t["visitors"] if v["id"] == me)
    row["version"] += 1  # another device saved meanwhile
    next(f for f in fake.t["visitor_files"] if f["visitor"] == me and f["path"].endswith("returns-and-refunds.md"))["body"] = "---\ntitle: T\n---\nFrom the phone.\n"
    req = type("R", (), {"method": "GET", "cookies": {hosted.HINT: hint}})()
    at = int(hint.split(".")[1])
    assert hosted.hinted(req, me, folder, now=at + hosted.HINT_SECS)
    assert not hosted.hinted(req, me, folder, now=at + hosted.HINT_SECS + 1)
    monkeypatch.setattr(hosted.time, "time", lambda: at + hosted.HINT_SECS + 1)
    assert "From the phone." in c.get("/api/learn/article/returns-and-refunds").json()["text"]


def test_a_hint_counts_only_for_its_own_copy_and_a_get(fake):
    c = TestClient(server.app)
    c.get("/health")
    c.post("/api/learn/article/returns-and-refunds", json={"text": "---\ntitle: T\n---\nMine.\n"})
    me, folder, hint = vid(c), hosted.VISITORS / vid(c), c.cookies.get(hosted.HINT)
    req = lambda method, h: type("R", (), {"method": method, "cookies": {hosted.HINT: h}})()
    assert hosted.hinted(req("GET", hint), me, folder)
    assert not hosted.hinted(req("POST", hint), me, folder)
    assert not hosted.hinted(req("GET", hint), "b" * 16, folder), "another visitor's"
    v, at, who = hint.split(".")
    assert not hosted.hinted(req("GET", f"{int(v) - 1}.{at}.{who}"), me, folder), "an older version than this copy holds"
    assert not hosted.hinted(req("GET", "junk"), me, folder)


def test_a_streamed_chat_takes_the_hint_away(fake, monkeypatch):
    from agent import llm
    monkeypatch.setattr(server, "SWITCHES", server.Switches())
    monkeypatch.setattr(llm, "chat", lambda messages, tools=None, model="": {
        "model": "fake", "finish_reason": "stop", "input_tokens": 1, "output_tokens": 1, "latency_ms": 0,
        "tool_calls": [], "content": "Hello."})
    c = TestClient(server.app)
    c.get("/health")
    c.post("/api/learn/article/returns-and-refunds", json={"text": "---\ntitle: T\n---\nMine.\n"})
    assert c.cookies.get(hosted.HINT)
    with c.stream("POST", "/api/chat", json={"message": "Hi", "customer_id": "cust_you", "stream": True}) as r:
        list(r.iter_lines())
    assert not c.cookies.get(hosted.HINT), "it saved after its headers went: the next page checks"
    assert c.cookies.get(hosted.WROTE).strip('"') == hosted.UNSURE, "and a read that answers late can't say otherwise"
    c.get("/health")  # checks, and leaves a hint
    n = checks(fake)
    c.get("/health")
    assert checks(fake) == n + 1


ART = "/api/learn/article/returns-and-refunds"


def together(cookies, *calls, start_apart=0.05):
    """Requests that overlap on one server copy, as a page's own calls do: [(method, path, json)], in order, each a moment
    after the one before. Returns their answers. One event loop, as in production (TestClient runs one each)."""
    import asyncio
    import httpx
    async def go():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://testserver", cookies=cookies) as c:
            async def one(i, method, path, body):
                await asyncio.sleep(i * start_apart)
                return await c.request(method, path, json=body)
            return await asyncio.gather(*(one(i, *call) for i, call in enumerate(calls)))
    return asyncio.run(go())


def slow_fetch(fake, monkeypatch, secs=0.4):
    """Fetching a copy's files takes a while, as it does from the database."""
    def select(table, **filters):
        if table == "visitor_files":
            time.sleep(secs)
        return fake.select(table, **filters)
    monkeypatch.setattr(cloud, "select", select)


def test_a_page_whose_calls_come_together_waits_for_the_copy(fake, tmp_path, monkeypatch):
    # The first call fetched the copy; the second saw "one is running, so its folder is the newest" and read a folder
    # still empty: checkout said the cart was empty, 3 of 16 times on the live site (2026-12-23).
    c = TestClient(server.app)
    c.get("/health")
    c.post("/api/cart/add", json={"customer_id": "cust_you", "product": "Gooseneck Electric Kettle", "option": "White", "quantity": 1})
    me = {hosted.COOKIE: c.cookies.get(hosted.COOKIE)}
    slow_fetch(fake, monkeypatch)
    instance("copy-b", tmp_path, monkeypatch)
    got = together(me, *[("GET", "/api/cart?customer_id=cust_you", None)] * 3)
    assert [len(r.json()["items"]) for r in got] == [1, 1, 1]
    instance("copy-c", tmp_path, monkeypatch)
    _, placed = together(me, ("GET", "/api/cart?customer_id=cust_you", None), ("POST", "/api/checkout", {"customer_id": "cust_you"}))
    assert placed.json()["placed"], placed.json()
    assert "placed_orders.json" in " ".join(fake.files(vid(c)))
    instance("copy-d", tmp_path, monkeypatch)
    assert placed.json()["order"]["id"] in c.get("/api/crm/customers/cust_you").text, "and the CRM shows it"


def test_a_stale_copy_is_fetched_even_while_a_read_runs_on_it(fake, tmp_path, monkeypatch):
    c = TestClient(server.app)
    c.get("/health")
    put = lambda text: c.post(ART, json={"text": f"---\ntitle: T\n---\n{text}\n"})
    put("First.")
    instance("copy-b", tmp_path, monkeypatch)
    put("Second.")
    instance("copy-a", tmp_path, monkeypatch)
    me = {hosted.COOKIE: c.cookies.get(hosted.COOKIE)}
    monkeypatch.setitem(hosted._inflight, vid(c), 1)  # a read that began before "Second." is still answering here
    import asyncio
    real = asyncio.sleep
    async def sleep(secs):  # it ends while the next one waits
        hosted._inflight.pop(vid(c), None)
        await real(0)
    monkeypatch.setattr(hosted.asyncio, "sleep", sleep)
    import httpx
    async def go():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://testserver", cookies=me) as h:
            return await h.get(ART)
    assert "Second." in asyncio.run(go()).json()["text"]


def test_a_read_that_answers_late_cannot_bring_the_old_copy_back(fake, tmp_path, monkeypatch):
    # A GET that began before a change can answer after it: its hint, "you saw version 1", lands on top of the change's.
    c = TestClient(server.app)
    c.get("/health")
    put = lambda text: c.post(ART, json={"text": f"---\ntitle: T\n---\n{text}\n"})
    put("First.")
    late = c.cookies.get(hosted.HINT)
    instance("copy-b", tmp_path, monkeypatch)
    put("Second.")
    domain = next(k.domain for k in c.cookies.jar if k.name == hosted.HINT)
    c.cookies.set(hosted.HINT, late, domain=domain, path="/")
    instance("copy-a", tmp_path, monkeypatch)
    assert "Second." in c.get(ART).json()["text"]


def test_no_request_is_left_counted_as_running(fake, monkeypatch):
    # One left behind would make every later fetch here wait for it.
    c = TestClient(server.app, raise_server_exceptions=False)
    c.get("/health")
    c.post(ART, json={"text": "---\ntitle: T\n---\nMine.\n"})
    c.get("/nowhere")
    monkeypatch.setattr(hosted, "snapshot", lambda folder: 1 / 0)
    c.get("/health")
    assert not hosted._inflight and not hosted._long and not hosted._catching


def test_the_day_is_the_stores_on_the_hosted_site(fake, monkeypatch):
    # The server's clock is UTC: at 6:58 p.m. on Dec 23 in Seattle the kettle was scanned on Dec 24 (the owner, 2026-12-23).
    from agent import tools
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            at = datetime(2026, 12, 24, 2, 58, tzinfo=timezone.utc)
            return at.astimezone(tz) if tz else at.replace(tzinfo=None)
    monkeypatch.setattr(tools, "datetime", Clock)
    assert tools.store_today().isoformat() == "2026-12-23"
    assert tools.tracking({"carrier": "UPS", "number": "1", "events": [{"days_ago": 0, "status": "In transit", "place": "Tacoma, WA"}]})["scans"][0]["date"] == "2026-12-23"
    monkeypatch.setattr(hosted, "HOSTED", False)
    assert tools.store_today().isoformat() == "2026-12-24", "on your computer, your own clock"


def test_a_saved_path_that_leaves_the_folder_is_never_written(fake, tmp_path):
    fake.t["visitors"].append({"id": "a" * 16, "version": 3, "user_id": None})
    fake.t["visitor_files"].append({"visitor": "a" * 16, "path": "../../escaped.txt", "body": "no"})
    hosted.pull("a" * 16, hosted.VISITORS / ("a" * 16))
    assert not (tmp_path / "escaped.txt").exists()


def test_switches_saved_on_one_server_copy_hold_on_another(fake, tmp_path, monkeypatch):
    c = TestClient(server.app)
    c.get("/health")
    assert c.post("/api/config", json={"tools": False}).status_code == 200
    instance("copy-b", tmp_path, monkeypatch)
    assert c.get("/api/config").json()["switches"]["tools"] is False


# ---- the day's counts, shared by every server copy ------------------------------------------------------------------

def test_spending_counts_in_the_database_and_the_site_budget_stops_everyone(fake, monkeypatch):
    token = hosted.CURRENT.set(hosted.Visitor("b" * 16, "5.6.7.8", hosted.VISITORS / ("b" * 16)))
    try:
        hosted.allow()
        hosted.spend(1200, "openai/gpt-6-luna", 0.0004)
        day = hosted._day()
        n = {(r["kind"], r["who"]): r["n"] for r in fake.t["counts"] if r["day"] == day}
        assert n[("tokens", "")] == 1200 and n[("calls", "")] == 1 and n[("cost", "")] == 400
        assert n[("tokens:visitor", hosted.hashed("b" * 16))] == 1200
        assert "b" * 16 not in str(fake.t["counts"]) and "5.6.7.8" not in str(fake.t["counts"])  # hashed, never raw
        hosted.spend(guardrails.SITE_TOKENS_DAY, "", 0)
        with pytest.raises(hosted.OverLimit):
            hosted.allow()
    finally:
        hosted.CURRENT.reset(token)


def test_guests_share_only_part_of_the_day_so_signed_in_students_keep_theirs(fake, monkeypatch):
    """A script that changes its address and cookie each time is a new guest each time: guests together stop at
    ANON_TOKENS_DAY, and a signed-in student goes on (security review, 2026-12-18)."""
    monkeypatch.setattr(hosted, "_signed", {})
    guest, member = hosted.Visitor("e" * 16, "3.3.3.3", hosted.VISITORS / ("e" * 16)), \
        hosted.Visitor("f" * 16, "4.4.4.4", hosted.VISITORS / ("f" * 16))
    fake.t["visitors"] += [{"id": "e" * 16, "version": 0, "user_id": None}, {"id": "f" * 16, "version": 0, "user_id": "u-9"}]
    day = hosted._day()
    for v, tokens in ((member, 500), (guest, guardrails.ANON_TOKENS_DAY)):
        token = hosted.CURRENT.set(v)
        try:
            hosted.allow()
            hosted.spend(tokens, "m", 0)
        finally:
            hosted.CURRENT.reset(token)
    n = {(r["kind"], r["who"]): r["n"] for r in fake.t["counts"] if r["day"] == day}
    assert n[("tokens:anon", "")] == guardrails.ANON_TOKENS_DAY, "only the guest's tokens count as a guest's"
    other = hosted.Visitor("9" * 16, "8.8.8.8", hosted.VISITORS / ("9" * 16))  # a new address, a new cookie
    token = hosted.CURRENT.set(other)
    try:
        with pytest.raises(hosted.OverLimit, match="Sign in"):
            hosted.allow()
    finally:
        hosted.CURRENT.reset(token)
    token = hosted.CURRENT.set(member)
    try:
        hosted.allow()  # signed in: the guests' share doesn't stop them
    finally:
        hosted.CURRENT.reset(token)
    assert guardrails.ANON_TOKENS_DAY < guardrails.SITE_TOKENS_DAY


def test_signing_in_counts_at_once_not_a_minute_later(fake, monkeypatch):
    monkeypatch.setattr(hosted, "_signed", {})
    c = TestClient(server.app)
    c.get("/health")
    v = hosted.Visitor(vid(c), "1.2.3.4", hosted.VISITORS / vid(c))
    assert hosted.signed_in(v) is False
    signed_in(c, fake)
    assert hosted.signed_in(hosted.Visitor(vid(c), "1.2.3.4", hosted.VISITORS / vid(c))) is True


def test_when_the_database_is_down_no_model_call_goes_ahead(fake, monkeypatch):
    def down(*a, **k):
        raise cloud.CloudError("down")
    monkeypatch.setattr(cloud, "select", down)
    token = hosted.CURRENT.set(hosted.Visitor("c" * 16, "1.1.1.1", hosted.VISITORS / ("c" * 16)))
    try:
        with pytest.raises(hosted.OverLimit):
            hosted.allow()
    finally:
        hosted.CURRENT.reset(token)


def test_live_runs_are_taken_once_each_and_refunded(fake, monkeypatch):
    monkeypatch.setattr(guardrails, "RAG_RUNS_DAY", 2)
    token = hosted.CURRENT.set(hosted.Visitor("d" * 16, "2.2.2.2", hosted.VISITORS / ("d" * 16)))
    try:
        assert hosted.rag_runs_left() == 2
        hosted.rag_run(), hosted.rag_run()
        with pytest.raises(hosted.OverLimit):
            hosted.rag_run()
        hosted.rag_refund()
        assert hosted.rag_runs_left() == 1
    finally:
        hosted.CURRENT.reset(token)


def test_the_owner_numbers_come_from_the_counts(fake):
    token = hosted.CURRENT.set(hosted.Visitor("e" * 16, "3.3.3.3", hosted.VISITORS / ("e" * 16)))
    try:
        hosted.spend(500, "openai/gpt-6-luna", 0.001)
    finally:
        hosted.CURRENT.reset(token)
    today = hosted.usage(30)[0]
    assert today["tokens"] == 500 and today["calls"] == 1 and today["visitors"] == 1
    assert today["cost"] == 0.001 and today["models"] == {"openai/gpt-6-luna": 500}


def test_unit_feedback_is_a_row_per_student(fake):
    token = hosted.CURRENT.set(hosted.Visitor("f" * 16, "4.4.4.4", hosted.VISITORS / ("f" * 16)))
    try:
        feedback.save("prompt", 3, ["Clear"], "Nice")
    finally:
        hosted.CURRENT.reset(token)
    (key, answer), = feedback.load().items()
    assert key.startswith("prompt/") and answer["face"] == 3


# ---- the Run buttons: one request runs it, any server copy reports on it --------------------------------------------

def test_a_run_saves_its_progress_and_the_page_can_follow_it_from_another_copy(fake, tmp_path, monkeypatch):
    def work(job, p):
        job["done"] = 1
        runs._save(job)
        instance("copy-b", tmp_path, monkeypatch)  # the page's poll lands on another server copy, mid-run
        seen = c.get(f"/api/learn/evals/{job['id']}").json()
        assert seen["state"] == "running" and seen["done"] == 1
        job.update(state="done", passed=3, total=3, cases=[])
        runs._save(job)
    monkeypatch.setattr(runs, "_work", work)
    monkeypatch.setattr(runs, "presets", lambda: {})
    monkeypatch.setattr(runs, "plan", lambda preset, line: {"preset": preset, "line": line, "label": "Guardrails",
                                                            "chats": 3, "switches": hosted.Switches()})
    monkeypatch.setattr(runs.LLM, "model", "m"), monkeypatch.setattr(runs.LLM, "base_url", "http://x")
    c = TestClient(server.app)
    c.get("/health")
    ended = c.post("/api/learn/evals", json={"preset": "guardrails", "id": "0123456789"}).json()
    assert ended["id"] == "0123456789" and ended["state"] == "done"
    assert c.get("/api/learn/evals").json()["last"]["guardrails"]["passed"] == 3


def test_a_run_nobody_saved_for_two_minutes_is_over(fake):
    old = datetime.fromtimestamp(time.time() - runs.STALE - 5, timezone.utc).isoformat()
    fake.t["eval_runs"].append({"id": "aaaaaaaaaa", "owner": "o", "state": "running", "updated_at": old,
                                "data": {"id": "aaaaaaaaaa", "state": "running", "preset": "bosses", "line": "in", "started": 0}})
    (job,) = runs._saved_runs("o")
    assert job["state"] == "failed"


# ---- Sign in with Google -------------------------------------------------------------------------------------------

def signed_in(c, fake, token="tok-1", user="u-1"):
    """Start a sign-in, then come back from Google with a code (that trades for an id_token) for `user`."""
    token = token.ljust(24, "x")
    r = c.get("/auth/google/start", params={"next": "/learn/llm"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("https://accounts.google.com/")
    sealed = accounts._open(c.cookies.get(accounts.COOKIE))
    fake.users[token] = {"id": user, "email": "riley@example.com", "name": "Riley Park", "nonce": sealed["nonce"]}
    return c.get("/auth/google", params={"code": token, "state": sealed["state"], "iss": "https://accounts.google.com"},
                 follow_redirects=False)


def test_google_is_asked_with_the_nonce_hash_and_our_own_return_address(fake):
    c = TestClient(server.app)
    c.get("/health")
    loc = c.get("/auth/google/start", follow_redirects=False).headers["location"]
    sealed = accounts._open(c.cookies.get(accounts.COOKIE))
    # Google's code flow: a one-time code comes back, never the id_token, which in the address made Chrome say
    # "Dangerous site" (2026-12-19)
    assert "redirect_uri=https%3A%2F%2Fagentclassroom.dev%2Fauth%2Fgoogle" in loc and "response_type=code" in loc
    assert sealed["nonce"] not in loc  # only its hash goes to Google; Supabase gets the nonce itself


def test_no_sign_in_without_the_client_secret(fake, monkeypatch):
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_SECRET")
    c = TestClient(server.app)
    assert c.get("/api/me").json()["offered"] is False and c.get("/auth/google/start", follow_redirects=False).status_code == 404


def test_coming_back_from_google_trades_the_code_with_our_secret_and_goes_on(fake, monkeypatch):
    from agent import telemetry
    said = []
    monkeypatch.setattr(telemetry, "record", lambda name, request, **kw: said.append(name))
    c = TestClient(server.app)
    c.get("/health")
    r = signed_in(c, fake)
    assert said == ["signin"]  # the usage report counts it, as it did when the page posted the token
    assert r.status_code == 303 and r.headers["location"] == "/learn/llm" and r.headers["referrer-policy"] == "no-referrer"
    assert fake.traded == [("https://agentclassroom.dev/auth/google", "test-client.apps.googleusercontent.com", "test-secret")]
    assert accounts.COOKIE not in c.cookies  # the sign-in's cookie is spent
    assert c.post("/api/auth/google", json={"id_token": "x" * 30, "state": "s"}).status_code in (404, 405)  # the old way is gone


def test_signing_in_makes_this_copy_the_accounts(fake):
    c = TestClient(server.app)
    c.get("/health")
    me = vid(c)
    r = signed_in(c, fake)
    assert r.status_code == 303 and r.headers["location"] == "/learn/llm"
    assert c.get("/api/me").json() == {"offered": True, "signed_in": True, "email": "riley@example.com", "name": "Riley Park",
                                       "google_name": "Riley Park", "picture": PHOTO}
    assert next(v for v in fake.t["visitors"] if v["id"] == me)["user_id"] == "u-1"


def test_another_browser_signs_in_to_the_same_copy_and_progress(fake):
    a = TestClient(server.app)
    a.get("/health")
    signed_in(a, fake, "tok-a")
    assert a.put("/api/me/progress", json={"keys": {"learn.done.llm": '{"got":3,"of":3}', "site.skin": "dark"}}).json() == {"saved": 1}
    b = TestClient(server.app)
    b.get("/health")
    assert vid(b) != vid(a)
    signed_in(b, fake, "tok-b")
    assert vid(b) == vid(a)  # the second browser now holds the account's copy
    assert b.get("/api/me/progress").json()["keys"] == {"learn.done.llm": '{"got":3,"of":3}'}  # only course keys are kept


def test_a_sign_in_with_the_wrong_state_or_a_bad_code_or_a_no_is_refused(fake):
    c = TestClient(server.app)
    c.get("/health")
    back = lambda **q: c.get("/auth/google", params=q, follow_redirects=False).headers["location"]
    c.get("/auth/google/start", follow_redirects=False)
    sealed = accounts._open(c.cookies.get(accounts.COOKIE))
    assert back(code="x" * 30, state="not-the-state") == "/signin?error=stale"
    c.get("/auth/google/start", follow_redirects=False)
    sealed = accounts._open(c.cookies.get(accounts.COOKIE))
    assert back(code="x" * 30, state=sealed["state"]) == "/signin?error=failed"  # Google won't trade it
    c.get("/auth/google/start", follow_redirects=False)
    assert back(error="access_denied") == "/signin?error=cancelled"
    assert c.get("/api/me").json()["signed_in"] is False


def test_signing_out_starts_a_fresh_copy_and_the_account_keeps_its_own(fake):
    c = TestClient(server.app)
    c.get("/health")
    signed_in(c, fake)
    before = vid(c)
    c.post("/api/auth/signout")
    assert vid(c) != before and c.get("/api/me").json()["signed_in"] is False
    assert next(v for v in fake.t["visitors"] if v["id"] == before)["user_id"] == "u-1"


def test_the_return_address_stays_on_this_site():
    assert accounts._local("/learn/llm?x=1") == "/learn/llm?x=1"
    for bad in ("https://evil.example", "//evil.example", "javascript:alert(1)", ""):
        assert accounts._local(bad) == "/"


def test_a_function_that_returns_nothing_is_none_not_an_error(monkeypatch):
    """PostgREST answers a `returns void` function (spend) with 204 and no body: reading it as JSON broke every chat."""
    import httpx
    monkeypatch.setattr(cloud, "_send", lambda *a, **k: httpx.Response(204))
    assert cloud.rpc("spend") is None
    monkeypatch.setattr(cloud, "_send", lambda *a, **k: httpx.Response(200, json=7))
    assert cloud.rpc("bump") == 7


def test_on_a_laptop_there_is_no_sign_in(monkeypatch):
    monkeypatch.setattr(hosted, "HOSTED", False)
    c = TestClient(server.app)
    assert c.get("/api/me").json() == {"offered": False}
    assert c.get("/auth/google/start", follow_redirects=False).status_code == 404
    assert c.get("/api/me/progress").status_code == 404


def test_the_account_card_draws_only_once_the_page_is_parsed():
    # A quick reload answered /api/me before /you had its [data-account] box, and the card stayed hidden (UAT row 744).
    js = (Path(__file__).parent.parent / "web" / "account.js").read_text(encoding="utf-8")
    boot = js[js.index("const ready = (async"):]
    assert "DOMContentLoaded" in boot and boot.index("await parsed") < boot.index("draw();")


def test_the_hosted_scorecard_runs_no_code_challenges(monkeypatch, tmp_path):
    # On Vercel the scorecard ran pytest and wrote data/challenge-results.json on a read-only disk: a 500 on /you.
    from workshop import progress
    monkeypatch.setattr(hosted, "HOSTED", True)
    monkeypatch.setattr(progress, "CHALLENGE_CACHE", tmp_path / "nope" / "challenge-results.json")
    monkeypatch.setattr(progress.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(AssertionError("ran pytest")))
    assert progress.challenge_results() == {}
    assert not progress.CHALLENGE_CACHE.exists()
    c = TestClient(server.app)
    card = c.get("/api/progress").json()
    ch = next(d["challenge"] for d in card["days"] if d["challenge"])
    assert ch["status"] == "todo" and "uv run pytest challenges/" in ch["detail"]


def test_the_signin_page_is_the_box_and_little_else(fake):
    c = TestClient(server.app)
    page = c.get("/signin").text
    assert '<script src="/static/signin-box.js">' in page and "SignInBox.mount(" in page  # the box's steps, on a page
    assert 'href="/auth/google/start?next=%2Funits"' in page  # with scripts off, Google still works
    assert "We keep your email" not in page and "No account needed to learn" not in page  # the owner: "remove all the text"
    assert 'href="/privacy"' in page and 'href="/terms"' in page and 'content="noindex"' in page
    assert "cancelled:" in page and "expired:" in page and "stale:" in page  # Google's window closed, or an email link used up: the page says so


def test_your_own_copy_has_no_signin_but_says_why():
    page = TestClient(server.app).get("/signin")
    assert page.status_code == 200 and "No sign-in here" in page.text and "/auth/google/start" not in page.text


def test_the_home_bar_has_a_place_for_sign_in_and_your_face():
    home = (Path(__file__).parent.parent / "web" / "landing.html").read_text(encoding="utf-8")
    bar = home[home.index('<header class="ld-top">'):home.index("</header>")]
    assert bar.index('class="ld-nav"') < bar.index('id="ld-acct"') < bar.index('class="ld-btn small"')  # after the links, before the button
    assert '<span class="ld-macct" id="ld-macct" hidden>' in bar  # and at the top of a phone's menu
    assert 'href="/signin">Sign in</a>' in home and "cl.face" in home and '.ld-top a.ld-signin {' in home
    # A phone's menu says Continue once, on its teal button at the foot: its account slot has no course link (2026-12-19).
    assert "inMenu.innerHTML = `<small>Signed in as ${esc(me.email)}</small>${rest}<hr>`;" in home
    assert "rest = `<a href=\"/you\">Your progress</a><button type=\"button\" data-out>Sign out</button>`" in home


def test_only_a_google_photo_is_kept_as_your_picture():
    assert accounts.photo(PHOTO) == PHOTO
    for bad in ("http://lh3.googleusercontent.com/a/x", "https://evil.example/a.png", "https://googleusercontent.com.evil.example/x",
                "javascript:alert(1)", "", None):
        assert accounts.photo(bad) == ""
    assert accounts.photo("https://lh3.googleusercontent.com/" + "a" * 600) == ""  # too long to be Google's


def test_a_display_name_is_one_short_line_with_no_markup():
    assert accounts.clean_name("  Riley \n  Park ") == "Riley Park"
    assert accounts.clean_name("<b>Ri</b>ley") == "bRi/bley"
    assert len(accounts.clean_name("R" * 300)) == accounts.NAME_MAX
    assert accounts.clean_name("   ") == ""


def test_you_can_change_the_name_you_go_by_and_clear_it_for_googles(fake):
    c = TestClient(server.app)
    c.get("/health")
    assert c.put("/api/me/name", json={"name": "Riles"}).status_code == 401  # signed out: nothing to name
    signed_in(c, fake)
    assert c.put("/api/me/name", json={"name": "  Riles  "}).json() == {"name": "Riles"}
    me = c.get("/api/me").json()
    assert me["name"] == "Riles" and me["google_name"] == "Riley Park"
    signed_in(c, fake, "tok-2")  # signing in again keeps the name you chose
    assert c.get("/api/me").json()["name"] == "Riles"
    assert c.put("/api/me/name", json={"name": ""}).json() == {"name": "Riley Park"}
    assert c.get("/api/me").json()["name"] == "Riley Park"


def test_your_photo_comes_from_our_own_address_and_only_yours(fake):
    c = TestClient(server.app)
    c.get("/health")
    assert c.get("/api/me/photo").status_code == 404  # signed out: no photo
    signed_in(c, fake)
    r = c.get("/api/me/photo", params={"v": "abc", "url": "https://evil.example/x.png"})
    assert r.status_code == 200 and r.content == b"\x89PNG-photo" and r.headers["content-type"] == "image/png"
    assert "private" in r.headers["cache-control"] and fake.photos == [PHOTO]  # the account's photo, never one the page names


def test_a_photo_that_isnt_googles_is_never_shown(fake):
    c = TestClient(server.app)
    c.get("/health")
    token = "tok-x".ljust(24, "x")
    c.get("/auth/google/start", follow_redirects=False)
    sealed = accounts._open(c.cookies.get(accounts.COOKIE))
    fake.users[token] = {"id": "u-9", "email": "x@example.com", "name": "X", "nonce": sealed["nonce"], "picture": "https://evil.example/p.png"}
    c.get("/auth/google", params={"code": token, "state": sealed["state"]}, follow_redirects=False)
    assert c.get("/api/me").json()["picture"] == ""


# ---- Sign in with email: one email with a link and a code ------------------------------------------------------------

@pytest.fixture
def mail(fake, monkeypatch):
    monkeypatch.setenv("EMAIL_SIGNIN", "1")
    return fake


def test_email_sign_in_is_off_until_its_sender_is_set(fake):
    c = TestClient(server.app)
    c.get("/health")
    assert c.get("/api/me").json() == {"offered": True, "signed_in": False, "email": False}
    assert c.post("/api/auth/email", json={"email": "riley@example.com"}).status_code == 404
    assert c.post("/api/auth/email/verify", json={"email": "riley@example.com", "code": "482913"}).status_code == 404
    assert not fake.mail


def test_a_code_from_the_email_signs_you_in_and_comes_back_to_your_lesson(mail):
    c = TestClient(server.app)
    c.get("/health")
    me = vid(c)
    assert c.get("/api/me").json()["email"] is True
    assert c.post("/api/auth/email", json={"email": "not-an-email", "next": "/x"}).status_code == 400
    assert c.post("/api/auth/email", json={"email": " Riley@Example.com ", "next": "/learn/prompt"}).json() == {"sent": True}
    assert "riley@example.com" in mail.mail  # lower case, trimmed
    assert c.post("/api/auth/email/verify", json={"email": "riley@example.com", "code": "000000"}).status_code == 401
    assert c.post("/api/auth/email/verify", json={"email": "riley@example.com", "code": "12"}).status_code == 400
    r = c.post("/api/auth/email/verify", json={"email": "riley@example.com", "code": "482 913"})
    assert r.status_code == 200 and r.json()["next"] == "/learn/prompt"
    got = c.get("/api/me").json()
    assert got["signed_in"] and got["email"] == "riley@example.com" and got["name"] == "" and got["picture"] == ""
    assert next(v for v in mail.t["visitors"] if v["id"] == me)["user_id"] == "u-riley@example.com"
    assert c.post("/api/auth/email/verify", json={"email": "riley@example.com", "code": "482913"}).status_code == 401  # once


def test_the_emails_link_signs_in_the_browser_that_opens_it(mail):
    c = TestClient(server.app)
    c.get("/health")
    c.post("/api/auth/email", json={"email": "riley@example.com", "next": "/learn/tools"})
    token = mail.mail["riley@example.com"][1]
    r = c.get("/auth/email", params={"t": token}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/learn/tools"
    assert c.get("/api/me").json()["signed_in"] is True
    r = c.get("/auth/email", params={"t": token}, follow_redirects=False)  # used already
    assert r.headers["location"] == "/signin?error=expired"
    assert c.get("/auth/email", params={"t": "<script>"}, follow_redirects=False).headers["location"] == "/signin?error=expired"


def test_an_email_sign_in_keeps_the_name_and_photo_google_gave(mail):
    c = TestClient(server.app)
    c.get("/health")
    signed_in(c, mail)  # Google: Riley Park, with a photo, as u-1
    mail.users["email:riley@example.com"] = {"id": "u-1", "email": "riley@example.com"}  # Supabase links one email to one user
    b = TestClient(server.app)
    b.get("/health")
    b.post("/api/auth/email", json={"email": "riley@example.com"})
    mail.users["email:riley@example.com"] = {"id": "u-1", "email": "riley@example.com"}
    b.post("/api/auth/email/verify", json={"email": "riley@example.com", "code": "482913"})
    got = b.get("/api/me").json()
    assert vid(b) == vid(c) and got["name"] == "Riley Park" and got["picture"] == PHOTO


def test_one_browser_can_ask_for_only_so_many_sign_in_emails_a_day(mail):
    c = TestClient(server.app)
    c.get("/health")
    codes = [c.post("/api/auth/email", json={"email": f"r{i}@example.com"}).status_code for i in range(accounts.EMAILS_A_DAY + 1)]
    assert codes == [200] * accounts.EMAILS_A_DAY + [429]


def test_one_address_can_ask_for_only_so_many_sign_in_emails_whatever_its_cookies(mail):
    """A new cookie each time made the browser's limit no limit: the address's holds (security review, 2026-12-18)."""
    codes = []
    for i in range(accounts.EMAILS_IP_DAY + 1):
        c = TestClient(server.app)  # a new browser each time, from the same address
        c.get("/health")
        codes.append(c.post("/api/auth/email", json={"email": f"s{i}@example.com"}).status_code)
    assert codes == [200] * accounts.EMAILS_IP_DAY + [429]


def test_only_so_many_codes_can_be_tried_for_one_email_a_day(mail, monkeypatch):
    """Six digits are a million guesses: ten tries a day for one email, from any browser, leaves 1 in 100,000."""
    def wrong(**a):
        raise cloud.CloudError("403 invalid otp")
    monkeypatch.setattr(cloud, "email_user", wrong)
    codes = []
    for i in range(accounts.CODES_A_DAY + 1):
        c = TestClient(server.app)
        c.get("/health")
        codes.append(c.post("/api/auth/email/verify", json={"email": "Riley@example.com", "code": f"{i:06d}"}).status_code)
    assert codes == [401] * accounts.CODES_A_DAY + [429]
    assert "riley@example.com" not in str(mail.t["counts"]), "the email is kept hashed"


def test_an_email_code_sign_in_counts_as_a_sign_in():
    from agent import telemetry
    assert telemetry.server_event("POST", "/api/auth/email/verify", 200) == ("signin", "")
    assert telemetry.server_event("POST", "/api/auth/email", 200) is None  # asking for the email isn't one


def test_the_sign_in_box_offers_google_and_email_with_the_home_pages_words():
    js = (Path(__file__).parent.parent / "web" / "signin-box.js").read_text(encoding="utf-8")
    assert "<span>Build it.</span><span class=\"bk\">Break it.</span><span class=\"kp\">Keep it.</span>" in js
    assert "Continue with Google" in js and "Continue with email" in js and 'autocomplete="one-time-code"' in js
    assert '"/api/auth/email"' in js and '"/api/auth/email/verify"' in js and 'aria-modal' in js
    acct = (Path(__file__).parent.parent / "web" / "account.js").read_text(encoding="utf-8")
    assert "Save your ${n} XP" in acct and "signin.asked" in acct and "SignInBox.open({ email: !!me.email, ...o })" in acct
    lesson = (Path(__file__).parent.parent / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
    assert "window.Account?.ask?.(" in lesson


def test_back_on_a_later_day_a_signed_out_learner_is_asked_once():
    # The owner, 2026-12-30: "did we remind coming back users to sign in so they can keep their work?", then "a", the row
    web = Path(__file__).parent.parent / "web"
    acct, lesson = (web / "account.js").read_text(encoding="utf-8"), (web / "learn" / "lesson.js").read_text(encoding="utf-8")
    assert "was.day === today || was.no >= 2" in acct, "once a day, and two Not nows end it"
    assert "!(units || n >= 50)" in acct and "some((d) => d < dayOf(new Date()))" in acct
    # 2027-01-01: it came up mid-study as a learner's clock passed midnight; only 6 hours away is a return
    assert "!earlierDay() || !justBack()" in acct and "AWAY = 6 * 3600e3" in acct and "now - was.seen >= AWAY" in acct
    assert "saved only in this browser" in acct and 'data-signin data-askback="save"' in acct
    assert "window.Account?.back?.()" in lesson and "if (back) hello.until = 0;" in lesson, "the row takes the hello's place"


def test_signed_out_your_progress_has_one_clear_button_and_no_google_only_mark():
    # The owner, 2026-12-19: "no need for: Your progress lives in this browser ... no need for: What we keep. Make sign
    # in more obvious on this page. Also, no just google sign in because email can be used as well" (UAT row 743)
    acct = (Path(__file__).parent.parent / "web" / "account.js").read_text(encoding="utf-8")
    assert '<button type="button" class="acct-go" data-signin>Sign in to save your progress</button>' in acct
    assert "Your progress lives in this browser" not in acct and "What we keep" not in acct
    assert "const G = " not in acct and "${G}" not in acct  # Google or email: the box asks which
    css = (Path(__file__).parent.parent / "web" / "style.css").read_text(encoding="utf-8")
    assert ".acct-go { min-height: 48px;" in css and ".yo-acct:not(.in) { flex-basis: 100%; }" not in css  # beside the title


def test_you_are_in_says_so_and_nothing_more():
    js = (Path(__file__).parent.parent / "web" / "signin-box.js").read_text(encoding="utf-8")
    done = js[js.index('<section data-step="done"'):]
    assert "You're in!" in done and "Your progress is saved to" not in done and "Sign in on your phone" not in done


def test_the_sign_in_email_has_kais_mark_the_link_and_the_code():
    root = Path(__file__).parent.parent
    mail = (root / "docs" / "signin-email.html").read_text(encoding="utf-8").split("-->", 1)[1]  # the email, after the note on it
    assert "{{ .SiteURL }}/auth/email?t={{ .TokenHash }}" in mail and mail.count("{{ .Token }}") == 2  # the code, and the inbox's preview line
    assert "{{ .SiteURL }}/static/art/kai-mark.png" in mail and (root / "web" / "art" / "kai-mark.png").read_bytes()[:4] == b"\x89PNG"
    assert "<style" not in mail and "<svg" not in mail and ".svg" not in mail  # mail apps drop both
    assert "Break it." in mail and "Keep it." in mail and "15 minutes" in mail


def test_the_account_chip_shows_your_photo_and_lets_you_edit_your_name():
    js = (Path(__file__).parent.parent / "web" / "account.js").read_text(encoding="utf-8")
    assert 'referrerpolicy="no-referrer"' in js and "Edit name" in js and '"/api/me/name"' in js
    assert 'maxlength="40"' in js  # accounts.NAME_MAX
    you = (Path(__file__).parent.parent / "web" / "you.html").read_text(encoding="utf-8")
    assert '"account:name"' in you  # the card's name slot follows a new name


def test_your_face_follows_you_but_not_the_look():
    assert accounts.KEY.fullmatch("cl.face") and not accounts.KEY.fullmatch("cl.faces") and not accounts.KEY.fullmatch("site.skin")


# ---- turns: two requests of one student at once both keep their change ---------------------------------------------

def test_two_cart_adds_at_once_both_count(fake, monkeypatch):
    """The live site lost one of two adds sent at once (3 of 6 tries, 2026-12-18): each saved its whole carts.json."""
    from agent import tools
    read = tools._carts
    def slow(data_dir):  # read, then dawdle before the write, so two requests overlap as two tabs do
        got = read(data_dir); time.sleep(0.3); return got
    monkeypatch.setattr(tools, "_carts", slow)
    c = TestClient(server.app)
    c.get("/health")
    add = lambda: c.post("/api/cart/add", json={"customer_id": "cust_you", "product": "Gooseneck Electric Kettle",
                                                 "option": "White", "quantity": 1})
    threads = [threading.Thread(target=add) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    monkeypatch.setattr(tools, "_carts", read)
    items = c.get("/api/cart", params={"customer_id": "cust_you"}).json()["items"]
    assert sum(i["quantity"] for i in items) == 2
    assert ("rpc", "take_turn") in fake.calls and ("rpc", "end_turn") in fake.calls and not fake.turns


def test_reading_and_a_run_take_no_turn(fake):
    c = TestClient(server.app)
    c.get("/health")
    fake.calls.clear()
    c.get("/api/cart", params={"customer_id": "cust_you"})
    assert ("rpc", "take_turn") not in fake.calls
    assert not hosted.takes_turn(type("R", (), {"method": "POST", "url": type("U", (), {"path": "/api/learn/evals"})()})())


def test_a_turn_nobody_gives_back_holds_a_page_up_only_so_long(fake, monkeypatch):
    monkeypatch.setattr(hosted, "TURN_WAIT", 0.3)
    c = TestClient(server.app)
    c.get("/health")
    fake.turns[vid(c)] = ("a-server-copy-that-went-away", time.time() + 60)
    t = time.monotonic()
    r = c.post("/api/cart/add", json={"customer_id": "cust_you", "product": "Gooseneck Electric Kettle", "option": "White"})
    assert r.status_code == 200 and time.monotonic() - t < 5


def test_a_log_another_request_saved_meanwhile_keeps_both_sets_of_lines(fake, tmp_path):
    """A Run takes no turn, so a chat may save the day's traces while it runs: the Run adds its lines, not its file."""
    me, folder = "v" * 32, tmp_path / "copy-a" / ("v" * 32)
    (folder / "traces").mkdir(parents=True)
    log = folder / "traces" / "2026-12-18.jsonl"
    log.write_bytes(b'{"id": 1}\n')
    fake.t["visitors"].append({"id": me, "version": 1, "user_id": None})
    fake.t["visitor_files"].append({"visitor": me, "path": "traces/2026-12-18.jsonl", "body": '{"id": 1}\n'})
    (folder / hosted.MARK).write_text("1", encoding="utf-8")
    before = hosted.snapshot(folder)
    # meanwhile a chat on another server copy saves its trace: version 2
    fake.t["visitor_files"][0]["body"] = '{"id": 1}\n{"id": "chat"}\n'
    fake.t["visitors"][0]["version"] = 2
    log.write_bytes(log.read_bytes() + b'{"id": "run"}\n')  # the Run's own line, in this copy
    hosted.push(me, folder, before, saved=True)
    assert fake.files(me)["traces/2026-12-18.jsonl"] == '{"id": 1}\n{"id": "chat"}\n{"id": "run"}\n'
