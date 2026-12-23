"""Extra free data: S&P 500 membership over time, academic portfolios, and dated news.

Everything is cached in data/ and none of it needs an account or a key.
"""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO, StringIO
import re
import time
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import pandas as pd
import requests

from .data import DATA, _download

FRENCH = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/{}_CSV.zip"
MEMBERS = "https://raw.githubusercontent.com/fja05680/sp500/master/S%26P%20500%20Ticker%20Intervals.csv"
SF_FED = "https://www.frbsf.org/wp-content/uploads/news_sentiment_data.xlsx"
EPU = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=USEPUINDXD"
# SEC asks scripts to name themselves and stay under 10 requests a second.
SEC_HEADERS = {"User-Agent": "stock-bot research script"}
# Tickers handed to a different company later. Yahoo only has the newer company's prices,
# so these index memberships are treated as missing: ticker -> memberships that began before this date.
REUSED = {"BBT": "2020", "CPWR": "2020", "EP": "2020", "GENZ": "2020", "GIC": "2020", "KG": "2020", "CNC": "2002",
          "ET": "2020", "SII": "2020", "WM": "2008-12-31", "CCU": "2020", "CSR": "2020", "MNST": "2009", "NSP": "2020",
          "PARA": "2026", "GAP": "2001", "SUN": "2020"}
FIELDS = ["open", "high", "low", "close"]


def _get(url, **kw):
    for attempt in range(4):
        r = requests.get(url, timeout=60, **kw)
        if r.ok or r.status_code == 404:
            break
        time.sleep(2 ** attempt)
    r.raise_for_status()
    return r


def _cached(name, make, refresh):
    path = DATA / name
    if path.exists() and not refresh:
        return pd.read_pickle(path)
    out = make()
    DATA.mkdir(exist_ok=True)
    pd.to_pickle(out, path)
    return out


# ---------- S&P 500 as it really was ----------
def members(refresh=False):
    def make():
        d = pd.read_csv(StringIO(_get(MEMBERS).text), parse_dates=["start_date", "end_date"])
        d["ticker"] = d["ticker"].str.replace(".", "-", regex=False)
        return d
    return _cached("sp500_members.pkl", make, refresh)


def sp500_prices(refresh=False, since="2000-01-01"):
    """Adjusted prices for every ticker that was ever in the index since 2000, if Yahoo still has it."""
    def one(t):
        try:
            d = _download(t).loc["1998":]
            k = d["adjclose"] / d["close"]
            return t, d[FIELDS].mul(k, axis=0).astype("float32")
        except (requests.RequestException, KeyError, TypeError, IndexError, ValueError):
            return t, None

    def make():
        m = members()
        names = sorted(m[m.end_date.isna() | (m.end_date >= since)].ticker.unique())
        with ThreadPoolExecutor(8) as pool:
            got = {t: d for t, d in pool.map(one, names) if d is not None and len(d) > 1}
        return {f: pd.DataFrame({t: d[f] for t, d in got.items()}) for f in FIELDS}
    return _cached("sp500_prices.pkl", make, refresh)


def sp500_payouts(tickers, refresh=False):
    """Each dividend as a share of the previous close, for the tax estimate."""
    def one(t):
        try:
            d = _download(t).loc["1998":]
            return t, (d["dividend"] / d["close"].shift()).where(d["dividend"] > 0).dropna()
        except (requests.RequestException, KeyError, TypeError, IndexError, ValueError):
            return t, None

    def make():
        with ThreadPoolExecutor(8) as pool:
            got = {t: d for t, d in pool.map(one, tickers) if d is not None}
        return pd.concat(got, axis=1, sort=True)
    return _cached("sp500_payouts.pkl", make, refresh)


def membership_table(dates, tickers):
    """True where a ticker was in the index on that date."""
    m = members()
    out = pd.DataFrame(False, index=dates, columns=tickers)
    for r in m[m.ticker.isin(tickers)].itertuples():
        if r.ticker in REUSED and r.start_date < pd.Timestamp(REUSED[r.ticker]):
            continue
        out.loc[r.start_date:(r.end_date if pd.notna(r.end_date) else dates[-1]), r.ticker] = True
    return out


# ---------- academic portfolios (Kenneth French, built from the CRSP database) ----------
def french(name, refresh=False):
    """Monthly value-weighted returns, as fractions. Includes stocks that later died."""
    def make():
        z = zipfile.ZipFile(BytesIO(_get(FRENCH.format(name)).content))
        text = z.read(z.namelist()[0]).decode("latin-1").splitlines()
        first = next(i for i, l in enumerate(text) if re.match(r"\s*\d{6}\s*,", l))
        rows = []
        for l in text[first:]:
            if not re.match(r"\s*\d{6}\s*,", l):
                break
            rows.append([x.strip() for x in l.split(",")])
        head = [h.strip() for h in text[first - 1].split(",")]
        d = pd.DataFrame(rows, columns=head).set_index(head[0]).astype(float)
        d.index = pd.to_datetime(d.index, format="%Y%m") + pd.offsets.MonthEnd(0)
        return d.where(d > -99) / 100
    return _cached(f"french_{name}.pkl", make, refresh)


# ---------- news ----------
def _read_xlsx(content):
    """Two-column (date, number) reader for the second sheet, to avoid needing another package."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    z = zipfile.ZipFile(BytesIO(content))
    best = {}
    for sheet in (n for n in z.namelist() if n.startswith("xl/worksheets/sheet")):
        rows = {}
        for row in ET.fromstring(z.read(sheet)).iterfind(".//m:row", ns):
            v = [c.findtext("m:v", None, ns) for c in row.iterfind("m:c", ns) if c.get("t") != "s"]
            if len(v) >= 2 and None not in v[:2]:
                rows[pd.Timestamp("1899-12-30") + pd.Timedelta(days=float(v[0]))] = float(v[1])
        best = max(best, rows, key=len)
    return pd.Series(best).sort_index()


def fed_news_sentiment(refresh=False):
    return _cached("fed_news.pkl", lambda: _read_xlsx(_get(SF_FED).content), refresh)


def policy_uncertainty(refresh=False):
    def make():
        d = pd.read_csv(StringIO(_get(EPU).text), index_col=0, parse_dates=True).iloc[:, 0]
        return pd.to_numeric(d, errors="coerce").dropna()
    return _cached("policy_uncertainty.pkl", make, refresh)


def earnings_news(tickers, refresh=False, since="2016-06-01"):
    """When each company's earnings release reached the SEC (form 8-K, item 2.02), to the second."""
    def make():
        ids = {v["ticker"]: v["cik_str"] for v in
               _get("https://www.sec.gov/files/company_tickers.json", headers=SEC_HEADERS).json().values()}
        base = "https://data.sec.gov/submissions/"

        def releases(f):
            return [w for form, w, items in zip(f["form"], f["acceptanceDateTime"], f["items"])
                    if form == "8-K" and "2.02" in items and w >= since]

        def one(t):
            j = _get(f"{base}CIK{ids[t]:010d}.json", headers=SEC_HEADERS).json()["filings"]
            found = releases(j["recent"])
            for old in j["files"]:
                if old["filingTo"] >= since:
                    time.sleep(0.4)
                    found += releases(_get(base + old["name"], headers=SEC_HEADERS).json())
            time.sleep(0.4)
            return [(t, w) for w in found]
        with ThreadPoolExecutor(4) as pool:  # four at a time with pauses stays well under SEC's limit
            rows = [r for part in pool.map(one, [t for t in tickers if t in ids]) for r in part]
        d = pd.DataFrame(rows, columns=["ticker", "accepted"])
        d["accepted"] = pd.to_datetime(d["accepted"], utc=True).dt.tz_convert("America/New_York")
        return d.sort_values("accepted").reset_index(drop=True)
    return _cached("earnings_news.pkl", make, refresh)
