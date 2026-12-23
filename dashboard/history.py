"""How the US market and well-known stocks did in the past, with dividends put back in.

The market line is every US-listed stock, failed companies included, from Kenneth French's free library (1926 on).
That file runs a month or two behind, so the newest days follow SPY. Stock prices are Yahoo Finance's.
Works everything out once per trading day and keeps it in dashboard/.cache/history.
"""
import hashlib
import json
import re
import shutil
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

import pandas as pd

import signals

sys.path.insert(0, str(signals.HERE.parent))
from stockbot import data, sources  # noqa: E402

STORE = signals.CACHE / "history"
YEARS = [1, 5, 10, 20, 30]
CRASH = 0.20   # a fall this big from the last high counts as a crash
CRASH_NAMES = {1929: "Great Depression", 1946: "After World War II", 1961: "1962 slump", 1968: "1970 slump", 1973: "Oil crisis", 1980: "1982 recession",
               1987: "Black Monday", 2000: "Dot-com crash", 2007: "2008 financial crisis", 2020: "COVID crash", 2021: "2022 inflation slump", 2022: "2022 inflation slump"}
# Chosen by hand from companies people know today, so failed companies are missing. The page says so.
STOCKS = {
    "AAPL": "Apple", "ABBV": "AbbVie", "ADBE": "Adobe", "AIG": "AIG", "AMD": "AMD", "AMZN": "Amazon", "AVGO": "Broadcom", "AXP": "American Express",
    "BA": "Boeing", "BAC": "Bank of America", "BB": "BlackBerry", "BRK-B": "Berkshire Hathaway", "C": "Citigroup", "CAT": "Caterpillar", "COST": "Costco",
    "CRM": "Salesforce", "CSCO": "Cisco", "CVS": "CVS", "CVX": "Chevron", "DD": "DuPont", "DIS": "Disney", "F": "Ford", "FDX": "FedEx", "GE": "GE",
    "GM": "General Motors (since 2010)", "GOOGL": "Google (Alphabet)", "GS": "Goldman Sachs", "HD": "Home Depot", "IBM": "IBM", "INTC": "Intel",
    "JNJ": "Johnson & Johnson", "JPM": "JPMorgan Chase", "KO": "Coca-Cola", "KSS": "Kohl's", "LLY": "Eli Lilly", "LOW": "Lowe's", "M": "Macy's",
    "MCD": "McDonald's", "META": "Meta (Facebook)", "MMM": "3M", "MRK": "Merck", "MSFT": "Microsoft", "NFLX": "Netflix", "NKE": "Nike", "NVDA": "Nvidia",
    "ORCL": "Oracle", "PEP": "PepsiCo", "PFE": "Pfizer", "PG": "Procter & Gamble", "PLTR": "Palantir", "PTON": "Peloton", "PYPL": "PayPal",
    "RTX": "RTX (Raytheon)", "SBUX": "Starbucks", "SNAP": "Snap", "T": "AT&T", "TGT": "Target", "TRV": "Travelers", "TSLA": "Tesla", "UBER": "Uber",
    "UNH": "UnitedHealth", "UPS": "UPS", "V": "Visa", "VZ": "Verizon", "WFC": "Wells Fargo", "WMT": "Walmart", "XOM": "ExxonMobil", "XRX": "Xerox",
}

# Splits Yahoo's history leaves out, so the price seems to crash overnight. Dates and sizes match public split lists.
MISSED_SPLITS = {"LOW": [("1981-11-02", 1.5), ("1983-04-29", 5 / 3)], "TRV": [("1986-06-09", 2.0)]}


def french_daily(fresh):
    """Daily return of the whole US stock market, dividends included, as fractions."""
    path = STORE / "french.csv"
    if fresh or not path.exists():
        try:
            z = zipfile.ZipFile(BytesIO(sources._get(sources.FRENCH.format("F-F_Research_Data_Factors_daily")).content))
            rows = [[c.strip() for c in x.split(",")] for x in z.read(z.namelist()[0]).decode("latin-1").splitlines()]
            at = next(i for i, r in enumerate(rows) if "Mkt-RF" in r)
            d = pd.DataFrame([r for r in rows[at + 1:] if re.fullmatch(r"\d{8}", r[0])], columns=["date", *rows[at][1:]]).set_index("date").astype(float)
            r = ((d["Mkt-RF"] + d["RF"]) / 100).rename("market")
            if len(r) < 25000 or r.abs().max() > 0.25:
                raise ValueError("unexpected market file")
            r.index = pd.to_datetime(r.index, format="%Y%m%d")
            r.to_csv(path, index_label="date")
        except Exception as e:
            if not path.exists():
                raise
            print(f"::warning::Market history kept from an earlier day: {type(e).__name__}")
    return pd.read_csv(path, index_col="date", parse_dates=True).market


def closes(ticker, want):
    """Closing prices adjusted for dividends and splits, or None if the newest close is not available."""
    for path in (signals.CACHE / f"{ticker}.csv", STORE / "prices" / f"{ticker}.csv"):
        if path.exists():
            p = pd.read_csv(path, index_col="date", parse_dates=True, usecols=["date", "adjclose"]).adjclose.dropna()
            if p.index[-1] >= want:
                return p
    try:
        p = data._download(ticker).adjclose.dropna()
    except Exception as e:
        print(f"::warning::History of {ticker}: {type(e).__name__}")
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    p.to_csv(path, index_label="date", float_format="%.6g")
    return p if p.index[-1] >= want else None


def fix_splits(ticker, p):
    p = p.copy()
    for day, ratio in MISSED_SPLITS.get(ticker, []):
        if p.loc[:day].iloc[-1] < 0.8 * p.loc[:day].iloc[-2]:   # stops applying if Yahoo ever fixes it
            p[p.index < day] /= ratio
    return p


def join_market(french, spy):
    """Growth of $1 in the whole market. Days after the French file ends move with SPY."""
    tail = spy.pct_change()[spy.index > french.index[-1]]
    r = pd.concat([french, tail])
    before = french.index[0] - pd.Timedelta(days=1)
    return pd.concat([pd.Series({before: 1.0}), (1 + r).cumprod()])


def span(v, a, b, market):
    """What $1 became from day a to day b, the worst fall on the way, and the market over the same days."""
    x, m = v.loc[a:b], market.loc[a:b]
    years = (x.index[-1] - x.index[0]).days / 365.25
    grew = float(x.iloc[-1] / x.iloc[0])
    return {"grew": round(grew, 5), "yearly": round(100 * (grew ** (1 / years) - 1), 2) if years >= 0.99 else None,
            "drop": round(100 * float((x / x.cummax() - 1).min()), 1), "market": round(float(m.iloc[-1] / m.iloc[0]), 5)}


def crashes(v):
    """Every fall of at least 20% from a high, from the high to the day a new high was reached."""
    out, high = [], v.cummax()
    under = v < high
    for _, part in v[under].groupby((~under).cumsum()[under]):
        low = part.idxmin()
        peak = v.loc[:part.index[0]].index[-2]
        fall = float(part.min() / v[peak] - 1)
        if fall <= -CRASH:
            after = v.loc[part.index[-1]:].index[1:2]
            out.append({"key": f"c{peak.year}", "name": CRASH_NAMES.get(peak.year, f"{peak.year} fall"), "peak": str(peak.date()), "low": str(low.date()),
                        "back": str(after[0].date()) if len(after) else None, "fall": round(100 * fall, 1)})
    return out


def windows(market):
    end = market.index[-1]
    w = {f"y{n}": (market.loc[:end - pd.DateOffset(years=n)].index[-1], end) for n in YEARS}
    bad = crashes(market)
    return w | {c["key"]: (pd.Timestamp(c["peak"]), pd.Timestamp(c["low"])) for c in bad}, bad


def describe(v, w, market):
    out = {k: span(v, a, b, market) for k, (a, b) in w.items() if v.index[0] <= a}
    return out | {"all": span(v, v.index[0], v.index[-1], market)}


def years(v):
    """Full calendar years only."""
    ends = v.groupby(v.index.year).last()
    r = (ends.pct_change() * 100).dropna()
    return r[r.index < v.index[-1].year] if v.index[-1] < signals.SESSION.rollback(pd.Timestamp(v.index[-1].year, 12, 31)) else r


def index_survivors():
    m, then = sources.members(True), pd.Timestamp("2000-01-03")
    were = m[(m.start_date <= then) & (m.end_date.isna() | (m.end_date > then))]
    return {"then": len(were), "still": int(were.end_date.isna().sum())}


def pack(v, dates):
    return {"from": int(dates.get_loc(v.index[0])), "v": [float(f"{x:.7g}") for x in v]}


def build(want):
    (STORE / "stock").mkdir(parents=True, exist_ok=True)
    data.DATA = sources.DATA = signals.CACHE
    spy = closes("SPY", want)
    if spy is None:
        raise ValueError("no SPY prices")
    french = french_daily(True)
    market = join_market(french, spy)
    dates = market.index
    w, bad = windows(market)
    with ThreadPoolExecutor(4) as pool:
        raw = dict(zip(STOCKS, pool.map(lambda t: closes(t, want), STOCKS)))
    found, files = [], {}
    for t, p in raw.items():
        if p is None:
            continue
        p = fix_splits(t, p)
        v = p.reindex(dates[(dates >= p.index[0]) & (dates <= p.index[-1])], method="ffill")
        found.append({"key": t, "name": STOCKS[t], "from": str(v.index[0].date()), "spans": describe(v, w, market)})
        files[t] = pack(v, dates)
    if len(found) < len(STOCKS) / 2:
        raise ValueError(f"only {len(found)} of {len(STOCKS)} stocks answered")
    y = years(market.iloc[1:])   # 1926 is a part year
    try:
        survivors = index_survivors()
    except Exception as e:
        print(f"::warning::S&P 500 member list: {type(e).__name__}")
        survivors = None
    files["market"] = pack(market, dates) | {"dates": [int(d.timestamp() // 86400) for d in dates]}
    for t, f in files.items():
        (STORE / "stock" / f"{t}.json").write_text(json.dumps(f, separators=(",", ":")))
    top = {"asOf": str(dates[-1].date()), "marketFrom": str(dates[0].date()), "joined": str(french.index[-1].date()), "code": code(), "missing": sorted(set(STOCKS) - set(raw)
           | {t for t, p in raw.items() if p is None}), "market": describe(market, w, market), "stocks": found, "crashes": bad, "survivors": survivors,
           "years": {"n": len(y), "up": int((y > 0).sum()), "best": [int(y.idxmax()), round(y.max(), 1)], "worst": [int(y.idxmin()), round(y.min(), 1)], "from": int(y.index[0]), "to": int(y.index[-1])}}
    (STORE / "history.json").write_text(json.dumps(top, allow_nan=False, separators=(",", ":")))


def code():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]


def update(out):
    """Refresh once per settled trading day, then copy the files into the site."""
    want, top = signals.last_final_session(), STORE / "history.json"
    try:
        old = json.loads(top.read_text())
    except (OSError, ValueError):
        old = {}
    if old.get("asOf", "") < str(want.date()) or old.get("missing") or old.get("code") != code():
        try:
            build(want)
        except Exception as e:   # keep showing the last good day, with its own date
            print(f"::warning::History could not be updated: {type(e).__name__}: {e}")
    if top.exists():
        shutil.copytree(STORE / "stock", out / "history", dirs_exist_ok=True)
        shutil.copy(top, out / "history.json")
