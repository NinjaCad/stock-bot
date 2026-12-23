"""Free, keyless price and headline feeds, with short caches so the sources are not hammered."""
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from threading import Lock
import time
import xml.etree.ElementTree as ET

import requests

HEADERS = {"User-Agent": "Mozilla/5.0"}
SPARK = ["https://query1.finance.yahoo.com/v7/finance/spark", "https://query2.finance.yahoo.com/v7/finance/spark"]
YAHOO_NEWS = "https://feeds.finance.yahoo.com/rss/2.0/headline"
TOP_NEWS = [("CNBC", "https://www.cnbc.com/id/100003114/device/rss/rss.html")]


class Cached:
    """Remembers the last good answer. If a refresh fails, the old answer stays, with its age and the error."""

    def __init__(self, get, seconds):
        self.get, self.seconds = get, seconds
        self.value, self.at, self.tried, self.key, self.error = None, 0, 0, None, None
        self.lock = Lock()

    def __call__(self, arg, seconds=None):
        with self.lock:
            if arg != self.key or time.time() - self.tried >= (seconds or self.seconds):
                self.tried = time.time()
                try:
                    value = self.get(arg)
                    self.value, self.at, self.key, self.error = value, time.time(), arg, None
                except Exception as e:
                    self.error = type(e).__name__
            return {"data": self.value, "at": self.at or None, "error": self.error}


def _quotes(symbols):
    def part(chunk):
        for url in SPARK:
            r = requests.get(url, params={"symbols": ",".join(chunk), "range": "1d", "interval": "5m"}, headers=HEADERS, timeout=12)
            if r.ok:
                break
        r.raise_for_status()
        return r.json()["spark"]["result"]
    out = {}
    for i in range(0, len(symbols), 20):
        for item in part(symbols[i:i + 20]):
            r = item["response"][0]
            meta = r["meta"]
            before, price = meta.get("previousClose") or meta.get("chartPreviousClose"), meta.get("regularMarketPrice")
            if not before or price is None:
                continue
            closes = r.get("indicators", {}).get("quote", [{}])[0].get("close") or []
            session = meta["currentTradingPeriod"]["regular"]
            out[item["symbol"]] = {
                "name": meta.get("shortName") or item["symbol"], "price": price, "before": before,
                "change": 100 * (price / before - 1), "at": meta["regularMarketTime"], "open": session["start"], "close": session["end"],
                "points": [[t, c] for t, c in zip(r.get("timestamp") or [], closes) if c is not None],
            }
    if not out:
        raise ValueError("no quotes")
    return out


def _headlines(symbols):
    def one(job):
        label, url, params, tag = job
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=12)
            r.raise_for_status()
            found = []
            for i in ET.fromstring(r.content).iter("item"):
                link, title = i.findtext("link") or "", (i.findtext("title") or "").strip()
                if title and link.startswith(("https://", "http://")):
                    found.append({"title": title, "link": link, "at": parsedate_to_datetime(i.findtext("pubDate")).timestamp(),
                                  "from": label, "tickers": [tag] if tag else []})
            return found
        except (requests.RequestException, ET.ParseError, TypeError, ValueError):
            return None
    jobs = [(n, u, None, None) for n, u in TOP_NEWS]
    jobs += [("Yahoo Finance", YAHOO_NEWS, {"s": s, "region": "US", "lang": "en-US"}, s) for s in symbols]
    with ThreadPoolExecutor(4) as pool:
        got = [g for g in pool.map(one, jobs) if g is not None]
    if not got:
        raise ValueError("no headlines")
    merged = {}
    for item in (i for g in got for i in g):
        same = merged.setdefault(item["title"], item)
        same["tickers"] = sorted({*same["tickers"], *item["tickers"]})
    return sorted(merged.values(), key=lambda i: -i["at"])[:60]


quotes = Cached(_quotes, 30)
headlines = Cached(_headlines, 600)
