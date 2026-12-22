"""Published trading rules, using the parameters their authors published.

Nothing here was tuned on our data. `signals` are decided at a day's close and the
engine trades them at the NEXT day's open.
"""
from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

from . import config as cfg


# ---------- helpers ----------
def sma(x, n):
    return x.rolling(n).mean()


def rsi(x, n):
    d = x.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    down = (-d).clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 * up / (up + down)


def month_ends(dates):
    """True on the last trading day of a month. The newest row is never marked,
    because we cannot know from the data that the month is over."""
    m = pd.Series(dates.month, index=dates)
    return (m != m.shift(-1)) & m.shift(-1).notna()


def blank(m, tickers):
    return pd.DataFrame(np.nan, index=m.dates, columns=tickers)


def on_change(weights):
    """Only trade when the target changes."""
    w = weights.astype(float)
    return w.where(w.ne(w.shift()))


def hold_between(entry, exit_):
    """1 from an entry signal until an exit signal, else 0."""
    s = pd.Series(np.nan, index=entry.index)
    s[exit_] = 0.0
    s[entry & ~exit_] = 1.0
    return s.ffill().fillna(0.0)


def one(m, state, ticker=cfg.MARKET):
    return on_change(state.to_frame(ticker))


def pick_top(score, n, tickers, m, when):
    """Equal weight in the n best scores on the rows where `when` is true."""
    ok = when & (score.notna().sum(axis=1) >= n)
    rank = score.rank(axis=1, ascending=False, method="first")
    return ((rank <= n) / n).reindex(columns=tickers).where(ok, np.nan)


# ---------- S&P 500 timing ----------
def buy_and_hold(m, tickers=(cfg.MARKET,)):
    s = blank(m, list(tickers))
    s.iloc[0] = 1 / len(tickers)
    return s, None


def faber_10m(m):
    me = m.close["SPY"][month_ends(m.dates)]
    state = (me > sma(me, 10)).astype(float).where(sma(me, 10).notna())
    return one(m, state.reindex(m.dates).ffill()), None


def sma200(m):
    c = m.close["SPY"]
    return one(m, (c > sma(c, 200)).astype(float)), None


def golden_cross(m):
    c = m.close["SPY"]
    return one(m, (sma(c, 50) > sma(c, 200)).astype(float)), None


def tsmom_12m(m):
    me = month_ends(m.dates)
    c = m.close["SPY"][me]
    state = (c / c.shift(12) - 1 > m.rate[me].shift(12)).astype(float).where(c.shift(12).notna())
    return one(m, state.reindex(m.dates).ffill()), None


def macd(m):
    c = m.close["SPY"]
    line = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    return one(m, (line > line.ewm(span=9, adjust=False).mean()).astype(float)), None


def rsi2(m):
    c = m.close["SPY"]
    return one(m, hold_between((c > sma(c, 200)) & (rsi(c, 2) < 10), c > sma(c, 5))), None


def double7(m):
    c = m.close["SPY"]
    entry = (c > sma(c, 200)) & (c <= c.rolling(7).min())
    return one(m, hold_between(entry, c >= c.rolling(7).max())), None


def ibs(m):
    h, l, c = m.high["SPY"], m.low["SPY"], m.close["SPY"]
    v = (c - l) / (h - l).replace(0, np.nan)
    return one(m, hold_between(v < 0.2, v > 0.8)), None


def bollinger(m):
    c = m.close["SPY"]
    mid, sd = sma(c, 20), c.rolling(20).std(ddof=0)
    return one(m, hold_between(c < mid - 2 * sd, c > mid)), None


def turn_of_month(m):
    last = month_ends(m.dates)
    s = blank(m, ["SPY"])
    s.loc[last.shift(-1, fill_value=False), "SPY"] = 1.0   # close before the month's last day
    s.loc[last.shift(3, fill_value=False), "SPY"] = 0.0    # close of the new month's 3rd day
    return blank(m, ["SPY"]), s


def halloween(m):
    last = month_ends(m.dates)
    s = blank(m, ["SPY"])
    s.loc[last & (m.dates.month == 10), "SPY"] = 1.0
    s.loc[last & (m.dates.month == 4), "SPY"] = 0.0
    return blank(m, ["SPY"]), s


def overnight(m):
    return blank(m, ["SPY"]).fillna(0.0), blank(m, ["SPY"]).fillna(1.0)


def vol_managed(m, cap=1.5):
    var = m.close["SPY"].pct_change().rolling(21).var()
    w = (var.expanding(252).mean() / var).clip(upper=cap)
    return w.where(month_ends(m.dates)).to_frame("SPY"), None


def leverage_rotation(m, days=200):
    c = m.close["SPY"]
    return one(m, (c > sma(c, days)).astype(float), "SSO"), None


# ---------- rotating between funds ----------
def dual_momentum(m):
    me = month_ends(m.dates)
    c = m.close.loc[me, ["SPY", "EFA", "AGG"]]
    r = c / c.shift(12) - 1
    ready = r.notna().all(axis=1)
    spy_ok = r["SPY"] > m.rate[me].shift(12)
    best = pd.Series(np.where(~spy_ok, "AGG", np.where(r["SPY"] >= r["EFA"], "SPY", "EFA")), index=c.index)
    w = pd.DataFrame({t: (best == t).astype(float) for t in c}).where(ready, np.nan)
    return w.reindex(m.dates), None


def sector_momentum(m, months=12, n=3):
    me = month_ends(m.dates)
    c = m.close.loc[me, cfg.SECTORS]
    w = pick_top(c / c.shift(months) - 1, n, cfg.SECTORS, m, pd.Series(True, index=c.index))
    return w.reindex(m.dates), None


def gtaa5(m):
    me = month_ends(m.dates)
    c = m.close.loc[me, cfg.GTAA]
    avg = sma(c, 10)
    return ((c > avg) * 0.2).where(avg.notna().all(axis=1), np.nan).reindex(m.dates), None


# ---------- picking stocks from the Dow 30 (as of end-2016) ----------
def stock_momentum(m, months=12, n=10):
    me = month_ends(m.dates)
    c = m.close.loc[me, cfg.DOW_2016]
    w = pick_top(c.shift(1) / c.shift(months) - 1, n, cfg.DOW_2016, m, pd.Series(True, index=c.index))
    return w.reindex(m.dates), None


def low_volatility(m):
    me = month_ends(m.dates)
    vol = m.close[cfg.DOW_2016].pct_change().rolling(252).std()
    return pick_top(-vol, 10, cfg.DOW_2016, m, me), None


def dogs_of_dow(m):
    me = month_ends(m.dates)
    paid = m.dividend[cfg.DOW_2016].fillna(0).rolling(252).sum()
    return pick_top(paid / m.raw_close[cfg.DOW_2016], 10, cfg.DOW_2016, m, me & (m.dates.month == 12)), None


def _slots(m, entry, exit_, score, slots=10):
    """Hold up to `slots` stocks at 1/slots each; best score gets a free slot first."""
    names = list(entry.columns)
    e, x, sc = entry.to_numpy(), exit_.to_numpy(), score.to_numpy()
    out = np.full(e.shape, np.nan)
    held = set()
    for i in range(len(e)):
        for j in [j for j in held if x[i, j]]:
            held.remove(j)
            out[i, j] = 0.0
        ready = [j for j in np.flatnonzero(e[i] & ~x[i]) if j not in held]
        for j in sorted(ready, key=lambda j: -sc[i, j])[: slots - len(held)]:
            held.add(j)
            out[i, j] = 1 / slots
    return pd.DataFrame(out, index=m.dates, columns=names)


def stock_rsi2(m):
    c = m.close[cfg.DOW_2016]
    r = rsi(c, 2)
    return _slots(m, (c > sma(c, 200)) & (r < 10), c > sma(c, 5), -r), None


def donchian(m):
    c = m.close[cfg.DOW_2016]
    high, low = c.rolling(55).max().shift(1), c.rolling(20).min().shift(1)
    return _slots(m, c > high, c < low, c / high), None


@dataclass
class Strategy:
    key: str
    name: str
    rule: str
    source: str
    build: Callable
    variants: tuple = ()                        # nearby settings, only used to see how fragile a win is
    universe: str = "S&P 500 (SPY)"
    early_start: str | None = cfg.EARLY_START   # None = skip, would have hindsight bias
    holdout_start: str = cfg.HOLDOUT_START


DOW = "30 Dow stocks (end-2016 list)"
Q = "https://quantpedia.com/strategies/"
STRATEGIES = [
    Strategy("sma200", "200-day moving average", "Own SPY while it is above its 200-day average, otherwise cash.",
             "https://www.cxoadvisory.com/volatility-effects/leveraging-the-u-s-stock-market-based-on-sma-rules/", sma200),
    Strategy("golden_cross", "Golden cross 50/200", "Own SPY while its 50-day average is above its 200-day average.",
             "Common chart rule, no single author", golden_cross),
    Strategy("faber_10m", "Faber 10-month average", "Check at month end: own SPY if above its 10-month average, else cash.",
             "https://alphaarchitect.com/are-uber-simple-asset-allocation-systems-robust/", faber_10m),
    Strategy("tsmom_12m", "12-month trend", "Check at month end: own SPY if its 12-month return beat T-bills, else cash.",
             "Moskowitz, Ooi & Pedersen (2012), Time Series Momentum", tsmom_12m),
    Strategy("macd", "MACD crossover", "Own SPY while MACD (12, 26) is above its 9-day signal line.",
             "Gerald Appel's standard settings", macd),
    Strategy("rsi2", "RSI(2) dip buying", "Above the 200-day average, buy SPY when 2-day RSI is under 10. Sell above the 5-day average.",
             "https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2", rsi2),
    Strategy("double7", "Double 7s", "Above the 200-day average, buy SPY at a 7-day low close. Sell at a 7-day high close.",
             "https://strategyquant.com/blog/larry-connors-double-7-strategy-tested-on-spy-and-8-other-markets/", double7),
    Strategy("ibs", "Internal bar strength", "Buy SPY when it closes in the bottom 20% of the day's range. Sell when it closes in the top 20%.",
             "https://arxiv.org/html/2306.12434v1", ibs),
    Strategy("bollinger", "Bollinger band bounce", "Buy SPY below the lower band (20 days, 2 deviations). Sell above the 20-day average.",
             "John Bollinger's standard settings", bollinger),
    Strategy("turn_of_month", "Turn of the month", "Own SPY only for the last trading day of each month and the first three of the next.",
             "https://quantpedia.com/Screener/Details/41", turn_of_month),
    Strategy("halloween", "Sell in May", "Own SPY from the end of October to the end of April, otherwise cash.",
             "https://pure.eur.nl/en/publications/the-halloween-indicator-sell-in-may-and-go-away-another-puzzle/", halloween),
    Strategy("overnight", "Overnight only", "Buy SPY at every close and sell at the next open.",
             "https://alphaarchitect.com/2020/06/16/trading-costs-wipe-out-the-overnight-return-anomaly/", overnight),
    Strategy("vol_managed", "Volatility managed", "Each month scale SPY by its long-run variance over last month's variance, borrowing up to 1.5x (the cap is our choice).",
             "https://alphaarchitect.com/does-portfolio-timing-based-on-volatility-signals-outperform-buy-and-hold/", vol_managed,
             ({"cap": 1.0}, {"cap": 1.25}, {"cap": 2.0}), early_start="1995-01-03"),
    Strategy("leverage_rotation", "2x leverage above 200-day", "Own the 2x S&P fund (SSO) while SPY is above its 200-day average, else cash.",
             "https://www.cxoadvisory.com/volatility-effects/leveraging-the-u-s-stock-market-based-on-sma-rules/", leverage_rotation,
             ({"days": 100}, {"days": 150}, {"days": 250}), "2x S&P 500 (SSO)", "2006-07-03"),
    Strategy("dual_momentum", "Dual momentum (GEM)", "Each month own the 12-month winner of SPY and foreign stocks (EFA), or bonds (AGG) if SPY trails T-bills.",
             "https://files.advisorperspectives.com/articles/2019/05/06/global-equity-momentum-a-craftsmans-perspective", dual_momentum,
             (), "SPY, EFA, AGG", "2004-11-01"),
    Strategy("sector_momentum", "Sector momentum", "Each month own the 3 of 9 sector funds with the best 12-month return.",
             Q + "sector-momentum-rotational-system", sector_momentum,
             ({"months": 6}, {"months": 9}, {"n": 2}, {"n": 4}), "9 sector SPDR funds", "2000-01-03"),
    Strategy("gtaa5", "Faber five-asset GTAA", "20% each in US stocks, foreign stocks, bonds, real estate and commodities, each only while above its 10-month average.",
             "https://alphaarchitect.com/are-uber-simple-asset-allocation-systems-robust/", gtaa5, (), "SPY, EFA, IEF, VNQ, DBC", "2007-01-03"),
    Strategy("stock_momentum", "Stock momentum 12-1", "Each month own the 10 Dow stocks with the best return over the past year, skipping the latest month.",
             "Jegadeesh & Titman (1993)", stock_momentum,
             ({"months": 6}, {"months": 9}, {"n": 5}, {"n": 15}), DOW, None),
    Strategy("low_volatility", "Low volatility stocks", "Each month own the 10 Dow stocks with the calmest past year.",
             "Low-volatility anomaly, e.g. Baker, Bradley & Wurgler (2011)", low_volatility, (), DOW, None),
    Strategy("dogs_of_dow", "Dogs of the Dow", "Each New Year buy the 10 Dow stocks with the highest dividend yield.",
             "Michael O'Higgins, Beating the Dow (1991)", dogs_of_dow, (), DOW, None),
    Strategy("stock_rsi2", "RSI(2) on stocks", "The RSI(2) dip rule on Dow stocks, up to 10 positions of 10%.",
             "https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2", stock_rsi2, (), DOW, None),
    Strategy("donchian", "55/20 breakout (Turtle)", "Buy Dow stocks at a 55-day high, sell at a 20-day low, up to 10 positions of 10%.",
             "Richard Donchian / Turtle Traders channel rule, long side only", donchian, (), DOW, None),
]
