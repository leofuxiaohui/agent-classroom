"""Settings: the model connection (from .env) and the switches.

The switches turn each part of the agent on or off, so you can break one part
and watch what changes. The server lets you flip them at runtime from the Traces page (/traces).
"""
import os
from dataclasses import dataclass, asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


# The keys this process took from .env, not from the real environment: doctor hands the tests an environment
# without them (scripts/doctor.py), so a test sees the same settings on every machine, .env or not.
FROM_DOTENV: set[str] = set()


def _load_env(path: Path) -> None:
    """Tiny .env reader (KEY=value lines). Real environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() not in os.environ:
            os.environ[key.strip()] = value.strip()
            FROM_DOTENV.add(key.strip())


# The tests set IGNORE_DOTENV=1 (tests/conftest.py), and every process they start inherits it: they never read .env,
# so it can't change a result. That is why the pre-push hook runs the suite once, not again after setup writes a .env.
if os.environ.get("IGNORE_DOTENV") != "1":
    _load_env(ROOT / ".env")


@dataclass(frozen=True)
class StoreFiles:
    """Where the store lives: its rules, help articles, orders and eval cases.

    Blank STORE (the default) is Copper Pot, the workshop store, spread over the repo. STORE=stores/<name>
    in .env points at your own store's folder instead (see MAKE_IT_YOURS.md), all in one place:
        stores/<name>/business.yaml   articles/*.md   orders.csv   products.json   cases.yaml   search.yaml
    What people do in your store (tickets, chats, returns, carts) goes in its live/ folder, so the Help desk and the
    CRM never show Copper Pot's.
    """
    name: str           # "" for Copper Pot, else the STORE value
    business: Path
    articles: Path
    orders: Path
    products: Path      # the catalog: what you sell, prices, stock (optional; without it Penny can't quote prices)
    cases: Path         # the cases that ship with the store
    my_cases: Path      # where "Turn into an eval case" adds new ones
    search_tests: Path | None  # your search checks (query -> article), for scripts/check_store.py
    live: Path          # what the store writes as people use it: tickets, credits, chats, returns, carts, demo orders


def store_files(store: str = "") -> StoreFiles:
    store = store.strip()
    if not store:
        return StoreFiles("", ROOT / "business.yaml", ROOT / "data" / "articles", ROOT / "data" / "orders.json",
                          ROOT / "data" / "products.json", ROOT / "evals" / "cases.yaml", ROOT / "evals" / "my_cases.yaml", None,
                          ROOT / "data")
    d = ROOT / store  # a relative path is inside the repo; an absolute one works too
    orders = d / "orders.csv" if (d / "orders.csv").exists() or not (d / "orders.json").exists() else d / "orders.json"
    return StoreFiles(store, d / "business.yaml", d / "articles", orders, d / "products.json", d / "cases.yaml", d / "cases.yaml",
                      d / "search.yaml", d / "live")


STORE = store_files(os.environ.get("STORE", ""))
if STORE.business.exists():  # a mistyped STORE makes no folder
    STORE.live.mkdir(exist_ok=True)


@dataclass
class LLMSettings:
    base_url: str = os.environ.get("LLM_BASE_URL", "")
    api_key: str = os.environ.get("LLM_API_KEY", "")
    model: str = os.environ.get("LLM_MODEL", "")
    ca_cert: str = os.environ.get("LLM_CA_CERT", "")
    # Proxies such as LiteLLM cache identical requests. Repeats then return the same answer, which hides
    # how much the model varies. "1" asks the API to skip its cache. Leave it off for OpenAI itself
    # (it rejects the extra field).
    no_cache: bool = os.environ.get("LLM_NO_CACHE", "").lower() in ("1", "true", "yes", "on")
    # Seconds to wait for one model call before giving up and retrying (twice). A stalled API otherwise
    # holds a turn for the whole wait, which a caller on the phone hears as silence.
    timeout: float = float(os.environ.get("LLM_TIMEOUT") or 60)
    # Other models to offer in the Model switch on the Agent page (comma-separated ids your endpoint serves).
    other_models: str = os.environ.get("LLM_MODELS", "")
    # A second model to try when the first one errors (challenges/test_day8_fallback_model.py). Blank = no fallback.
    fallback_model: str = os.environ.get("LLM_FALLBACK_MODEL", "")

    @property
    def models(self) -> list[str]:
        return [m.strip() for m in self.other_models.split(",") if m.strip() and m.strip() != self.model]


@dataclass
class Switches:
    """Each switch is one part of the agent. All on = the finished agent."""
    knowledge: bool = True     # Context: may it search the help center?
    tools: bool = True         # Tools: may it look up orders and start returns?
    guardrails: bool = True    # Guardrails: are the rules enforced in code?
    instructions: bool = True  # Context: does it get the full support playbook (vs. one line)?
    page_context: bool = True  # Context: does it know which shop page the customer has open?
    search: str = "keywords"   # Context: how it searches the help center: keywords, vectors or hybrid (Unit 21)
    skills: bool = False       # Context: keep some know-how out of the prompt until she loads it (Unit 22, agent/skills/)
    max_steps: int = 6         # Loop limit: most model calls allowed in one turn
    model: str = ""            # Model: which model answers (blank = LLM_MODEL from .env)
    prompt: str = ""           # Instructions: a prompt from the Prompt playground (blank = agent/prompt.md)

    def to_dict(self) -> dict:
        return asdict(self)

    def update(self, changes: dict) -> None:
        for key, value in changes.items():
            if not hasattr(self, key):
                raise KeyError(f"unknown switch: {key}")
            current = getattr(self, key)
            if isinstance(current, bool):
                # bool("false") is True, so parse strings explicitly
                value = value if isinstance(value, bool) else str(value).lower() in ("1", "true", "on", "yes")
            value = type(current)(value)
            if key == "search" and value not in ("keywords", "vectors", "hybrid"):
                raise ValueError(f"search is keywords, vectors or hybrid, not {value!r}")
            setattr(self, key, value)


LLM = LLMSettings()
