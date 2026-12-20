"""Doctor: checks that everything the workshop needs is in place, and says how to fix what isn't.

    uv run python scripts/doctor.py            # all checks, including one real model call
    uv run python scripts/doctor.py --offline  # skip the model call (no key needed)
    uv run python scripts/doctor.py --offline --skip-tests  # also skip the tests, which just ran (the pre-push hook)

Each line is OK, WARN or FAIL. Fix the first FAIL, then run it again.
"""
import importlib
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PORT = 8800
_color = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
LABELS = {"ok": ("  OK  ", "32"), "warn": (" WARN ", "33"), "fail": (" FAIL ", "31")}


def show(status: str, name: str, detail: str = "", fix: str = "") -> None:
    label, color = LABELS[status]
    label = f"\033[{color};1m{label}\033[0m" if _color else label
    print(f"[{label}] {name}" + (f": {detail}" if detail else ""))
    if fix:
        for line in fix.splitlines():
            print(f"         {line}")


# ---------- the model call, with errors in plain English ----------

def explain_model_error(err: Exception, base_url: str, model: str, key: str = "") -> str:
    """Turn an SDK exception into what to do about it, plus a short quote of what the provider said."""
    import openai

    text = str(err)
    low = text.lower()
    said = _provider_said(err, key)
    if isinstance(err, openai.AuthenticationError):
        # No quote here: some APIs echo part of the key back in this message.
        return "The provider rejected the API key. Check LLM_API_KEY in .env (no quotes, no spaces), or make a new key."
    if isinstance(err, openai.PermissionDeniedError):
        return (f"Your key can't use '{model}': it may not exist, or your account isn't allowed it. "
                f"Check LLM_MODEL (setup lists the models you can use).{said}")
    if isinstance(err, openai.NotFoundError):
        if "model" in low:
            return f"The provider has no model called '{model}'. Check LLM_MODEL (setup lists the models it serves).{said}"
        return f"Nothing answered at {base_url}. Check LLM_BASE_URL; it usually ends in /v1.{said}"
    if isinstance(err, openai.RateLimitError):
        if "quota" in low or "billing" in low or "credit" in low:
            return f"The account is out of credit or quota. Add billing or credit with your provider, then try again.{said}"
        return f"The provider is rate-limiting you. Wait a minute and try again.{said}"
    if isinstance(err, openai.APITimeoutError):
        return f"{base_url} didn't answer in time. A local model may still be loading; try again in a minute."
    if isinstance(err, openai.APIConnectionError):
        cause = repr(err.__cause__ or "").lower()
        if "certificate" in cause or "ssl" in cause:
            return ("The connection failed a certificate check. If your endpoint uses its own certificate, "
                    "set LLM_CA_CERT in .env to the path of its CA bundle.")
        if "localhost" in base_url or "127.0.0.1" in base_url:
            return f"Can't reach {base_url}. Is the local model server running? For Ollama: open the Ollama app, or run `ollama serve`."
        return f"Can't reach {base_url}. Check LLM_BASE_URL, your internet connection, and any VPN your endpoint needs."
    if isinstance(err, openai.BadRequestError):
        if "tool" in low or "function" in low:
            return f"'{model}' doesn't support tool calling, which the agent needs. Choose a model that does.{said}"
        if "cache" in low or "extra" in low or "unrecognized" in low:
            return f"The provider rejected an extra field. If LLM_NO_CACHE=1 is set in .env, clear it (only LiteLLM-style proxies accept it).{said}"
        return f"The provider refused the request.{said}"
    if isinstance(err, openai.APIStatusError):
        if err.status_code >= 500:
            return f"The provider is having trouble ({err.status_code}). Try again in a few minutes.{said}"
        return (f"{base_url} answered {err.status_code}, so it may not be an OpenAI-compatible API address. "
                f"Check LLM_BASE_URL; it usually ends in /v1.")
    if isinstance(err, RuntimeError):
        return str(err)
    return f"Unexpected error ({type(err).__name__}).{said}"


def _provider_said(err: Exception, key: str) -> str:
    message = getattr(err, "message", "") or str(err)
    if key:
        message = message.replace(key, "***")
    message = " ".join(message.split())
    if not message:
        return ""
    return f"\nThe provider said: {message[:160]}" + ("..." if len(message) > 160 else "")


PING_TOOL = {"type": "function", "function": {
    "name": "lookup_order", "description": "Look up an order by its number.",
    "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]}}}


def check_model() -> bool:
    import httpx
    from openai import OpenAI

    from agent import llm
    from agent.config import LLM

    # Fail fast: no silent retries, so a wrong URL shows up in seconds, not minutes.
    http = httpx.Client(verify=LLM.ca_cert) if LLM.ca_cert else None
    llm._client = OpenAI(base_url=LLM.base_url, api_key=LLM.api_key, http_client=http, timeout=60, max_retries=0)
    try:
        reply = llm.chat([{"role": "user", "content": "Reply with the single word: ready"}])
    except Exception as err:  # noqa: BLE001 - every failure gets explained
        show("fail", "Model answers", fix=explain_model_error(err, LLM.base_url, LLM.model, LLM.api_key))
        return False
    show("ok", "Model answers", f"{reply['model']} said {reply['content'].strip()[:30]!r} in {reply['latency_ms'] / 1000:.1f} s")

    try:
        reply = llm.chat([{"role": "user", "content": "Where is order CP-1001? Use the tool."}], tools=[PING_TOOL])
    except Exception as err:  # noqa: BLE001
        show("fail", "Model calls tools", fix=explain_model_error(err, LLM.base_url, LLM.model, LLM.api_key))
        return False
    if not reply["tool_calls"]:
        show("fail", "Model calls tools", "it answered in words instead of calling the tool",
             fix=f"The agent needs a model that supports tool calling. Try another model than '{LLM.model}'.")
        return False
    show("ok", "Model calls tools", f"asked for {reply['tool_calls'][0]['name']}")
    return True


# ---------- everything else ----------

def check_python() -> bool:
    v = sys.version_info
    if v < (3, 11):
        show("fail", "Python", f"{v.major}.{v.minor}", fix="The workshop needs Python 3.11 or newer. `uv run` picks one for you.")
        return False
    show("ok", "Python", f"{v.major}.{v.minor}.{v.micro}")
    return True


def check_uv() -> bool:
    path = shutil.which("uv")
    if not path:
        show("warn", "uv", "not on PATH", fix="Install it: https://docs.astral.sh/uv/getting-started/installation/")
        return True
    version = subprocess.run([path, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
    show("ok", "uv", version)
    return True


def check_packages() -> bool:
    missing = [m for m in ("fastapi", "uvicorn", "openai", "httpx", "markdown", "yaml") if not _importable(m)]
    if missing:
        show("fail", "Packages", "missing " + ", ".join(missing), fix="Run `uv sync`, then run doctor with `uv run`.")
        return False
    show("ok", "Packages", "installed")
    return True


def _importable(module: str) -> bool:
    try:
        importlib.import_module(module)
        return True
    except ImportError:
        return False


def check_env() -> bool:
    if not (ROOT / ".env").exists():
        show("fail", ".env", "not found", fix="Run `uv run python scripts/setup.py` to create it.")
        return False
    from agent.config import LLM

    empty = [name for name, value in (("LLM_BASE_URL", LLM.base_url), ("LLM_API_KEY", LLM.api_key),
                                      ("LLM_MODEL", LLM.model)) if not value]
    if empty:
        show("fail", ".env", "empty: " + ", ".join(empty), fix="Run `uv run python scripts/setup.py`, or fill them in .env.")
        return False
    if not LLM.base_url.startswith(("http://", "https://")):
        show("fail", ".env", f"LLM_BASE_URL={LLM.base_url!r}", fix="It must start with http:// or https://")
        return False
    if LLM.ca_cert and not Path(LLM.ca_cert).exists():
        show("fail", ".env", f"LLM_CA_CERT points to a missing file: {LLM.ca_cert}", fix="Fix the path, or clear it.")
        return False
    show("ok", ".env", f"{LLM.model} at {LLM.base_url} (key hidden)")
    return True


def check_store() -> bool:
    from agent import business, knowledge
    from agent.config import STORE

    try:
        name = business.get("name")
    except Exception as err:  # noqa: BLE001
        show("fail", "business.yaml", str(err)[:200], fix="Fix the YAML (indentation and colons matter), or `git checkout business.yaml`.")
        return False
    articles = sorted(Path(knowledge.ARTICLES_DIR).glob("*.md"))
    if not articles:
        show("fail", "Help articles", f"none in {Path(knowledge.ARTICLES_DIR).relative_to(ROOT)}",
             fix="They ship with the repo. Run `git status` to see if they were deleted.")
        return False
    query = (business.get("examples") or {}).get("search") or knowledge.load_articles()[0]["title"]
    hits = knowledge.search(query)
    if not hits:
        show("fail", "Help articles", f"{len(articles)} found, but search returns nothing for {query!r}")
        return False
    where = f" (STORE={STORE.name}; check it with `uv run python scripts/check_store.py`)" if STORE.name else ""
    show("ok", "Help articles", f"{name}: {len(articles)} articles, search works{where}")
    return True


def check_tests() -> bool:
    import importlib.util
    fast = ["-n", "auto", "--dist", "worksteal"] if importlib.util.find_spec("xdist") else []  # a process per core: about 3 times faster
    # without what this process read from .env: the tests never read it (tests/conftest.py), so they see what CI sees
    from agent.config import FROM_DOTENV
    env = {k: v for k, v in os.environ.items() if k not in FROM_DOTENV} | {"IGNORE_DOTENV": "1"}
    result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *fast], env=env,
                            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")  # not the Windows code page
    last = (result.stdout.strip().splitlines() or ["no output"])[-1]
    if result.returncode != 0:
        show("fail", "Tests", last, fix="Run `uv run pytest -q` to see which test fails and why.")
        return False
    show("ok", "Tests", last)
    return True


def check_site_url(env=os.environ) -> bool:
    """SITE_URL is the address the site puts in canonicals, the sitemap, llms.txt and the Markdown copies (seo.py).
    Unset, they use the address each request came in on: fine on a laptop, but behind a host's proxy that can be
    the internal one, or http. A warning, never a failure: the site runs either way."""
    import urllib.parse
    url = env.get("SITE_URL", "").strip()
    hosted = env.get("HOSTED", "").strip().lower() in ("1", "true", "yes", "on")
    if not url:
        if hosted:
            show("warn", "SITE_URL", "not set on a hosted site",
                 fix="Set it to the public address, e.g. SITE_URL=https://agentclassroom.dev, or search engines\n"
                     "and agents may be sent to the address your host's proxy uses inside.")
        return True
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" and parts.hostname not in ("localhost", "127.0.0.1"):
        show("warn", "SITE_URL", url, fix="Use the https address: links in the sitemap and llms.txt start with it.")
    elif parts.path.strip("/") or parts.query:
        show("warn", "SITE_URL", url, fix="Just the address, no path: every page's link is SITE_URL plus its own path.")
    else:
        show("ok", "SITE_URL", url)
    return True


def check_port() -> bool:
    with socket.socket() as s:
        busy = s.connect_ex(("127.0.0.1", PORT)) == 0
    if busy:
        show("warn", f"Port {PORT}", "already in use",
             fix=f"If that's the workshop, you're set: open http://localhost:{PORT}. "
                 f"Otherwise start it on another port: --port 8801")
    else:
        show("ok", f"Port {PORT}", "free")
    return True


def main() -> int:
    offline = "--offline" in sys.argv
    # The pre-push hook and publish.py have just run the suite on this commit; the tests ignore .env, so the .env setup
    # wrote can't change it, and running it again would only take minutes
    skip_tests = "--skip-tests" in sys.argv
    print(f"Checking the workshop in {ROOT}\n")
    ok = check_python() and check_packages()
    ok = check_uv() and ok
    if ok:
        ok = check_store() and ok
        if skip_tests:
            show("warn", "Tests", "skipped (--skip-tests: they just ran)")
        else:
            ok = check_tests() and ok
        env_ok = check_env()
        ok = env_ok and ok
        if offline:
            show("warn", "Model", "skipped (--offline)")
        elif env_ok:
            ok = check_model() and ok
        check_site_url()
        check_port()
    print()
    if ok:
        print("All green. Start the site:\n")
        print(f"    uv run uvicorn server:app --port {PORT} --reload\n")
        print(f"then open http://localhost:{PORT} and click the chat bubble.")
        return 0
    print("Fix the first FAIL above, then run doctor again:  uv run python scripts/doctor.py")
    return 1


if __name__ == "__main__":
    sys.exit(main())
