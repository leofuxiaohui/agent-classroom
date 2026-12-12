"""Only the models set up in .env (LLM_MODEL, LLM_MODELS) can be asked for from a page: the Agent page's switch,
a lesson's model call and the judge lesson (agent/guardrails.py, model_allowed). The hosted budgets count tokens, not
dollars, so a dearer model named by hand would cost the owner more under the same budget."""
import json

import pytest
from fastapi.testclient import TestClient

import server
from agent import guardrails, hosted, llm
from agent.config import LLM
from tests.test_hosted import site, visitor_id  # noqa: F401  (site is the hosted fixture)


@pytest.fixture
def models(monkeypatch):
    """A site with one default and two others, and a model call that fails the test if anything reaches it."""
    monkeypatch.setattr(LLM, "model", "small-model")
    monkeypatch.setattr(LLM, "other_models", "medium-model, large-model")

    def no_call(*a, **k):
        raise AssertionError("a refused model must not reach the model")
    monkeypatch.setattr(llm, "chat", no_call)
    server.SWITCHES.update({"model": ""})
    yield
    server.SWITCHES.update({"model": ""})


def test_model_allowed():
    assert guardrails.model_allowed("", "small", ["big"])        # blank: the default
    assert guardrails.model_allowed("small", "small", ["big"])
    assert guardrails.model_allowed("big", "small", ["big"])
    assert not guardrails.model_allowed("huge", "small", ["big"])
    assert not guardrails.model_allowed("Big", "small", ["big"])  # exactly, not close
    assert not guardrails.model_allowed(" big", "small", ["big"])
    assert "small, big" in guardrails.model_refused("huge", "small", ["big"])


def test_the_agent_page_takes_only_a_listed_model(models):
    c = TestClient(server.app)
    r = c.post("/api/config", json={"model": "priciest-model"})
    assert r.status_code == 400 and "isn't a model this site offers" in r.json()["detail"]
    assert c.get("/api/config").json()["switches"]["model"] == ""  # nothing changed
    assert c.post("/api/config", json={"model": "large-model"}).json()["switches"]["model"] == "large-model"
    assert c.post("/api/config", json={"model": ""}).json()["switches"]["model"] == ""
    assert c.post("/api/config", json={"tools": False}).status_code == 200  # a change without a model still goes through
    c.post("/api/config", json={"tools": True})


def test_a_lesson_call_takes_only_a_listed_model(models):
    c = TestClient(server.app)
    r = c.post("/api/learn/chat", json={"model": "priciest-model", "messages": [{"role": "user", "content": "hi"}]})
    assert r.status_code == 400 and "isn't a model this site offers" in r.json()["detail"]
    r = c.post("/api/learn/judge", json={"model": "priciest-model", "split": "test"})
    assert r.status_code == 400 and "isn't a model this site offers" in r.json()["detail"]


def test_a_saved_model_off_the_list_goes_back_to_the_default(site, models):  # noqa: F811
    c = TestClient(server.app)
    assert c.post("/api/config", json={"model": "medium-model"}).status_code == 200
    vid = visitor_id(c)
    saved = hosted.VISITORS / vid / "switches.json"
    data = json.loads(saved.read_text(encoding="utf-8"))
    saved.write_text(json.dumps({**data, "model": "priciest-model"}), encoding="utf-8")  # saved before the check
    hosted._switches.clear()  # a restart: the switches come back from the folder
    assert c.get("/api/config").json()["switches"]["model"] == ""
