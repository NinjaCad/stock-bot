"""Day-by-day portfolio simulator.

A strategy hands over two tables of target weights (fraction of the account per ticker):
  at_open  - traded at that day's open. Must only use data up to the previous close.
  at_close - traded at that day's close. Only for rules known in advance from the calendar.
A blank (NaN) cell means "leave this holding alone".
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import config

MIN_ORDER = 0.001  # ignore rebalancing orders smaller than 0.1% of the account


@dataclass
class Result:
    equity: pd.Series
    trades: pd.DataFrame
    orders: int
    costs: float
    exposure: float
    fills: list = field(default_factory=list)  # (day number, ticker, units, price, fee), for the tax estimate
    interest: np.ndarray = None                # interest earned each day, for the tax estimate


def _starting_weights(at_open, at_close, start):
    """What the strategy would already be holding on the first day of the window."""
    both = np.empty((2 * start, at_open.shape[1]))
    both[0::2], both[1::2] = at_open[:start], at_close[:start]
    return pd.DataFrame(both).ffill().iloc[-1].to_numpy() if start else np.full(at_open.shape[1], np.nan)


def run(market, at_open, at_close=None, start=None, end=None, capital=config.CAPITAL, cost_bps=config.COST_BPS):
    tickers = list(at_open.columns)
    dates = market.dates
    i0 = dates.searchsorted(pd.Timestamp(start)) if start else 0
    i1 = dates.searchsorted(pd.Timestamp(end), side="right") if end else len(dates)
    opens = market.open[tickers].ffill().to_numpy()
    closes = market.close[tickers].ffill().to_numpy()
    t_open = at_open.to_numpy(float)
    t_close = at_close[tickers].to_numpy(float) if at_close is not None else np.full_like(t_open, np.nan)
    rate = market.rate.to_numpy()
    days = np.r_[0, np.diff(dates.to_numpy()).astype("timedelta64[D]").astype(int)]
    c = cost_bps / 1e4

    first = _starting_weights(t_open, t_close, i0)
    shares, cash = np.zeros(len(tickers)), float(capital)
    live, closed = {}, []
    stats = {"orders": 0, "costs": 0.0}
    equity, invested, fills, interest = [], [], [], np.zeros(i1 - i0)

    def trade(i, price, target):
        nonlocal cash
        want = ~np.isnan(target) & ~np.isnan(price)
        if not want.any():
            return
        value = np.where(np.isnan(price), 0, shares * price)
        total = cash + value.sum()
        delta = np.where(want, np.nan_to_num(target) * total - value, 0.0)
        exits = want & (target == 0) & (shares > 0)
        delta[(np.abs(delta) < MIN_ORDER * total) & ~exits] = 0
        sells, buys = np.minimum(delta, 0), np.maximum(delta, 0)
        # Unless the strategy itself asks for more than 100%, never spend more than the cash on hand.
        if np.nansum(target) <= 1 + 1e-9 and buys.sum() > 0:
            room = max(cash - sells.sum() * (1 - c), 0)
            buys *= min(1.0, room / (buys.sum() * (1 + c)))
        for j in np.flatnonzero(sells + buys):
            amount = sells[j] + buys[j]
            fee = abs(amount) * c
            cash -= amount + fee
            stats["orders"] += 1
            stats["costs"] += fee
            t = live.setdefault(j, {"ticker": tickers[j], "entry_date": dates[i], "exit_date": None,
                                    "entry_price": price[j], "exit_price": None, "net": 0.0, "peak": 0.0})
            t["net"] += amount + fee
            t["peak"] = max(t["peak"], t["net"])
            fills.append((i - i0, tickers[j], -shares[j] if exits[j] else amount / price[j], price[j], fee))
            shares[j] = 0.0 if exits[j] else shares[j] + amount / price[j]
            if exits[j]:
                t["exit_date"], t["exit_price"] = dates[i], price[j]
                closed.append(live.pop(j))

    for i in range(i0, i1):
        if i > i0:
            yearly = rate[i - 1] + (config.BORROW_SPREAD if cash < 0 else 0)
            interest[i - i0] = cash * yearly * days[i] / 365
            cash += interest[i - i0]
        target = t_open[i]
        if i == i0:
            target = np.where(np.isnan(target), first, target)
        trade(i, opens[i], target)
        trade(i, closes[i], t_close[i])
        held = np.nansum(shares * closes[i])
        equity.append(cash + held)
        invested.append(held / equity[-1])

    rows = []
    for t in closed:
        rows.append({**t, "status": "closed", "profit": -t["net"]})
    for j, t in live.items():
        last = closes[i1 - 1][j]
        rows.append({**t, "exit_date": dates[i1 - 1], "exit_price": last, "status": "still open",
                     "profit": shares[j] * last - t["net"]})
    trades = pd.DataFrame(rows, columns=["ticker", "entry_date", "exit_date", "entry_price", "exit_price",
                                         "peak", "profit", "status"]).rename(columns={"peak": "capital_in"})
    trades["return_pct"] = 100 * trades["profit"] / trades["capital_in"]
    return Result(pd.Series(equity, index=dates[i0:i1]), trades.sort_values("entry_date", kind="stable"),
                  stats["orders"], stats["costs"], float(np.mean(invested)), fills, interest)
