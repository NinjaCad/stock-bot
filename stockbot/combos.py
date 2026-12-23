"""Best strategies plus news: the strategy only acts while the news agrees.

Trying many mixes makes a lucky winner likely, so every mix is counted, the favourite is chosen on
2017-2021 only, and then judged on 2022 onwards.
"""
import numpy as np
import pandas as pd

from . import config, engine
from .strategies import STRATEGIES, earnings_moves, known_by, month_ends, pick_top

CHOOSE = ("2017-01-01", "2021-12-31")
CHECK = ("2022-01-01", None)
BASES = ["stock_momentum", "vol_managed", "leverage_rotation", "sector_momentum", "sp500_momentum"]
NEWS = {"upbeat": "news mood is better than its 1-year average",
        "gloomy": "news mood is worse than its 1-year average",
        "calm": "papers mention policy worries less than usual"}
ELSE = {"cash": "cash", "spy": "SPY"}


def agrees(m, kind):
    """True on days when the news, as already published, backs the trade."""
    if kind == "calm":
        u = m.uncertainty
        g = known_by((u.rolling(30).mean() - u.rolling(365).mean()).dropna(), m.dates, 3)
        return g < 0
    g = known_by((m.mood - m.mood.rolling(365).mean()).dropna(), m.dates, 10)
    return g > 0 if kind == "upbeat" else g <= 0


def with_market_news(m, base, kind, otherwise):
    """Follow `base` while the news agrees. While it does not, sit in cash or plain SPY."""
    sig, _ = base.build(m)
    sig = sig.copy()
    if "SPY" not in sig:
        sig["SPY"] = np.nan
    ok = agrees(m, kind)
    acts = sig.notna().any(axis=1)
    state = sig.ffill().fillna(0.0)
    off = pd.DataFrame(0.0, index=sig.index, columns=sig.columns)
    if otherwise == "spy":
        off["SPY"] = 1.0
    flips = ok != ok.shift()
    return state.where(ok, off, axis=0).where(flips | (acts & ok), np.nan)


def with_earnings_news(m, base):
    """Momentum, but only among stocks whose latest earnings release beat SPY on the day."""
    stocks = m.close.columns if base.market == "sp500" else config.DOW_2016
    c = m.close[stocks]
    names, moves = earnings_moves(m)
    last = pd.DataFrame(moves, m.dates, names).ffill().reindex(columns=stocks)
    good = ~(last <= 0)  # no release on record counts as neutral
    if base.market == "sp500":
        c = c.ffill(limit=5)
        score, n = (c.shift(21) / c.shift(252) - 1).where(m.member), 50
        when = month_ends(m.dates)
    else:
        me = month_ends(m.dates)
        c = c[me]
        score, n = c.shift(1) / c.shift(12) - 1, 10
        good, when = good[me], pd.Series(True, index=c.index)
    score = score.where(good)
    enough = when & (score.notna().sum(axis=1) > 0)
    rank = score.rank(axis=1, ascending=False, method="first")
    held = (rank <= n).astype(float)
    return held.div(held.sum(axis=1).clip(lower=1), axis=0).where(enough, np.nan).reindex(m.dates)


def mixes():
    info = {s.key: s for s in STRATEGIES}
    for b in BASES:
        s = info[b]
        for kind, words in NEWS.items():
            for e, where in ELSE.items():
                yield (f"{b}__{kind}__{e}", s, f"{words}, otherwise {where}",
                       lambda m, s=s, kind=kind, e=e: with_market_news(m, s, kind, e))
        if b in ("stock_momentum", "sp500_momentum"):
            yield f"{b}__earnings", s, "each stock's latest earnings news was well received", lambda m, s=s: with_earnings_news(m, s)


def evaluate(markets, capital, cost, end=None):
    from .report import edge_t, hold, metrics, play
    windows = {"full": (CHOOSE[0], end), "choose": CHOOSE, "check": (CHECK[0], end)}
    rows, trades, runs = [], {}, {}
    for key, s, words, build in mixes():
        m = markets[s.market]
        sig = build(m).shift(1)
        row = {"key": key, "base": s.key, "strategy": s.name, "news_rule": words, "capital": capital}
        spans = dict(windows)
        if s.early_start and not key.endswith("earnings"):
            spans["before_2017"] = (s.early_start, "2016-12-31")
        for w, (a, b) in spans.items():
            r = engine.run(m, sig, None, a, b, capital, cost)
            plain = play(m, s.build, a, b, capital, cost)
            row[f"{w}_profit"] = r.equity.iloc[-1] - capital
            row[f"{w}_no_news_profit"] = plain.equity.iloc[-1] - capital
            row[f"{w}_spy_profit"] = hold(m, a, b, capital, cost).equity.iloc[-1] - capital
            row[f"{w}_edge_t"] = edge_t(r.equity, plain.equity)
            if w == "full":
                x, p = metrics(r, m.rate, capital), metrics(plain, m.rate, capital)
                row |= {"trades": x["trades"], "max_drawdown_pct": x["max_drawdown_pct"], "sharpe": x["sharpe"],
                        "no_news_max_drawdown_pct": p["max_drawdown_pct"], "no_news_sharpe": p["sharpe"]}
                trades[key], runs[key] = r.trades, r
        rows.append(row)
    d = pd.DataFrame(rows).set_index("key")
    d["chosen"] = d.groupby("base")["choose_profit"].transform("max") == d["choose_profit"]
    return d, trades, runs
