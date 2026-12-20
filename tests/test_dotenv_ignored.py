"""The tests never read .env (agent/config.py, tests/conftest.py), so the pre-push hook runs the suite once: the .env
setup writes can't change a result (2026-12-19, when the hook's second run took 3 of its 7 minutes)."""
import os
import subprocess
import sys

from agent import config
from agent.config import ROOT


def test_the_tests_ignore_dotenv():
    assert os.environ.get("IGNORE_DOTENV") == "1" and not config.FROM_DOTENV


def test_a_process_with_ignore_dotenv_reads_no_dotenv_and_one_without_does(tmp_path):
    (tmp_path / "agent").mkdir()
    (tmp_path / "agent" / "config.py").write_text((ROOT / "agent" / "config.py").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / ".env").write_text("LLM_MODEL=from-dotenv\n", encoding="utf-8")
    code = "import os; from agent import config; print(os.environ.get('LLM_MODEL'), sorted(config.FROM_DOTENV))"
    env = {k: v for k, v in os.environ.items() if k not in ("LLM_MODEL", "IGNORE_DOTENV")}
    read = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8")
    assert read.stdout.strip() == "from-dotenv ['LLM_MODEL']", read.stderr
    skip = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env | {"IGNORE_DOTENV": "1"}, capture_output=True,
                          text=True, encoding="utf-8")
    assert skip.stdout.strip() == "None []", skip.stderr
    real = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env | {"LLM_MODEL": "real"}, capture_output=True,
                          text=True, encoding="utf-8")
    assert real.stdout.strip() == "real []", "a real environment variable still wins"


def test_doctor_hands_the_tests_no_dotenv_and_the_hook_skips_its_rerun():
    doctor = (ROOT / "scripts" / "doctor.py").read_text(encoding="utf-8")
    assert 'k not in FROM_DOTENV} | {"IGNORE_DOTENV": "1"}' in doctor and "--skip-tests" in doctor
    hook = (ROOT / ".githooks" / "pre-push").read_text(encoding="utf-8")
    assert "doctor.py --offline --skip-tests" in hook and hook.count("pytest -q") == 1, "the suite runs once in the hook"
