"""The business: facts and rules from business.yaml, the one file you edit to make it yours.

Code reads the rules from here (return window, own sales channels, safety words),
so changing the store never means hunting through the code for hardcoded values.
"""
import yaml

from .config import STORE

BUSINESS_FILE = STORE.business
_cache: dict = {}


def load() -> dict:
    """Re-read when the file changes, so an edit shows up in the very next chat message."""
    if not BUSINESS_FILE.exists():
        raise FileNotFoundError(f"No business.yaml at {BUSINESS_FILE}. Check STORE in .env (see MAKE_IT_YOURS.md).")
    mtime = BUSINESS_FILE.stat().st_mtime
    if _cache.get("mtime") != mtime:
        _cache.update(mtime=mtime, data=_parse())
    return _cache["data"]


def _parse() -> dict:
    data = yaml.safe_load(BUSINESS_FILE.read_text(encoding="utf-8"))
    missing = [k for k in ("name", "own_channels", "returns", "safety_phrases", "safety_reply") if k not in data]
    if missing:
        raise ValueError(f"business.yaml is missing: {', '.join(missing)}")
    return data


def get(key: str, default=None):
    return load().get(key, default)
