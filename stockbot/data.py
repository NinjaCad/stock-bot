"""Download daily prices from Yahoo Finance and cache them in data/."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import time

import pandas as pd
import requests

from . import config

DATA = Path(__file__).resolve().parent.parent / "data"
URL = "https://query1.finance.yahoo.com/v8/finance/chart/{}"


def _drop_phantom_payouts(df):
    """Yahoo sometimes counts a spin-off twice: once in the price and again as a huge dividend.
    If a payout over 3% left no matching drop in the price, undo its effect on older prices."""
    before = df["close"].shift(1)
    size, fall = df["dividend"] / before, 1 - df["open"] / before
    for day in df.index[(size > 0.03) & (fall < size * 0.25) & (size - fall > 0.03)]:
        df.loc[df.index < day, "adjclose"] /= 1 - size[day]
        df.loc[day, "dividend"] = 0.0
    return df


def _download(ticker):
    params = {"period1": 0, "period2": int(time.time()), "interval": "1d", "events": "div,splits"}
    for attempt in range(4):
        r = requests.get(URL.format(ticker), params=params, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
        if r.ok or r.status_code in (400, 404):  # 4xx = Yahoo has no such ticker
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
    df = _drop_phantom_payouts(df[~df.index.duplicated(keep="first")].dropna(subset=["close"]))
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

    @classmethod
    def from_tables(cls, open_, high, low, close, rate, **extra):
        m = object.__new__(cls)
        m.open, m.high, m.low, m.close, m.rate, m.dates = open_, high, low, close, rate, close.index
        for k, v in extra.items():
            setattr(m, k, v)
        return m

    def until(self, n):
        """A copy that ends after n days. Used to prove signals never look ahead."""
        m = object.__new__(Market)
        for k, v in self.__dict__.items():
            if k == "earnings":
                v = v[v.accepted.dt.tz_localize(None) < self.dates[n - 1] + pd.Timedelta(hours=16)]
            elif k in ("mood", "uncertainty"):
                v = v.loc[:self.dates[n - 1]]
            else:
                v = v[:n] if k == "dates" else v.iloc[:n]
            setattr(m, k, v)
        return m


def load_sp500(base, refresh=False):
    """S&P 500 stocks since 2000 with the membership list as it stood on each day."""
    from . import sources
    if refresh:
        sources.members(True)
    p = sources.sp500_prices(refresh)
    days = base.dates[base.dates >= "1998-01-01"]
    t = {f: d.reindex(days).astype(float) for f, d in p.items()}
    for f in t:
        t[f][config.MARKET] = getattr(base, f)[config.MARKET].reindex(days)
    member = sources.membership_table(days, t["close"].columns)
    old = member.loc[:"2016-12-31"].iloc[-1]
    names = [n for n in old.index[old] if t["close"][n].loc[:"2016-12-31"].notna().sum() > 250]
    news = sources.earnings_news(names, refresh)
    cohort = pd.DataFrame(False, index=days, columns=member.columns)
    cohort[sorted(news.ticker.unique())] = True
    base.earnings = news
    return Market.from_tables(t["open"], t["high"], t["low"], t["close"], base.rate.reindex(days),
                              mood=base.mood, uncertainty=base.uncertainty, member=member & t["close"].notna(), cohort=cohort & t["close"].notna(), earnings=news)


def load(refresh=False):
    names = [*config.TICKERS, config.TBILL]
    with ThreadPoolExecutor(4) as pool:
        raw = dict(zip(names, pool.map(lambda t: fetch(t, refresh), names)))
    tbill = raw.pop(config.TBILL)
    m = Market(raw, tbill, raw[config.MARKET].index)
    from . import sources
    m.mood, m.uncertainty = sources.fed_news_sentiment(refresh), sources.policy_uncertainty(refresh)
    return m
