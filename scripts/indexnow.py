"""Tell Bing and the other IndexNow engines (indexnow.org) which pages of the live site changed, so they crawl them now
instead of whenever they next come by. ChatGPT search and Copilot answer from Bing's index, so this is how a new post
reaches AI answers fast. Run it after a production deploy:

    uv run python scripts/indexnow.py            # pages whose words changed since the last ping, new and removed ones
    uv run python scripts/indexnow.py --all      # every page in the sitemap
    uv run python scripts/indexnow.py --remember # send nothing: take the live pages as already sent

It reads the live sitemap, so it sends only addresses the site really serves, and compares each page's words with the
ones it sent last (data/indexnow.json, on the machine that deploys). It used to send every page dated in the last 3 days
after each deploy: 1,032 addresses in 4 days for 78 pages, none crawled (2026-12-24). IndexNow's FAQ asks for changed
pages only, since each address uses up the site's crawl quota. The key is seo.INDEXNOW_KEY, served at /<key>.txt.
Google doesn't take IndexNow: it reads the sitemap that Search Console has.
"""
import argparse
import hashlib
import html
import json
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import seo  # noqa: E402

SITE = "https://agentclassroom.dev"
ENDPOINT = "https://api.indexnow.org/indexnow"
SENT = ROOT / "data" / "indexnow.json"  # {address: fingerprint of the words last sent}


def addresses(sitemap: str) -> list[str]:
    return [html.unescape(u) for u in re.findall(r"<loc>(.*?)</loc>", sitemap)]


def fingerprint(page: str) -> str:
    """A page's title, description and the words in its <main>: a new menu, style or script doesn't change it."""
    head = re.findall(r'(?s)<title>.*?</title>|<meta name="description"[^>]*>', page)
    body = re.sub(r"(?s)<(script|style|svg|template)\b.*?</\1>|<!--.*?-->", " ", page)
    main = re.search(r"(?s)<main\b.*</main>", body)
    words = html.unescape(re.sub(r"<[^>]+>", " ", main.group(0) if main else body)).split()
    return hashlib.sha256(" ".join([*head, *words]).encode("utf-8")).hexdigest()[:16]


def to_send(now: dict[str, str | None], sent: dict[str, str]) -> list[str]:
    """New and changed pages, then the ones that left the sitemap. A page that didn't load (None) waits."""
    return [u for u, f in now.items() if f and sent.get(u) != f] + [u for u in sent if u not in now]


def remembered(now: dict[str, str | None], sent: dict[str, str]) -> dict[str, str]:
    """What to compare with next time: a page that didn't load keeps its old fingerprint."""
    kept = {u: f or sent.get(u) for u, f in now.items()}
    return {u: f for u, f in kept.items() if f}


def load(path: Path) -> dict[str, str]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def payload(site: str, urls: list[str]) -> dict:
    return {"host": urlparse(site).netloc, "key": seo.INDEXNOW_KEY,
            "keyLocation": f"{site}/{seo.INDEXNOW_KEY}.txt", "urlList": urls}


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "agentclassroom-indexnow"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def read(url: str) -> str | None:
    for _ in range(2):  # right after a deploy the site is cold, and a page can time out once
        try:
            return fingerprint(get(url))
        except (OSError, ValueError):
            pass
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--all", action="store_true", help="send every page in the sitemap")
    ap.add_argument("--remember", action="store_true", help="send nothing, and take the live pages as already sent")
    ap.add_argument("--site", default=SITE)
    args = ap.parse_args()
    site = args.site.rstrip("/")
    if get(f"{site}/{seo.INDEXNOW_KEY}.txt").strip() != seo.INDEXNOW_KEY:
        print(f"{site}/{seo.INDEXNOW_KEY}.txt doesn't serve the key yet: deploy first.")
        return 1
    pages = addresses(get(f"{site}/sitemap.xml"))
    if not pages:
        print("IndexNow: the sitemap lists no pages, so nothing was sent.")
        return 1
    with ThreadPoolExecutor(8) as pool:
        now = dict(zip(pages, pool.map(read, pages)))
    unread = [u for u, f in now.items() if not f]
    if unread:
        print(f"IndexNow: {len(unread)} page(s) didn't load and wait for the next ping: {', '.join(unread[:5])}")
    everything = load(SENT)
    sent = {u: f for u, f in everything.items() if u.startswith(f"{site}/")}
    others = {u: f for u, f in everything.items() if u not in sent}
    urls = to_send(now, {} if args.all else sent)
    if urls and not args.remember:
        req = urllib.request.Request(ENDPOINT, data=json.dumps(payload(site, urls)).encode("utf-8"), method="POST",
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                status = r.status
        except urllib.error.HTTPError as e:
            print(f"IndexNow said {e.code}: {e.read().decode('utf-8', 'replace')[:300]}")
            return 1  # nothing is remembered, so the next ping sends them again
        shown = ", ".join(urlparse(u).path or "/" for u in urls[:8]) + (", ..." if len(urls) > 8 else "")
        print(f"IndexNow took {len(urls)} page(s) ({status}): {shown}")  # 202: received, while the key is being checked
    elif not args.remember:
        print("IndexNow: no page's words changed since the last ping, so nothing was sent.")
    SENT.parent.mkdir(parents=True, exist_ok=True)
    SENT.write_text(json.dumps({**others, **remembered(now, sent)}, indent=1, sort_keys=True), encoding="utf-8")
    if args.remember:
        print(f"IndexNow: {len(pages) - len(unread)} page(s) remembered as sent, nothing sent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
