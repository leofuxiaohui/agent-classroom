"""Tell Bing and the other IndexNow engines (indexnow.org) which pages of the live site changed, so they crawl them now
instead of whenever they next come by. ChatGPT search and Copilot answer from Bing's index, so this is how a new post
reaches AI answers fast. Run it after a production deploy:

    uv run python scripts/indexnow.py            # pages whose sitemap date is in the last 3 days
    uv run python scripts/indexnow.py --all      # every page in the sitemap (the first time)

It reads the live sitemap, so it sends only addresses the site really serves. The key is seo.INDEXNOW_KEY, served at
/<key>.txt. Google doesn't take IndexNow: it reads the sitemap that Search Console has.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import seo  # noqa: E402

SITE = "https://agentclassroom.dev"
ENDPOINT = "https://api.indexnow.org/indexnow"


def changed(sitemap: str, since: date | None) -> list[str]:
    """The sitemap's addresses, only those dated `since` or later (all of them when `since` is None)."""
    urls = []
    for row in re.findall(r"<url>(.*?)</url>", sitemap, re.S):
        loc = re.search(r"<loc>(.*?)</loc>", row).group(1)
        mod = re.search(r"<lastmod>(\d{4}-\d{2}-\d{2})</lastmod>", row)
        if since is None or (mod and date.fromisoformat(mod.group(1)) >= since):
            urls.append(loc.replace("&amp;", "&"))
    return urls


def payload(site: str, urls: list[str]) -> dict:
    return {"host": urlparse(site).netloc, "key": seo.INDEXNOW_KEY,
            "keyLocation": f"{site}/{seo.INDEXNOW_KEY}.txt", "urlList": urls}


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "agentclassroom-indexnow"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--all", action="store_true", help="send every page in the sitemap")
    ap.add_argument("--days", type=int, default=3, help="send pages dated in the last N days (default 3)")
    ap.add_argument("--site", default=SITE)
    args = ap.parse_args()
    site = args.site.rstrip("/")
    if get(f"{site}/{seo.INDEXNOW_KEY}.txt").strip() != seo.INDEXNOW_KEY:
        print(f"{site}/{seo.INDEXNOW_KEY}.txt doesn't serve the key yet: deploy first.")
        return 1
    urls = changed(get(f"{site}/sitemap.xml"), None if args.all else date.today() - timedelta(days=args.days))
    if not urls:
        print("No page changed in that window: nothing sent.")
        return 0
    req = urllib.request.Request(ENDPOINT, data=json.dumps(payload(site, urls)).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            status = r.status
    except urllib.error.HTTPError as e:
        print(f"IndexNow said {e.code}: {e.read().decode('utf-8', 'replace')[:300]}")
        return 1
    print(f"IndexNow took {len(urls)} page(s) ({status}).")  # 200 or 202: received; 202 while the key is being checked
    return 0


if __name__ == "__main__":
    sys.exit(main())
