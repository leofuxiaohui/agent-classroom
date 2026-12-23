"""New store: copy the starter into stores/<name>/ and point the agent at it.

    uv run python scripts/new_store.py my-bakery          # make stores/my-bakery/ and switch to it
    uv run python scripts/new_store.py --use my-bakery    # switch to a store you already made
    uv run python scripts/new_store.py --use copper-pot   # back to the workshop store

It sets STORE in .env. Restart the website after switching (Ctrl+C, then start it again).
The full guide is MAKE_IT_YOURS.md.
"""
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORES = ROOT / "stores"
STARTER = STORES / "_starter"
ENV = ROOT / ".env"
WORKSHOP = ("copper-pot", "copper", "default", "")


def set_store(value: str) -> None:
    """Set STORE=value in .env, keeping every other line (and your key) as it is."""
    lines = ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []
    for i, line in enumerate(lines):
        if re.match(r"\s*STORE\s*=", line):
            lines[i] = f"STORE={value}"
            break
    else:
        lines += ["# Which store the agent runs: blank = Copper Pot, or stores/<name> (see MAKE_IT_YOURS.md)", f"STORE={value}"]
    ENV.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def use(name: str) -> int:
    if name in WORKSHOP:
        set_store("")
        print("Switched to Copper Pot (STORE is blank in .env). Restart the website to see it.")
        return 0
    folder = STORES / name
    if not (folder / "business.yaml").exists():
        made = sorted(p.name for p in STORES.iterdir() if p.is_dir() and not p.name.startswith("_")) if STORES.exists() else []
        print(f"There's no store called {name}." + (f" Yours: {', '.join(made)}." if made else "")
              + f"\nMake it: uv run python scripts/new_store.py {name}")
        return 2
    set_store(f"stores/{name}")
    print(f"Switched to stores/{name}. Restart the website to see it.")
    return 0


def new(name: str) -> int:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}", name) or name in WORKSHOP:
        print("Pick a short name in lowercase letters, digits and dashes, like my-bakery.")
        return 2
    folder = STORES / name
    if folder.exists():
        print(f"stores/{name} already exists. Switch to it: uv run python scripts/new_store.py --use {name}")
        return 2
    shutil.copytree(STARTER, folder, ignore=shutil.ignore_patterns("live"))  # live/: tickets and chats from trying the starter
    set_store(f"stores/{name}")
    print(f"""Made stores/{name}/ from the starter (a demo plant shop, so it works right away), and set
STORE=stores/{name} in .env.

  stores/{name}/business.yaml   your rules and facts: name, returns, warranty, safety words
  stores/{name}/articles/       your help articles, one Markdown file each
  stores/{name}/orders.csv      your orders (a spreadsheet export works)
  stores/{name}/products.json   what you sell and the price, so the assistant can answer shoppers
  stores/{name}/cases.yaml      your eval cases
  stores/{name}/search.yaml     questions your search must answer

Next:
  1. Restart the website (Ctrl+C, then: uv run uvicorn server:app --port 8800) and open http://localhost:8800/shop
  2. Change the files above, one at a time. After each change, run:
       uv run python scripts/check_store.py
  3. Make the return-rule cases from your orders, then run the evals:
       uv run python scripts/new_case.py --starter
       uv run python evals/run_evals.py --repeat 3

The full guide is MAKE_IT_YOURS.md.""")
    return 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if argv else 2
    if argv[0] == "--use":
        return use(argv[1] if len(argv) > 1 else "")
    return new(argv[0])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
