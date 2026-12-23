"""Builds the dashboard as plain files for GitHub Pages.

    python3 dashboard/build_site.py site

.github/workflows/pages.yml runs this on a schedule. Each run saves the latest prices, holdings and headlines into the
page's data files. If a feed does not answer, the last good copy is kept along with the time it was fetched.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import feeds
import history
import signals
import snapshot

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


def stamp(out):
    """Name each file with a version, so a browser never runs an old saved copy against new data."""
    files = ["style.css", "charts.js", "app.js"]
    v = hashlib.sha256(b"".join((out / f).read_bytes() for f in files)).hexdigest()[:10]
    for page, names in (("app.js", ["./charts.js"]), ("index.html", ["style.css", "app.js"])):
        text = (out / page).read_text()
        for n in names:
            old = f"'{n}'" if page == "app.js" else f'"{n}"'
            if text.count(old) != 1:
                raise ValueError(f"{n} should appear once in {page}")
            text = text.replace(old, f"{old[:-1]}?v={v}{old[-1]}")
        (out / page).write_text(text)


def main(out):
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(signals.HERE / "static", out)
    stamp(out)
    p = subprocess.run([sys.executable, str(signals.HERE / "signals.py")])
    error = "The signal update failed" if p.returncode else None
    if error:
        print("::warning::Holdings could not be updated")
    restore()
    feeds.quotes(tuple(t for t, _ in snapshot.INDEXES))
    found = snapshot.strategies()
    save(out / "data/strategies.json", found)
    save(out / "data/live.json", snapshot.live(found, error))
    save(out / "data/news.json", snapshot.news(found))
    save(out / "data/paper.json", snapshot.paper_page(found))
    history.update(out / "data")
    for name, feed in FEEDS.items():
        if feed.error:
            print(f"::warning::{name}: {feed.error}")
    save(LAST, {n: {"data": f.value, "at": f.at} for n, f in FEEDS.items() if f.value})

    for r in found["now"]:
        save(out / "data/strategy" / f"{r['key']}.json", snapshot.detail(r))
    print(f"Built {out} at {time.strftime('%Y-%m-%d %H:%M:%S %Z')}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    target = Path(sys.argv[1]).resolve()
    if target.exists() and not (target / "app.js").exists():
        sys.exit(f"{target} already exists and is not a built site")   # never clear someone else's folder
    main(target)
