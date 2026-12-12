"""Setup: connect the workshop to a model in about a minute.

    uv run python scripts/setup.py
    uv run python scripts/setup.py --no-check   # write .env but don't run the doctor

It asks which provider you use, finds the models it serves, asks for your API key
(typing is hidden and the key is never printed), writes .env, then runs the doctor.
Run it again any time to switch provider or model; pressing Enter keeps what you have.
"""
import getpass
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / ".env"
EXAMPLE = ROOT / ".env.example"

PROVIDERS = [
    # (label, base URL, needs a key, models to prefer when the provider serves them, note)
    ("OpenAI", "https://api.openai.com/v1", True, ["gpt-4.1-mini", "gpt-4o-mini"],
     "Get a key at https://platform.openai.com/api-keys"),
    ("OpenRouter (one key, many models)", "https://openrouter.ai/api/v1", True,
     ["anthropic/claude-haiku-4.5", "openai/gpt-4.1-mini"], "Get a key at https://openrouter.ai/keys"),
    ("Ollama (a model on this computer)", "http://localhost:11434/v1", False, ["qwen2.5:7b", "llama3.1:8b"],
     "Install from https://ollama.com, then run: ollama pull qwen2.5:7b"),
    ("Another OpenAI-compatible endpoint (Azure, a proxy, ...)", "", True, [],
     "Ask whoever runs it for the base URL (it usually ends in /v1), a key and a model id."),
]


def ask(question: str, default: str = "") -> str:
    hint = f" [{default}]" if default else ""
    answer = input(f"{question}{hint}: ").strip()
    return answer or default


def ask_secret(question: str) -> str:
    # getpass hides typing in a terminal; when input is piped (tests, CI) read it plainly.
    if sys.stdin.isatty():
        return getpass.getpass(f"{question}: ").strip()
    print(f"{question}: ", end="", flush=True)
    return sys.stdin.readline().strip()


def read_env(path: Path) -> dict:
    values = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
    return values


def write_env(values: dict) -> None:
    """Fill the .env.example template, so .env keeps its comments. Keys not in the template go at the end."""
    lines, seen = [], set()
    for line in EXAMPLE.read_text(encoding="utf-8").splitlines():
        key = line.split("=", 1)[0].strip()
        if "=" in line and not line.lstrip().startswith("#"):
            lines.append(f"{key}={values.get(key, '')}")
            seen.add(key)
        else:
            lines.append(line)
    lines += [f"{k}={v}" for k, v in values.items() if k not in seen]
    ENV.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    if os.name != "nt":
        ENV.chmod(0o600)  # only you can read the file with your key in it


def clean_key(key: str) -> str:
    key = key.strip().strip("'\"")
    return key.removeprefix("Bearer ").strip()


def list_models(base_url: str, key: str, ca_cert: str) -> tuple[list[str] | None, str]:
    """Ask the endpoint which models it serves. Returns (models or None, a problem in plain English)."""
    try:
        resp = httpx.get(f"{base_url.rstrip('/')}/models", headers={"Authorization": f"Bearer {key}"},
                         timeout=15, verify=ca_cert or True)
    except httpx.ConnectError as err:
        if "certificate" in str(err).lower():
            return None, "certificate check failed; if your endpoint uses its own certificate, set its CA bundle (next question)"
        return None, f"can't reach {base_url}"
    except httpx.HTTPError as err:
        return None, f"{type(err).__name__} talking to {base_url}"
    if resp.status_code in (401, 403):
        return None, "the key was rejected"
    if resp.status_code != 200:
        return None, f"{base_url}/models answered {resp.status_code}"
    try:
        models = sorted({m["id"] for m in resp.json().get("data", [])})
    except (ValueError, KeyError, TypeError, AttributeError):
        return None, "the answer wasn't a model list"
    return models, ""


def pick_model(models: list[str] | None, preferred: list[str], current: str) -> str:
    models = models or None  # an empty list (e.g. Ollama before a pull) can't help: accept any id
    default = current if current and (models is None or current in models) else next(
        (m for m in preferred if models and m in models), "")
    if models:
        print(f"\nIt serves {len(models)} models:")
        if len(models) <= 12:
            for m in models:
                print(f"  - {m}")
        elif len(models) <= 60:
            print(textwrap.fill(", ".join(models), width=100, initial_indent="  ", subsequent_indent="  ",
                                break_on_hyphens=False, break_long_words=False))
        print("Pick a small, fast one that supports tool calling (names with mini, haiku, flash or small)."
              + (" Type part of a name to search." if len(models) > 12 else ""))
    while True:
        answer = ask("Model id", default)
        if not answer:
            print("  A model id is required.")
            continue
        if models is None or answer in models:
            return answer
        matches = [m for m in models if answer.lower() in m.lower()]
        if len(matches) == 1:
            print(f"  Using {matches[0]}")
            return matches[0]
        if matches:
            print(f"  {len(matches)} matches:", ", ".join(matches[:15]) + (" ..." if len(matches) > 15 else ""))
        else:
            print(f"  No model contains '{answer}'. Try a shorter word.")


def main() -> int:
    print("Connect the workshop to a model. Press Enter to accept the value in [brackets].\n")
    old = read_env(ENV)
    if old.get("LLM_BASE_URL"):
        print(f"You already have a .env: {old.get('LLM_MODEL') or '(no model)'} at {old['LLM_BASE_URL']}.\n"
              "Press Enter at every question to keep it. Or stop here (Ctrl+C) and just check it:\n"
              "  uv run python scripts/doctor.py\n")
    current = next((i for i, p in enumerate(PROVIDERS, 1) if p[1] and p[1] == old.get("LLM_BASE_URL")),
                   4 if old.get("LLM_BASE_URL") else 1)
    for i, (label, *_rest) in enumerate(PROVIDERS, 1):
        print(f"  {i}. {label}")
    while (choice := ask("\nWhich provider", str(current))) not in {"1", "2", "3", "4"}:
        print("  Type 1, 2, 3 or 4.")
    label, base_url, needs_key, preferred, note = PROVIDERS[int(choice) - 1]
    same_provider = int(choice) == current and bool(old.get("LLM_BASE_URL"))
    print(f"\n{note}")

    if not base_url:
        base_url = ask("Base URL", old.get("LLM_BASE_URL", "") if same_provider else "")
        while not base_url.startswith(("http://", "https://")):
            base_url = ask("Base URL (starts with https://)")
    base_url = base_url.rstrip("/")
    ca_cert = old.get("LLM_CA_CERT", "") if same_provider else ""

    def fetch_models(key: str) -> tuple[list[str] | None, str]:
        nonlocal ca_cert
        models, problem = list_models(base_url, key, ca_cert)
        if "certificate" in problem:
            print(f"  Couldn't connect: {problem}.")
            ca_cert = ask("Path to the CA bundle (Enter to skip)", ca_cert)
            if ca_cert and not Path(ca_cert).exists():
                print(f"  No file at {ca_cert}; leaving it blank.")
                ca_cert = ""
            models, problem = list_models(base_url, key, ca_cert)
        return models, problem

    if needs_key:
        keep = same_provider and old.get("LLM_API_KEY")
        while True:
            key = clean_key(ask_secret("API key (hidden" + (", Enter keeps the current one)" if keep else ")")))
            key = key or (old["LLM_API_KEY"] if keep else "")
            if not key:
                print("  A key is required for this provider.")
                continue
            models, problem = fetch_models(key)
            if problem == "the key was rejected":
                print("  The provider rejected that key. Paste it again (check for a missing character).")
                keep = False
                continue
            break
    else:
        key = "ollama"
        models, problem = fetch_models(key)

    if problem:
        print(f"  Couldn't list models ({problem}). You can still type a model id; the doctor will test it.")
    if models == [] and not needs_key:
        print("  Ollama has no models yet. In another terminal run:  ollama pull qwen2.5:7b")
    model = pick_model(models, preferred, old.get("LLM_MODEL", "") if same_provider else "")

    values = dict(old)
    values.update(LLM_BASE_URL=base_url, LLM_API_KEY=key, LLM_MODEL=model, LLM_CA_CERT=ca_cert)
    if not same_provider:
        values["LLM_MODELS"] = ""  # the old provider's model ids won't exist on the new one
        values["LLM_NO_CACHE"] = ""
    if int(choice) == 4:
        print("\nSome proxies (LiteLLM, for example) cache replies, so asking the same question twice returns the same copy.")
        cached = ask("Turn that cache off for honest repeat runs? Only for LiteLLM-style proxies (y/n)",
                     "y" if values.get("LLM_NO_CACHE") else "n")
        values["LLM_NO_CACHE"] = "1" if cached.lower().startswith("y") else ""
    write_env(values)
    print(f"\nWrote .env ({model} at {base_url})."
          + (" Your key is in it and nowhere else; .env is never committed." if needs_key else ""))
    if "--no-check" in sys.argv:
        return 0
    print("Running the doctor...\n")
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "doctor.py")], cwd=ROOT).returncode


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Nothing was written unless it said 'Wrote .env'.")
        sys.exit(130)
