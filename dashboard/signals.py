"""Works out what each strategy holds now, using the backtester's own rules on fresh daily prices.

Run by build_site.py in its own process, so a crash here cannot stop the page from being built.
Downloads go to dashboard/.cache, never to the backtester's data/ folder.
"""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from pandas.tseries.holiday import (AbstractHolidayCalendar, GoodFriday, Holiday, USLaborDay, USMartinLutherKingJr,
                                    USMemorialDay, USPresidentsDay, USThanksgivingDay, nearest_workday, sunday_to_monday)
from pandas.tseries.offsets import CustomBusinessDay

HERE = Path(__file__).resolve().parent
CACHE = HERE / ".cache"
OUT = CACHE / "signals.json"
NY = ZoneInfo("America/New_York")
AHEAD = 10  # future sessions added so month-end rules know when a month ends


class NYSE(AbstractHolidayCalendar):
    rules = [Holiday("New Year", month=1, day=1, observance=sunday_to_monday), USMartinLutherKingJr, USPresidentsDay, GoodFriday,
             USMemorialDay, Holiday("Juneteenth", month=6, day=19, start_date="2022-01-01", observance=nearest_workday),
             Holiday("July 4", month=7, day=4, observance=nearest_workday), USLaborDay, USThanksgivingDay,
             Holiday("Christmas", month=12, day=25, observance=nearest_workday)]


SESSION = CustomBusinessDay(calendar=NYSE())


def last_final_session(now=None):
    """The newest trading day whose closing prices are settled (the backtester waits until 5 PM New York time)."""
    now = now or datetime.now(NY)
    day = pd.Timestamp(now.date())
    if now.hour < 17:
        day -= timedelta(days=1)
    return SESSION.rollback(day)


def at(day, hour, minute=0):
    return int(datetime(day.year, day.month, day.day, hour, minute, tzinfo=NY).timestamp())


def steps(sig, close, dates, last):
    """Every change of target weights as (time, weights). Orders from a day's close go in at the next open."""
    n, cols = len(dates), list(sig.columns)
    both = np.full((2 * n, len(cols)), np.nan)
    both[2::2] = sig.to_numpy(float)[:-1]
    known = dates.searchsorted(last)           # row of the last settled day
    both[2 * (known + 2)::2] = np.nan          # nothing after the next open has been decided yet
    if close is not None:
        both[1::2] = close[cols].to_numpy(float)
    held = pd.DataFrame(both).ffill().fillna(0.0).to_numpy()
    out, prev = [], None
    for i, row in enumerate(held):
        if prev is None or np.abs(row - prev).max() > 1e-6:
            day = dates[i // 2]
            out.append({"at": at(day, 16) if i % 2 else at(day, 9, 30),
                        "weights": {c: round(float(w), 4) for c, w in zip(cols, row) if w > 0}})
            prev = row
    return out


def load_market():
    """Fresh daily prices in the backtester's own format, with a few future dates added. Returns (market, last settled day)."""
    sys.path.insert(0, str(HERE.parent))
    from stockbot import config, data, sources
    CACHE.mkdir(exist_ok=True)
    data.DATA = sources.DATA = CACHE

    want = last_final_session()
    spy = CACHE / "SPY.csv"
    fresh = spy.exists() and pd.read_csv(spy, usecols=["date"]).date.iloc[-1] >= str(want.date())
    from concurrent.futures import ThreadPoolExecutor
    names = [*config.TICKERS, config.TBILL]
    with ThreadPoolExecutor(4) as pool:
        raw = dict(zip(names, pool.map(lambda t: data.fetch(t, not fresh), names)))
    tbill = raw.pop(config.TBILL)
    days = raw[config.MARKET].index
    last = days[-1]
    m = data.Market(raw, tbill, days.append(pd.date_range(last + SESSION, periods=AHEAD, freq=SESSION)))
    for name, get in (("mood", sources.fed_news_sentiment), ("uncertainty", sources.policy_uncertainty)):
        try:
            setattr(m, name, get(not fresh))
        except Exception as e:  # only the news strategies need these
            print(f"{name}: {e}", file=sys.stderr)
    return m, last


def main():
    m, last = load_market()
    from stockbot import config, report
    from stockbot.strategies import STRATEGIES
    found, now = {}, datetime.now(NY).timestamp()
    for s in STRATEGIES:
        if s.market != "funds":   # needs 500+ stocks; the page shows the backtest's last holdings instead
            continue
        try:
            sig, close = s.build(m)
            all_steps = steps(sig, close, m.dates, last)
            past = [x for x in all_steps if x["at"] <= now]
            found[s.key] = [*past[-3:], *[x for x in all_steps if x["at"] > now]]
        except Exception as e:
            print(f"{s.key}: {e}", file=sys.stderr)

    # Holding SPY, run through the backtester's own engine, for the comparison line on the charts.
    summary = pd.read_csv(HERE.parent / "results" / "summary.csv")
    hold = {}
    for (start, end, capital, profit), _ in summary.groupby(["start", "end", "capital", "spy_profit"]):
        e = report.hold(m, start, end, capital, config.COST_BPS).equity
        if abs(e.iloc[-1] - capital - profit) < 0.005 * capital:   # must match the published number
            hold[start] = {str(d.date()): round(float(v), 2) for d, v in e.items()}
        else:
            print(f"SPY from {start}: {e.iloc[-1] - capital:.0f} here, {profit:.0f} in summary.csv", file=sys.stderr)
    out = {"asOf": str(last.date()), "strategies": found, "spyHold": hold}
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(out))
    tmp.replace(OUT)


if __name__ == "__main__":
    main()
