"""Give each blog reference an archived copy (`archive:`), so a source that moves or changes still reads as we cited it.

For every `refs:` and `sources:` entry without an `archive:` line, this asks the Wayback Machine for its closest
existing snapshot (https://archive.org/wayback/available) and writes the snapshot's link under the entry's `url:`.
It never asks the archive to take a new snapshot. A source with no snapshot is listed, so you can save one by hand
at https://web.archive.org/save if you want it. Rerun it after adding references:

    uv run python scripts/blog_archive.py           # every post
    uv run python scripts/blog_archive.py --dry-run # list what it would add
"""
import argparse
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LISTS = ("refs:", "sources:")


def snapshot(url: str) -> str | None:
    q = "https://archive.org/wayback/available?url=" + urllib.parse.quote(url, safe="")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(q, headers={"User-Agent": "blog-archive-check"}),
                                        timeout=30) as r:
                got = json.load(r).get("archived_snapshots", {}).get("closest") or {}
            break
        except OSError:
            time.sleep(2 + attempt * 3)
    else:
        return None
    if got.get("available") and str(got.get("status")) == "200":
        return got["url"].replace("http://", "https://", 1)
    return None


def fill(path: Path, dry: bool) -> tuple[int, list[str]]:
    lines = path.read_text(encoding="utf-8").split("\n")
    out, added, missing, block, i = [], 0, [], None, 0
    end = lines.index("---", 1)  # front matter only
    while i < len(lines):
        line = lines[i]
        out.append(line)
        if 0 < i < end:
            if re.match(r"^\S", line):
                block = line.strip() if line.strip() in LISTS else None
            m = re.match(r"^    url: (\S+)\s*$", line)
            if block and m:
                rest = []  # the entry's other lines, up to the next entry or key
                for j in range(i + 1, end):
                    if re.match(r"^  - |^\S", lines[j]):
                        break
                    rest.append(lines[j])
                entry_has = any(x.startswith("    archive:") for x in rest)
                if not entry_has:
                    snap = snapshot(m.group(1))
                    if snap:
                        out.append(f"    archive: {snap}")
                        added += 1
                    else:
                        missing.append(m.group(1))
                    time.sleep(0.5)  # be polite to a free service
        i += 1
    if added and not dry:
        path.write_text("\n".join(out), encoding="utf-8")
    return added, missing


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("only", nargs="*", help="post slugs (default: all)")
    args = ap.parse_args()
    total = 0
    for path in sorted((ROOT / "blog").glob("*.md")):
        if path.name == "README.md" or (args.only and path.stem not in args.only):
            continue
        added, missing = fill(path, args.dry_run)
        total += added
        print(f"{path.stem}: {added} archived" + (f"; no snapshot for {', '.join(missing)}" if missing else ""))
    print(f"{total} archive links {'found' if args.dry_run else 'added'}")


if __name__ == "__main__":
    main()
