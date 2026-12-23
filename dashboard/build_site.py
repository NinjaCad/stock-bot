"""Writes a copy of the dashboard that needs no server, for GitHub Pages.

    python3 dashboard/build_site.py site

.github/workflows/pages.yml runs this on a schedule. Each run saves the latest prices, holdings and headlines into the
page's data files. If a feed does not answer, the last good copy is kept along with the time it was fetched.
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import feeds
import results
import serve
import signals

LAST = signals.CACHE / "last_feeds.json"
FEEDS = {"quotes": feeds.quotes, "headlines": feeds.headlines}


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, allow_nan=False, separators=(",", ":")))


def restore():
    """Start from the last good prices and headlines, so a failed fetch shows old data with its real time."""
    if LAST.exists():
        for name, kept in json.loads(LAST.read_text()).items():
            FEEDS[name].value, FEEDS[name].at = kept["data"], kept["at"]


def main(out):
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(signals.HERE / "static", out)
    page = out / "index.html"
    html = page.read_text()
    marked = html.replace('<html lang="en">', '<html lang="en" data-web>')
    assert marked != html
    page.write_text(marked)

    p = subprocess.run([sys.executable, str(signals.HERE / "signals.py")])
    if p.returncode:
        serve.SIGNALS.error = "The signal update failed"
        print("::warning::Holdings could not be updated")
    restore()
    save(out / "data/live.json", serve.live())
    save(out / "data/news.json", serve.news())
    for name, feed in FEEDS.items():
        if feed.error:
            print(f"::warning::{name}: {feed.error}")
    save(LAST, {n: {"data": f.value, "at": f.at} for n, f in FEEDS.items() if f.value})

    found = results.load()
    save(out / "data/strategies.json", found)
    for r in found["now"]:
        save(out / "data/strategy" / f"{r['key']}.json", serve.detail(r["key"]))
    print(f"Built {out} at {time.strftime('%Y-%m-%d %H:%M:%S %Z')}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    target = Path(sys.argv[1]).resolve()
    if target.exists() and not (target / "app.js").exists():
        sys.exit(f"{target} already exists and is not a built site")   # never clear someone else's folder
    main(target)
