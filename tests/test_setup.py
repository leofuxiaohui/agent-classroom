"""Setup and doctor: .env writing, plain-English model errors, and Windows-safe file handling."""
import ast
import importlib.util
import os
import re
from pathlib import Path

import httpx
import openai
import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


setup = _load("setup")
doctor = _load("doctor")


# ---------- setup.py ----------

def test_write_env_fills_the_template_and_keeps_comments(tmp_path, monkeypatch):
    monkeypatch.setattr(setup, "ENV", tmp_path / ".env")
    setup.write_env({"LLM_BASE_URL": "https://api.example.com/v1", "LLM_API_KEY": "sk-test-123",
                     "LLM_MODEL": "m1", "MY_EXTRA": "kept"})
    text = (tmp_path / ".env").read_text(encoding="utf-8")
    assert "LLM_BASE_URL=https://api.example.com/v1\n" in text
    assert "LLM_API_KEY=sk-test-123\n" in text
    assert "# Copy to .env" in text            # comments from .env.example survive
    assert "LLM_NO_CACHE=\n" in text           # template keys not given stay blank
    assert text.rstrip().endswith("MY_EXTRA=kept")
    assert setup.read_env(tmp_path / ".env")["LLM_MODEL"] == "m1"
    if os.name != "nt":
        assert (tmp_path / ".env").stat().st_mode & 0o077 == 0  # only the owner can read the key


@pytest.mark.parametrize("pasted", ["sk-abc", " sk-abc ", '"sk-abc"', "'sk-abc'", "Bearer sk-abc"])
def test_pasted_keys_are_cleaned(pasted):
    assert setup.clean_key(pasted) == "sk-abc"


def test_pick_model_searches_by_part_of_a_name(monkeypatch):
    answers = iter(["haiku"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    models = ["acme/big-1", "acme/haiku-2", "acme/small-3"] + [f"x/m{i}" for i in range(20)]
    assert setup.pick_model(models, [], "") == "acme/haiku-2"


def test_pick_model_defaults_to_a_preferred_model(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _prompt: "")
    assert setup.pick_model(["a", "b-mini", "c"], ["zzz", "b-mini"], "") == "b-mini"


def test_pick_model_accepts_any_id_when_the_list_is_empty(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _prompt: "qwen2.5:7b")
    assert setup.pick_model([], [], "") == "qwen2.5:7b"


# ---------- doctor.py: errors a newcomer can act on ----------

def _status_error(cls, status: int, message: str):
    request = httpx.Request("POST", "https://api.example.com/v1/chat/completions")
    return cls(message, response=httpx.Response(status, request=request), body=None)


KEY = "sk-secret-key-0042"


@pytest.mark.parametrize("err, expect", [
    (_status_error(openai.AuthenticationError, 401, f"Invalid key {KEY}"), "rejected the API key"),
    (_status_error(openai.PermissionDeniedError, 403, "team not allowed to access model"), "can't use 'm1'"),
    (_status_error(openai.NotFoundError, 404, "The model `m1` does not exist"), "no model called 'm1'"),
    (_status_error(openai.NotFoundError, 404, "Not Found"), "usually ends in /v1"),
    (_status_error(openai.RateLimitError, 429, "You exceeded your current quota"), "out of credit"),
    (_status_error(openai.BadRequestError, 400, "tools are not supported for this model"), "tool calling"),
    (_status_error(openai.APIStatusError, 405, "Method Not Allowed"), "usually ends in /v1"),
    (_status_error(openai.InternalServerError, 503, "overloaded"), "having trouble"),
    (openai.APIConnectionError(request=httpx.Request("POST", "http://localhost:11434/v1")), "ollama serve"),
])
def test_model_errors_say_what_to_do_and_never_show_the_key(err, expect):
    base = "http://localhost:11434/v1" if isinstance(err, openai.APIConnectionError) else "https://api.example.com/v1"
    message = doctor.explain_model_error(err, base, "m1", KEY)
    assert expect in message
    assert KEY not in message


def test_the_provider_message_is_quoted_with_the_key_scrubbed():
    err = _status_error(openai.PermissionDeniedError, 403, f"key {KEY} may not use m1")
    message = doctor.explain_model_error(err, "https://api.example.com/v1", "m1", KEY)
    assert "The provider said:" in message and "***" in message and KEY not in message


# ---------- Windows: never rely on the default file encoding ----------

def test_every_text_file_read_and_write_names_its_encoding():
    """On Windows the default is cp1252, which garbles the articles' arrows and dashes."""
    offenders = []
    files = [ROOT / "server.py", *ROOT.glob("agent/*.py"), *ROOT.glob("scripts/*.py"), *ROOT.glob("scripts/uat/*.py"),
             *ROOT.glob("evals/*.py"), *ROOT.glob("tests/*.py")]
    for path in files:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            if name not in ("open", "read_text", "write_text"):
                continue
            if isinstance(node.func, ast.Attribute) and name == "open" and not isinstance(node.func.value, ast.Name):
                continue  # e.g. zipfile.open(); only builtin open() and Path methods matter
            mode = next((a.value for a in node.args[1:2] if isinstance(a, ast.Constant)), "")
            if "b" in str(mode) or any(k.arg == "encoding" for k in node.keywords):
                continue
            offenders.append(f"{path.relative_to(ROOT)}:{node.lineno}")
    assert not offenders, "add encoding='utf-8' at: " + ", ".join(offenders)


def test_every_subprocess_read_as_text_names_its_encoding():
    """subprocess.run(text=True) decodes with the Windows code page too: doctor.py died reading pytest's output (2026-12-18)."""
    offenders = []
    files = [ROOT / "server.py", *ROOT.glob("agent/*.py"), *ROOT.glob("workshop/*.py"), *ROOT.glob("scripts/*.py"), *ROOT.glob("evals/*.py")]
    for path in files:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("run", "check_output", "Popen")
                    and getattr(node.func.value, "id", "") == "subprocess"):
                continue
            words = {k.arg: k.value for k in node.keywords}
            if isinstance(words.get("text"), ast.Constant) and words["text"].value is True and "encoding" not in words:
                offenders.append(f"{path.relative_to(ROOT)}:{node.lineno}")
    assert not offenders, "add encoding='utf-8' at: " + ", ".join(offenders)


def test_doctor_warns_about_site_url_only_where_it_matters(capsys):
    """SITE_URL feeds canonicals, the sitemap and llms.txt (seo.base_url). A laptop needs none; a hosted site does."""
    for env, want in (({}, ""), ({"HOSTED": "1"}, "WARN"), ({"SITE_URL": "http://x.example"}, "WARN"),
                      ({"SITE_URL": "https://x.example/blog"}, "WARN"), ({"SITE_URL": "https://x.example"}, "OK"),
                      ({"HOSTED": "1", "SITE_URL": "https://x.example/"}, "OK")):
        assert doctor.check_site_url(env) is True  # a warning never fails doctor
        out = capsys.readouterr().out
        assert (want in out and "SITE_URL" in out) if want else out == "", (env, out)


def test_site_url_is_in_the_env_template_and_the_hosting_doc():
    assert re.search(r"^SITE_URL=$", (ROOT / ".env.example").read_text(encoding="utf-8"), re.M)
    assert "| `SITE_URL` |" in (ROOT / "docs" / "HOSTED.md").read_text(encoding="utf-8")
