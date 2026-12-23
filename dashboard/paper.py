"""Paper trading: a pretend $10,000 in each top strategy, going forward only.

    python3 dashboard/paper.py record.jsonl            add the newest settled day, if it is not there yet
    python3 dashboard/paper.py record.jsonl --start    begin a new record

What makes this a fair test:
- The record only ever grows. Each line is one trading day, and earlier lines are never changed.
- A strategy decides on closing prices, and its order is saved with the time. It is filled at the first market open after
  that time. If a run is missed, the order goes in late at a later open. It is never filled at a price already known.
- Costs, interest and order sizes follow the backtester (stockbot/engine.py).

The record lives on the repo's `paper-trading` branch. No broker is involved.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import signals

CAPITAL = 10_000.0
# The strategies that had beaten SPY when this began. Fixed, so losers cannot quietly be swapped out later.
KEYS = ["stock_momentum", "vol_managed", "leverage_rotation", "sector_momentum"]


def read(path):
    path = Path(path)
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


def fill(cash, hold, weights, cost, min_order):
    """Move to the target weights at the open. Tickers not in `weights` are left alone. Returns (cash, hold, fills)."""
    total = cash + sum(hold.values())
    delta = {}
    for t, w in weights.items():
        d = w * total - hold.get(t, 0.0)
        leaving = w == 0 and hold.get(t, 0.0) > 0
        if d and (leaving or abs(d) >= min_order * total):
            delta[t] = d
    sells, buys = sum(d for d in delta.values() if d < 0), sum(d for d in delta.values() if d > 0)
    if sum(weights.values()) <= 1 + 1e-9 and buys > 0:   # only spend cash on hand unless the rule borrows
        shrink = min(1.0, max(cash - sells * (1 - cost), 0) / (buys * (1 + cost)))
        delta = {t: d * shrink if d > 0 else d for t, d in delta.items()}
    hold, fills = dict(hold), []
    for t, d in delta.items():
        if not d:
            continue
        fee = abs(d) * cost
        cash -= d + fee
        hold[t] = hold.get(t, 0.0) + d
        if weights[t] == 0:
            del hold[t]
        fills.append({"ticker": t, "amount": d, "fee": fee})
    return cash, hold, fills


def advance(account, opens, closes, rate, i0, i1, cost, spread, min_order):
    """Carry an account from the close of day i0 to the close of day i1. Holdings are dollar values that follow total
    return, so dividends count and later share splits do not matter."""
    dates = closes.index
    cash, hold, order, filled = account["cash"], dict(account["hold"]), account["order"], []
    for i in range(i0 + 1, i1 + 1):
        yearly = rate.iloc[i - 1] + (spread if cash < 0 else 0)
        cash *= 1 + yearly * (dates[i] - dates[i - 1]).days / 365
        hold = {t: v * opens[t].iloc[i] / closes[t].iloc[i - 1] for t, v in hold.items()}
        if order and signals.at(dates[i], 9, 30) > order["saved"]:
            cash, hold, fills = fill(cash, hold, order["weights"], cost, min_order)
            filled += [{"session": str(dates[i].date()), **f, "price": float(opens[f["ticker"]].iloc[i])} for f in fills]
            order = None
        hold = {t: v * closes[t].iloc[i] / opens[t].iloc[i] for t, v in hold.items()}
    return {"value": cash + sum(hold.values()), "cash": cash, "hold": hold, "order": order, "filled": filled}


def decision(sig, i0, i1):
    """The newest instruction for each ticker made at the close of days i0+1 to i1, or None."""
    rows = sig.iloc[i0 + 1:i1 + 1].ffill()
    row = rows.iloc[-1].dropna() if len(rows) else rows
    return {t: float(w) for t, w in row.items()} if len(row) else None


def tidy(x):
    if isinstance(x, float):
        return round(x, 6)
    if isinstance(x, dict):
        return {k: tidy(v) for k, v in x.items()}
    return [tidy(v) for v in x] if isinstance(x, list) else x


def next_line(lines, m, last, builds, now, cost, spread, min_order):
    """The line for the newest settled day, or None if it is already recorded."""
    i1 = m.dates.get_loc(last)
    before = lines[-1] if lines else None
    if before and before["session"] >= str(last.date()):
        return None
    opens, closes = m.open.ffill().where(m.open.notna(), m.close.ffill().shift(1)), m.close.ffill()
    accounts = {}
    for key, build in builds.items():
        sig = build(m) if build else None
        if before:
            i0 = m.dates.get_loc(pd.Timestamp(before["session"]))
            a = advance(before["accounts"][key], opens, closes, m.rate, i0, i1, cost, spread, min_order)
            new = decision(sig, i0, i1) if build else None
        else:   # start in cash and move to whatever the rule holds today
            a = {"value": CAPITAL, "cash": CAPITAL, "hold": {}, "order": None, "filled": []}
            new = {t: w for t, w in (decision(sig, -1, i1) or {}).items() if w} if build else {"SPY": 1.0}
        if new:
            a["order"] = {"weights": {**(a["order"] or {}).get("weights", {}), **new}, "saved": int(now)}
        accounts[key] = a
    return tidy({"session": str(last.date()), "recorded": datetime.fromtimestamp(now, timezone.utc).isoformat(timespec="seconds"),
                 "code": os.environ.get("GITHUB_SHA", "")[:12], "accounts": accounts})


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("record", type=Path)
    p.add_argument("--start", action="store_true")
    a = p.parse_args()
    lines = read(a.record)
    if a.start == bool(lines):
        sys.exit("This record already has days in it." if lines else "The record is missing or empty. Not starting over by accident.")
    m, last = signals.load_market()
    from stockbot import config, engine
    from stockbot.strategies import STRATEGIES
    rules = {s.key: s.build for s in STRATEGIES}
    builds = {k: (lambda m, k=k: rules[k](m)[0]) for k in KEYS} | {"SPY": None}
    line = next_line(lines, m, last, builds, time.time(), config.COST_BPS / 1e4, config.BORROW_SPREAD, engine.MIN_ORDER)
    if not line:
        return print(f"{lines[-1]['session']} is already recorded")
    with a.record.open("a") as f:
        f.write(json.dumps(line, allow_nan=False, separators=(",", ":")) + "\n")
    print(f"Recorded {line['session']}")


if __name__ == "__main__":
    main()
