"""Download daily prices from Yahoo Finance and cache them in data/."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import time

import pandas as pd
import requests

from . import config

DATA = Path(__file__).resolve().parent.parent / "data"
URL = "https://query1.finance.yahoo.com/v8/finance/chart/{}"


def _download(ticker):
    params = {"period1": 0, "period2": int(time.time()), "interval": "1d", "events": "div,splits"}
    for attempt in range(4):
        r = requests.get(URL.format(ticker), params=params, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
        if r.ok:
            break
        time.sleep(2 ** attempt)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    tz = res["meta"]["exchangeTimezoneName"]
    idx = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert(tz).tz_localize(None).normalize()
    df = pd.DataFrame(res["indicators"]["quote"][0], index=idx)[["open", "high", "low", "close", "volume"]]
    df["adjclose"] = res["indicators"]["adjclose"][0]["adjclose"]
    df["dividend"] = 0.0
    for d in res.get("events", {}).get("dividends", {}).values():
        day = pd.Timestamp(d["date"], unit="s", tz="UTC").tz_convert(tz).tz_localize(None).normalize()
        if day in df.index:
            df.loc[day, "dividend"] = d["amount"]
    df = df[~df.index.duplicated(keep="first")].dropna(subset=["close"])
    now = pd.Timestamp.now(tz="America/New_York")
    if df.index[-1] == now.tz_localize(None).normalize() and now.hour < 17:
        df = df.iloc[:-1]  # today's bar is not final yet
    df.index.name = "date"
    return df


def fetch(ticker, refresh=False):
    path = DATA / f"{ticker.replace('^', '_')}.csv"
    if path.exists() and not refresh:
        return pd.read_csv(path, index_col="date", parse_dates=True)
    df = _download(ticker)
    DATA.mkdir(exist_ok=True)
    df.to_csv(path)
    return df


class Market:
    """Aligned price tables. open/high/low/close include dividends and splits."""

    def __init__(self, raw, tbill, calendar):
        def table(col, adjust=True):
            return pd.DataFrame({
                t: (d[col] * d["adjclose"] / d["close"] if adjust else d[col]) for t, d in raw.items()
            }).reindex(calendar)
        self.open, self.high = table("open"), table("high")
        self.low, self.close = table("low"), table("close")
        self.raw_close, self.dividend = table("close", False), table("dividend", False)
        self.rate = (tbill["close"] / 100).reindex(calendar, method="ffill").bfill()  # yearly T-bill yield
        self.dates = calendar

    def until(self, n):
        """A copy that ends after n days. Used to prove signals never look ahead."""
        m = object.__new__(Market)
        for k, v in self.__dict__.items():
            setattr(m, k, v[:n] if k == "dates" else v.iloc[:n])
        return m


def load(refresh=False):
    names = [*config.TICKERS, config.TBILL]
    with ThreadPoolExecutor(4) as pool:
        raw = dict(zip(names, pool.map(lambda t: fetch(t, refresh), names)))
    tbill = raw.pop(config.TBILL)
    return Market(raw, tbill, raw[config.MARKET].index)
