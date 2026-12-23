import os
import types
import sys
from pathlib import Path

# The tests never read your .env (agent/config.py), nor does any process they start: a result can't depend on it, so
# the pre-push hook runs the suite once. A real environment variable still reaches them, hence the blanks below.
os.environ["IGNORE_DOTENV"] = "1"
# The tests are about Copper Pot, so they ignore STORE (a real env var would win otherwise).
# Your own store has its own check: uv run python scripts/check_store.py
os.environ["STORE"] = ""
# Nor do they send traces to the tracing tool your .env names (agent/otel.py): tests/test_otel.py turns it on itself.
os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = ""
# Nor do they lock the site or post an alert: tests/test_team_tools.py turns each on itself.
os.environ["TEAM_PASSWORD"] = os.environ["ALERT_WEBHOOK"] = ""
# Nor do they reach the hosted site's database (agent/cloud.py), whatever keys your .env has: tests/test_cloud.py fakes it.
os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_ROLE_KEY"] = ""
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
# `from tests.test_agent import ...` must mean this folder. textstat (the blog's reading-level test) installs a stray
# top-level `tests` package, and a real package wins over this folder, which has no __init__.py on purpose (some tests
# import a sibling by its bare name, like `from test_lesson_content import ...`).
_ours = types.ModuleType("tests")
_ours.__path__ = [str(Path(__file__).resolve().parent)]
sys.modules["tests"] = _ours

import pytest

# The maintainer's playbooks and UAT scripts (COURSE_SOP.md, scripts/uat/, ...) aren't in the public copy of the course
# (scripts/publish.py). A test marked private reads one of them, so it runs only where they are.
MAINTAINER = (Path(__file__).resolve().parent.parent / "COURSE_SOP.md").exists()
# The Art pieces (the Gesture Tree, the card maker, Paper Wonderland) have their own public repos, so the public copy of the
# course leaves them out (scripts/publish.py). A test marked art opens one of them, so it runs only where they are.
ART = (Path(__file__).resolve().parent.parent / "workshop" / "starlight.py").exists()


def pytest_configure(config):
    config.addinivalue_line("markers", "private: reads a maintainer-only file; skipped in the public copy")
    config.addinivalue_line("markers", "art: opens an Art piece, which has its own repo; skipped in the public copy")


# The slowest tests, by --durations (2026-12-15): first in line, so a parallel run (`-n auto`, as the pre-push hook
# runs it) starts them at once instead of finding them last. The order of the rest doesn't change.
SLOW_FIRST = ("test_the_agent_tests_still_pass_with_every_solution", "test_each_challenge_fails_before_its_own_patch",
              "test_the_docs_check_out", "test_every_challenge_fails_as_shipped_and_the_solutions_make_them_pass")


def pytest_collection_modifyitems(config, items):
    items.sort(key=lambda item: item.name not in SLOW_FIRST)  # a stable sort: False (slow) comes first
    if not MAINTAINER:
        skip = pytest.mark.skip(reason="reads a maintainer-only file (not in the public copy)")
        for item in items:
            if "private" in item.keywords:
                item.add_marker(skip)
    if not ART:
        skip = pytest.mark.skip(reason="opens an Art piece (each has its own repo, not the course's copy)")
        for item in items:
            if "art" in item.keywords:
                item.add_marker(skip)


@pytest.fixture(autouse=True)
def _as_production(monkeypatch):
    """Tests run as the live site would (hosted.live()); a test of a laptop or a preview takes VERCEL_ENV away."""
    monkeypatch.setenv("VERCEL_ENV", "production")


@pytest.fixture(autouse=True)
def _traces_to_tmp(tmp_path, monkeypatch):
    """Keep test traces out of the real traces/ folder (the /traces page reads it)."""
    from agent import trace
    monkeypatch.setattr(trace, "TRACE_DIR", tmp_path / "traces")


@pytest.fixture(autouse=True)
def _desk_to_tmp(tmp_path, monkeypatch):
    """Keep test tickets and chats out of the real data/ folder (the Help desk and the widget read it)."""
    from agent import conversations, helpdesk, notes, tools
    monkeypatch.setattr(conversations, "DEFAULT_DIR", tmp_path)
    monkeypatch.setattr(helpdesk, "DEFAULT_DIR", tmp_path)
    monkeypatch.setattr(notes, "DEFAULT_DIR", tmp_path)
    monkeypatch.setattr(tools, "DATA_DIR", tmp_path)


@pytest.fixture(autouse=True)
def _shipped_articles_only(tmp_path, monkeypatch):
    """Tests read the articles as they ship: your copy of one (data/mine/, saved from a lesson page) is left out."""
    from agent import knowledge
    monkeypatch.setattr(knowledge, "MINE_DIR", tmp_path / "mine" / "articles")


@pytest.fixture(autouse=True)
def _fresh_rate_limit():
    """Each test starts with no messages counted against the chat's rate limit (agent/guardrails.py)."""
    yield
    if "server" in sys.modules:
        sys.modules["server"].SENT.clear()
