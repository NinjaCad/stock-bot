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


# ---------- more fund rules ----------
def fixed_mix(weights):
    def build(m):
        when = month_ends(m.dates) & m.close[list(weights)].notna().all(axis=1)
        w = pd.DataFrame({t: float(x) for t, x in weights.items()}, index=m.dates)
        return w.where(when, np.nan), None
    return build


def risk_parity(m):
    names = ["SPY", "TLT", "GLD"]
    inv = 1 / m.close[names].pct_change().rolling(63).std()
    ready = month_ends(m.dates) & inv.notna().all(axis=1)
    return inv.div(inv.sum(axis=1), axis=0).where(ready, np.nan), None


def _winner_table(best, names, ready, m):
    w = pd.DataFrame({t: (best == t).astype(float) for t in names})
    return w.where(ready, np.nan).reindex(m.dates)


def accelerating_momentum(m):
    c = m.close.loc[month_ends(m.dates), ["SPY", "SCZ", "TLT"]]
    score = sum(c / c.shift(k) - 1 for k in (1, 3, 6)) / 3
    ready = score.notna().all(axis=1)
    top = np.where(score["SPY"] >= score["SCZ"], "SPY", "SCZ")
    best = pd.Series(np.where(score[["SPY", "SCZ"]].max(axis=1) > 0, top, "TLT"), index=c.index)
    return _winner_table(best, c.columns, ready, m), None


def vigilant(m):
    risky, safe = ["SPY", "EFA", "EEM", "AGG"], ["LQD", "IEF", "SHY"]
    c = m.close.loc[month_ends(m.dates), risky + safe]
    score = sum(k * (c / c.shift(n) - 1) for k, n in ((12, 1), (4, 3), (2, 6), (1, 12)))
    ready = score.notna().all(axis=1)
    s = score.fillna(-9)
    best = s[risky].idxmax(axis=1).where((s[risky] > 0).all(axis=1), s[safe].idxmax(axis=1))
    return _winner_table(best, c.columns, ready, m), None


def vix_stretch(m):
    c, v = m.close["SPY"], m.close["^VIX"]
    high = (v > 1.05 * sma(v, 10)).astype(int).rolling(3).sum() == 3
    return one(m, hold_between((c > sma(c, 200)) & high, rsi(c, 2) > 65)), None


def three_down_days(m):
    c = m.close["SPY"]
    down = (c.diff() < 0).astype(int).rolling(3).sum() == 3
    return one(m, hold_between((c > sma(c, 200)) & down, c > sma(c, 5))), None


# ---------- S&P 500 stocks, using the membership list of each date ----------
def equal_weight(which):
    """Benchmark: hold every stock we have data for, equally, rebalanced monthly."""
    def build(m):
        ok = getattr(m, which)
        n = ok.sum(axis=1)
        return ok.div(n, axis=0).where(month_ends(m.dates) & (n > 0), np.nan), None
    return build


def sp500_momentum(m, months=12, n=50):
    skip, back = 21, 21 * months
    c = m.close.ffill(limit=5)
    score = (c.shift(skip) / c.shift(back) - 1).where(m.member)
    return pick_top(score, n, m.close.columns, m, month_ends(m.dates)), None


def sp500_high52(m, n=50):
    score = (m.close / m.high.rolling(252, min_periods=240).max()).where(m.member)
    return pick_top(score, n, m.close.columns, m, month_ends(m.dates)), None


def sp500_low_vol(m, n=50):
    vol = m.close.pct_change(fill_method=None).rolling(252, min_periods=240).std().where(m.member)
    return pick_top(-vol, n, m.close.columns, m, month_ends(m.dates)), None


# ---------- news ----------
def known_by(series, dates, lag_days):
    """The latest value that had been public for `lag_days` calendar days."""
    s = series.copy()
    s.index = s.index + pd.Timedelta(days=lag_days)
    return s.reindex(dates, method="ffill")


def news_mood(m, follow=True):
    gap = m.mood - m.mood.rolling(365).mean()
    g = known_by(gap.dropna(), m.dates, 10)
    return one(m, ((g > 0) if follow else (g <= 0)).astype(float).where(g.notna())), None


def policy_calm(m):
    u = m.uncertainty
    g = known_by((u.rolling(30).mean() - u.rolling(365).mean()).dropna(), m.dates, 3)
    return one(m, (g < 0).astype(float).where(g.notna())), None


def earnings_moves(m):
    """How far each stock beat SPY on the first session that could fully digest its earnings release.
    Blank on every other day."""
    dates = m.dates
    names = [t for t in sorted(m.earnings.ticker.unique()) if t in m.close]
    ret = m.close[["SPY", *names]].pct_change(fill_method=None)
    x = ret[names].sub(ret["SPY"], axis=0).to_numpy()
    col = {t: j for j, t in enumerate(names)}
    out = np.full(x.shape, np.nan)
    for t, when in zip(m.earnings.ticker, m.earnings.accepted):
        if t not in col:
            continue
        day = when.tz_localize(None).normalize()
        i = dates.searchsorted(day + pd.Timedelta(days=1) if when.hour >= 16 else day)
        if i < len(dates):
            out[i, col[t]] = x[i, col[t]]
    return names, out


def earnings_reaction(m, move=0.05, hold=60, slots=40, bad=False):
    """Trade on how the market took an earnings release. The reaction day is the first session that
    could fully digest it, and the order goes in at the open after that."""
    names, x = earnings_moves(m)
    r = -x if bad else x
    e, score, dates = r > move, np.nan_to_num(r), m.dates
    out, held = np.full(e.shape, np.nan), {}
    for i in range(len(dates)):
        for j in [j for j, since in held.items() if i - since >= hold]:
            del held[j]
            out[i, j] = 0.0
        ready = [j for j in np.flatnonzero(e[i]) if j not in held and np.isnan(out[i, j])]
        for j in sorted(ready, key=lambda j: -score[i, j])[: slots - len(held)]:
            held[j] = i
            out[i, j] = 1 / slots
    return pd.DataFrame(out, index=dates, columns=names), None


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
    market: str = "funds"                       # "funds" or "sp500"
    rival: Callable | None = None               # must beat this as well as SPY
    news: bool = False


SP = "S&P 500 stocks (members on each date)"
NEWS_U = "S&P 500 stocks (end-2016 members)"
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
    Strategy("stock_momentum", "Dow stock momentum", "Each month own the 10 Dow stocks with the best return over the past year, skipping the latest month.",
             "Jegadeesh & Titman (1993)", stock_momentum,
             ({"months": 6}, {"months": 9}, {"n": 5}, {"n": 15}), DOW, None, rival=lambda m: buy_and_hold(m, cfg.DOW_2016)),
    Strategy("low_volatility", "Low volatility stocks", "Each month own the 10 Dow stocks with the calmest past year.",
             "Low-volatility anomaly, e.g. Baker, Bradley & Wurgler (2011)", low_volatility, (), DOW, None, rival=lambda m: buy_and_hold(m, cfg.DOW_2016)),
    Strategy("dogs_of_dow", "Dogs of the Dow", "Each New Year buy the 10 Dow stocks with the highest dividend yield.",
             "Michael O'Higgins, Beating the Dow (1991)", dogs_of_dow, (), DOW, None, rival=lambda m: buy_and_hold(m, cfg.DOW_2016)),
    Strategy("stock_rsi2", "RSI(2) on stocks", "The RSI(2) dip rule on Dow stocks, up to 10 positions of 10%.",
             "https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2", stock_rsi2, (), DOW, None, rival=lambda m: buy_and_hold(m, cfg.DOW_2016)),
    Strategy("donchian", "55/20 breakout (Turtle)", "Buy Dow stocks at a 55-day high, sell at a 20-day low, up to 10 positions of 10%.",
             "Richard Donchian / Turtle Traders channel rule, long side only", donchian, (), DOW, None, rival=lambda m: buy_and_hold(m, cfg.DOW_2016)),
    # ---- second batch ----
    Strategy("sixty_forty", "60/40 stocks and bonds", "60% SPY and 40% bonds (AGG), rebalanced monthly.",
             "Classic balanced portfolio", fixed_mix({"SPY": .6, "AGG": .4}), (), "SPY, AGG", "2004-01-02"),
    Strategy("permanent", "Permanent portfolio", "25% each in SPY, long bonds (TLT), gold (GLD) and cash, rebalanced monthly.",
             "Harry Browne (1987)", fixed_mix({"SPY": .25, "TLT": .25, "GLD": .25}), (), "SPY, TLT, GLD, cash", "2005-01-03"),
    Strategy("risk_parity", "Simple risk parity", "SPY, long bonds and gold, with less money in whichever swings more. Monthly.",
             "Inverse-volatility weighting, common simplification of risk parity", risk_parity, (), "SPY, TLT, GLD", "2005-04-01"),
    Strategy("accelerating", "Accelerating dual momentum", "Each month own SPY or small foreign stocks (SCZ), whichever is stronger over 1, 3 and 6 months, or long bonds if both are falling.",
             "EngineeredPortfolio.com (2018), so judged from 2019", accelerating_momentum, (), "SPY, SCZ, TLT", "2008-07-01", "2019-01-01"),
    Strategy("vigilant", "Vigilant asset allocation", "Each month own the strongest of 4 funds if all are rising, else the strongest of 3 bond funds.",
             "Keller & Keuning (2017), so judged from 2018", vigilant, (), "7 stock and bond funds", "2004-06-01", "2018-01-01"),
    Strategy("hedgefundie", "3x stocks and 3x bonds", "55% in 3x stocks (UPRO) and 45% in 3x long bonds (TMF), rebalanced monthly.",
             "Bogleheads forum, 'Hedgefundie' (2019), so judged from 2020", fixed_mix({"UPRO": .55, "TMF": .45}), (), "UPRO, TMF", "2009-08-03", "2020-01-01"),
    Strategy("vix_stretch", "VIX stretch", "Above the 200-day average, buy SPY after the VIX sits 5% over its 10-day average for 3 days. Sell when 2-day RSI tops 65.",
             "Connors & Alvarez (2008), Short Term Trading Strategies That Work", vix_stretch),
    Strategy("three_down", "Three down days", "Above the 200-day average, buy SPY after 3 falling days. Sell above the 5-day average.",
             "Common short-term dip rule", three_down_days),
    Strategy("sp500_momentum", "S&P 500 momentum", "Each month own the 50 S&P 500 stocks with the best past year, skipping the latest month.",
             "Jegadeesh & Titman (1993)", sp500_momentum, ({"months": 6}, {"months": 9}, {"n": 25}, {"n": 100}),
             SP, "2001-01-02", market="sp500", rival=equal_weight("member")),
    Strategy("sp500_high52", "S&P 500 near 52-week high", "Each month own the 50 S&P 500 stocks closest to their 52-week high.",
             "George & Hwang (2004)", sp500_high52, ({"n": 25}, {"n": 100}), SP, "2001-01-02", market="sp500", rival=equal_weight("member")),
    Strategy("sp500_low_vol", "S&P 500 low volatility", "Each month own the 50 calmest S&P 500 stocks.",
             "Low-volatility anomaly, e.g. Baker, Bradley & Wurgler (2011)", sp500_low_vol, ({"n": 25}, {"n": 100}), SP, "2001-01-02", market="sp500", rival=equal_weight("member")),
    # ---- news ----
    Strategy("news_mood", "News mood: follow it", "Own SPY while the tone of US economic news is better than its 1-year average, else cash.",
             "https://www.frbsf.org/research-and-insights/data-and-indicators/daily-news-sentiment-index/", news_mood, news=True),
    Strategy("news_fade", "News mood: bet against it", "Own SPY only while the tone of US economic news is worse than its 1-year average.",
             "https://www.frbsf.org/research-and-insights/data-and-indicators/daily-news-sentiment-index/", lambda m: news_mood(m, False), news=True),
    Strategy("policy_calm", "Policy worry in the papers", "Own SPY while newspapers mention policy uncertainty less than usual, else cash.",
             "https://fred.stlouisfed.org/series/USEPUINDXD", policy_calm, news=True),
    Strategy("earnings_good", "Buy good earnings news", "Buy a stock that beats SPY by 5% on its earnings news. Hold 60 trading days, up to 40 stocks.",
             "Post-earnings drift: Bernard & Thomas (1989), Chan, Jegadeesh & Lakonishok (1996)", earnings_reaction,
             ({"move": .03}, {"move": .08}, {"hold": 20}, {"hold": 120}), NEWS_U, None, market="sp500", rival=equal_weight("cohort"), news=True),
    Strategy("earnings_bad", "Buy bad earnings news", "The reverse: buy a stock that trails SPY by 5% on its earnings news. Same holding period.",
             "Overreaction idea, De Bondt & Thaler (1985)", lambda m, **k: earnings_reaction(m, bad=True, **k),
             ({"move": .03}, {"move": .08}, {"hold": 20}, {"hold": 120}), NEWS_U, None, market="sp500", rival=equal_weight("cohort"), news=True),
]
