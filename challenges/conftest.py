"""Shared setup for the challenge tests, the same as tests/conftest.py: traces and the desk go to a temp folder."""
import os
import sys
from pathlib import Path

# The tests are about Copper Pot, so they ignore STORE in your .env (a real env var wins over .env).
# Your own store has its own check: uv run python scripts/check_store.py
os.environ["STORE"] = ""
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from challenge_helpers import scripted_model  # noqa: E402,F401  (a fixture the tests use)


@pytest.fixture(autouse=True)
def _traces_and_desk_to_tmp(tmp_path, monkeypatch):
    from agent import helpdesk, tools, trace
    monkeypatch.setattr(trace, "TRACE_DIR", tmp_path / "traces")
    monkeypatch.setattr(helpdesk, "DEFAULT_DIR", tmp_path)
    monkeypatch.setattr(tools, "DATA_DIR", tmp_path)
