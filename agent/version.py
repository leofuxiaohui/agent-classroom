"""Which version of the agent answered: a short hash of everything it reads.

Changes when the agent's code, its prompt or your store's files change. Every trace records it, so you can
compare "before the change" with "after", and evals use it to tell fresh results from stale ones.
"""
import hashlib

from .config import ROOT, STORE

_cache: dict = {}


def _files() -> list:
    from .knowledge import article_paths, members_paths  # your copy of an article counts: it's what the agent reads
    agent = ROOT / "agent"
    files = [*agent.glob("*.py"), agent / "prompt.md", STORE.business, STORE.orders, *article_paths(), *members_paths()]
    return sorted(p for p in set(files) if p.exists())


def version() -> str:
    files = _files()
    stamp = tuple((str(p), p.stat().st_mtime_ns, p.stat().st_size) for p in files)
    if _cache.get("stamp") != stamp:  # only re-read the files when one changed
        h = hashlib.sha256()
        for p in files:
            h.update(p.name.encode() + b"\0" + p.read_bytes() + b"\0")
        _cache.update(stamp=stamp, value=h.hexdigest()[:16])
    return _cache["value"]
