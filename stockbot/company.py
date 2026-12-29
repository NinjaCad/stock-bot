"""Free company data as it was known on the day: full price history, reported sales and profit, and warning filings.

Sales and profit come from the SEC's structured reports, which begin in 2009 and cover most companies from 2011.
Every number is dated by when it was filed, not by the quarter it describes.
"""
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

import numpy as np
import pandas as pd
import requests

from .data import _download
from .sources import SEC_HEADERS, _cached, _get

SALES = ["RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax", "Revenues",
         "SalesRevenueNet", "SalesRevenueGoodsNet", "RevenuesNetOfInterestExpense"]
PROFIT = ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"]
LATE = ("NT 10-K", "NT 10-Q")
BAD_ITEMS = {"4.02": "old accounts can no longer be trusted", "1.03": "bankruptcy"}
_lock, _last = Lock(), [0.0]


def _sec(url):
    """At most six requests a second in total, under the SEC's limit of ten."""
    with _lock:
        wait = _last[0] + 1 / 6 - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
    return _get(url, headers=SEC_HEADERS)


def _ids():
    return {v["ticker"]: v["cik_str"] for v in _sec("https://www.sec.gov/files/company_tickers.json").json().values()}


def _all(tickers, one, workers):
    with ThreadPoolExecutor(workers) as pool:
        return [x for x in pool.map(one, tickers) if x is not None and len(x)]


def long_prices(tickers, refresh=False):
    """Split-adjusted closes since each stock was first listed."""
    def one(t):
        try:
            return _download(t)["close"].astype("float32").rename(t)
        except (requests.RequestException, KeyError, TypeError, IndexError, ValueError):
            return None
    return _cached("company_long_prices.pkl", lambda: pd.concat(_all(tickers, one, 8), axis=1, sort=True), refresh)


def _reports(facts, tags):
    """One row per report: the newest quarter (or year, in annual reports) and the same period a year earlier."""
    rows = []
    for rank, tag in enumerate(tags):
        d = pd.DataFrame(facts.get(tag, {}).get("units", {}).get("USD", []))
        if d.empty or "start" not in d:
            continue
        d = d.assign(start=pd.to_datetime(d.start), end=pd.to_datetime(d.end), filed=pd.to_datetime(d.filed)).dropna(subset=["start"])
        days = (d.end - d.start).dt.days
        d["span"] = np.select([days.between(75, 105), days.between(345, 380)], ["quarter", "year"], "")
        for filed, g in d[d.span != ""].groupby("filed"):
            for span in ("quarter", "year"):
                x = g[g.span == span].drop_duplicates("end", keep="last").sort_values("end")
                if x.empty or (filed - x.end.iloc[-1]).days > 150:
                    continue
                now = x.iloc[-1]
                gap = (now.end - x.end).dt.days
                before = x[gap.between(350, 380)]
                rows.append((filed, now.end, span, rank, now.val, before.val.iloc[-1] if len(before) else np.nan))
    if not rows:
        return None
    r = pd.DataFrame(rows, columns=["filed", "end", "span", "rank", "value", "year_before"])
    # A quarter says more about today than the full year, then the first tag that has a comparison
    r = r.assign(blank=r.year_before.isna(), slow=r.span == "year").sort_values(["filed", "blank", "slow", "rank"])
    return r.drop_duplicates("filed").sort_values("filed").drop_duplicates("end")[["filed", "end", "span", "value", "year_before"]]


def reports(tickers, refresh=False):
    def make():
        ids = _ids()

        def one(t):
            if t not in ids:
                return None
            try:
                facts = _sec(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{ids[t]:010d}.json").json().get("facts", {}).get("us-gaap", {})
            except (requests.RequestException, ValueError):
                return None
            parts = [x.assign(ticker=t, what=w) for w, tags in (("sales", SALES), ("profit", PROFIT)) if (x := _reports(facts, tags)) is not None]
            return pd.concat(parts) if parts else None
        return pd.concat(_all(tickers, one, 4), ignore_index=True)
    return _cached("company_reports.pkl", make, refresh)


def warnings(tickers, refresh=False):
    """Notices that a report will be late, that old accounts cannot be trusted, or of bankruptcy."""
    def make():
        ids = _ids()

        def pick(t, f):
            out = []
            for form, day, items in zip(f["form"], f["filingDate"], f["items"]):
                if form in LATE:
                    out.append((t, day, "report will be late"))
                elif form == "8-K":
                    out += [(t, day, why) for code, why in BAD_ITEMS.items() if code in items.split(",")]
            return out

        def one(t):
            if t not in ids:
                return None
            try:
                j = _sec(f"https://data.sec.gov/submissions/CIK{ids[t]:010d}.json").json()["filings"]
                found = pick(t, j["recent"]) + [(t, "1900-01-01", "checked")]
                for old in j["files"]:
                    if old["filingTo"] >= "1998":
                        found += pick(t, _sec("https://data.sec.gov/submissions/" + old["name"]).json())
                return found
            except (requests.RequestException, ValueError):
                return None
        d = pd.DataFrame([r for part in _all(tickers, one, 4) for r in part], columns=["ticker", "filed", "why"])
        return d.assign(filed=pd.to_datetime(d.filed))
    return _cached("company_warnings.pkl", make, refresh)
