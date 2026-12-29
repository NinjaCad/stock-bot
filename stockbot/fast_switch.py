"""Buying the recent best S&P 500 stocks and switching often: every week, two weeks, month, 3 months or 6 months.

Every combination starts on five different days, so one lucky calendar cannot decide the result.
All of them, and every earlier test, are counted in the luck score.
"""
import os
from concurrent.futures import ProcessPoolExecutor
from itertools import product

import numpy as np
import pandas as pd

from . import config, engine, taxes
from .steady import FIRST, SPLIT, drop, growth

SIZES = (3, 5, 10, 20)
LOOKBACK = {1: 21, 3: 63, 6: 126, 9: 189, 12: 252}                      # months: trading days
SWITCH = {"week": 5, "2 weeks": 10, "month": 21, "3 months": 63, "6 months": 126}
STARTS, LATER, HIGH_COST = 5, "2017-01-01", 20
_shared = {}


def signals(m, n, look, every, offset=0):
    """Equal weight in the n best members of the last `look` trading days, chosen every `every` trading days."""
    c = m.close.drop(columns=config.MARKET, errors="ignore").ffill(limit=5)
    score = (c / c.shift(look) - 1).where(m.member.reindex(index=c.index, columns=c.columns))
    anchor = c.index.searchsorted(pd.Timestamp(FIRST)) - 1 + offset           # offset 0 decides on the last close before 2000
    score = score[(np.arange(len(c)) - anchor) % every == 0]
    score = score[score.notna().sum(axis=1) >= n]
    held = (score.rank(axis=1, ascending=False, method="first") <= n) / n
    return held[held.columns[(held > 0).any()]].reindex(m.dates)


def label(n, look, switch):
    return f"Best {n} of the last {look} month{'s' if look > 1 else ''}, switch every {switch}"


def key(n, look, switch):
    return f"top{n}_look{look}_every{SWITCH[switch]}d"


def stretches(e, years):
    """Growth of $1 over every stretch of this many years, one starting each month."""
    monthly = pd.concat([pd.Series([float(config.CAPITAL)], [e.index[0] - pd.offsets.MonthEnd(1)]), e.resample("ME").last()])
    return (monthly / monthly.shift(12 * years)).dropna().to_numpy()


def _setup(m, end, capital, cost, spy, same):
    _shared.update(m=m, end=end, capital=capital, cost=cost, spy=spy, same=same)


def _one(job):
    n, look, switch, k = job
    m, end, capital, cost = (_shared[x] for x in ("m", "end", "capital", "cost"))
    every = SWITCH[switch]
    sig = signals(m, n, LOOKBACK[look], every, k * every // STARTS).shift(1)
    full = engine.run(m, sig, None, FIRST, end, capital, cost)
    late = engine.run(m, sig, None, LATER, end, capital, cost)
    dear = engine.run(m, sig, None, FIRST, end, capital, HIGH_COST).equity
    held = {}
    for y in (5, 10):
        mine, bench = stretches(full.equity, y), stretches(_shared["spy"], y)
        held |= {f"lost{y}": 100 * (mine < 1).mean(), f"behind{y}": 100 * (mine < bench).mean(), f"behind_same{y}": 100 * (mine < stretches(_shared["same"], y)).mean(), f"worst{y}": mine.min(), f"typical{y}": np.median(mine)}
    return job, full.equity, held | {
        "early": growth(full.equity, None, SPLIT), "late": growth(full.equity, LATER), "all": growth(full.equity),
        "late_tax": taxes.from_trades(late, m, capital)[0], "all_tax": taxes.from_trades(full, m, capital)[0],
        "dear_early": growth(dear, None, SPLIT), "dear_late": growth(dear, LATER), "drop": drop(full.equity),
        "late_drop": drop(full.equity.loc[LATER:]), "orders": late.orders / (len(late.equity) / 252)}


def evaluate(m, base, capital=config.CAPITAL, cost=config.COST_BPS, end=None, others=None):
    from .luck import leads, score
    from .report import hold
    spy, spy_late = hold(base, FIRST, end, capital, cost), hold(base, LATER, end, capital, cost)
    s = spy.equity
    from .strategies import equal_weight
    same = engine.run(m, equal_weight("member")(m)[0].shift(1), None, FIRST, end, capital, cost).equity      # every stock we have, equally
    bench = {"early": growth(s, None, SPLIT), "late": growth(s, LATER), "all": growth(s),
             "late_tax": taxes.from_trades(spy_late, base, capital)[0], "all_tax": taxes.from_trades(spy, base, capital)[0], "drop": drop(s)}
    for y in (5, 10):
        x = stretches(s, y)
        bench |= {f"lost{y}": 100 * (x < 1).mean(), f"worst{y}": x.min(), f"typical{y}": np.median(x)}
    jobs = list(product(SIZES, LOOKBACK, SWITCH, range(STARTS)))
    with ProcessPoolExecutor(max(1, min(8, (os.cpu_count() or 2) - 1)), initializer=_setup, initargs=(m, end, capital, cost, s, same)) as pool:
        done = list(pool.map(_one, jobs, chunksize=5))
    curves = {f"{key(*j[:3])}@{j[3]}": e for j, e, _ in done}
    stats = pd.DataFrame([{"key": key(*j[:3]), "n": j[0], "look": j[1], "switch": j[2], **x} for j, _, x in done])
    rows = []
    for k, g in stats.groupby("key", sort=False):
        a = g.iloc[0]
        mid = lambda c: capital * g[c].median()
        rows.append({"key": k, "strategy": label(a.n, a.look, a.switch), "stocks": a.n, "lookback_months": a.look, "switch_every": a.switch, "starts": len(g), "capital": capital,
                     "early_final": mid("early"), "early_worst": capital * g.early.min(), "early_spy": capital * bench["early"],
                     "final": mid("late"), "worst": capital * g.late.min(), "spy": capital * bench["late"],
                     "after_tax_final": mid("late_tax"), "after_tax_worst": capital * g.late_tax.min(), "after_tax_spy": capital * bench["late_tax"],
                     "all_final": mid("all"), "all_after_tax_final": mid("all_tax"), "all_after_tax_spy": capital * bench["all_tax"],
                     "starts_beating_both": int(((g.early > bench["early"]) & (g.late > bench["late"])).sum()),
                     "starts_beating_after_tax": int((g.late_tax > bench["late_tax"]).sum()),
                     "high_cost_early_final": mid("dear_early"), "high_cost_final": mid("dear_late"),
                     "max_drawdown_pct": g["drop"].median(), "drawdown_since_2017_pct": g.late_drop.median(), "spy_max_drawdown_pct": bench["drop"], "orders_a_year": g.orders.median(),
                     **{f"{y}y_{c}": v for y in (5, 10) for c, v in {
                         "lost_money_pct": g[f"lost{y}"].mean(), "behind_spy_pct": g[f"behind{y}"].mean(), "behind_same_stocks_pct": g[f"behind_same{y}"].mean(), "worst": capital * g[f"worst{y}"].min(), "typical": mid(f"typical{y}"),
                         "spy_lost_money_pct": bench[f"lost{y}"], "spy_worst": capital * bench[f"worst{y}"], "spy_typical": capital * bench[f"typical{y}"]}.items()}})
    d = pd.DataFrame(rows).set_index("key")
    gaps = leads(curves, s)
    odds = score(gaps if others is None else pd.concat([gaps, others], axis=1, sort=True)).loc[gaps.columns]
    group = pd.Series([c.split("@")[0] for c in gaps.columns], gaps.columns)
    d["luck_pct"], d["luck_all_tests_pct"] = odds.luck_pct.groupby(group).median(), odds.luck_all_tests_pct.groupby(group).median()
    d["tests_counted"] = int(odds.tests_counted.iloc[0])
    return d, curves


ASKED = (5, 6, "2 weeks")


def picks(m, spec=ASKED):
    """Every list of stocks one combination bought, for the first start day."""
    n, look, switch = spec
    sig = signals(m, n, LOOKBACK[look], SWITCH[switch]).loc["1999-12-01":].dropna(how="all")
    return pd.DataFrame([{"decided": d.date(), "stocks": " ".join(sorted(r.index[r > 0]))} for d, r in sig.iterrows()])


def section(d, capital):
    """The fast-switching combinations, for RESULTS.md."""
    from .report import money, table
    pct = lambda v: "under 1%" if 0 < v < 1 else f"{v:.0f}%"
    a, x = d.iloc[0], d.loc[key(*ASKED)]
    head = ["Combination", "2000 to 2016", "Since 2017", "Since 2017, after tax", "Lost money over 10 years", "Behind SPY after 10 years", "Worst drop"]
    row = lambda k, r: [r.strategy, money(r.early_final), money(r.final), money(r.after_tax_final), pct(r["10y_lost_money_pct"]), pct(r["10y_behind_spy_pct"]), pct(r.max_drawdown_pct)]
    pace = d.loc[[key(5, 6, w) for w in SWITCH]]
    back = d.loc[[key(5, k, "2 weeks") for k in LOOKBACK]]
    steady = d[(d.starts_beating_both == d.starts) & (d.starts_beating_after_tax == d.starts) & (d["10y_lost_money_pct"] == 0)].sort_values("10y_behind_spy_pct")
    older = d.loc[d.early_final.idxmax()]
    order = d.early_final.rank().corr(d.final.rank())
    low = d.loc[d.luck_all_tests_pct.idxmin()]
    by = d.groupby("lookback_months")["10y_behind_spy_pct"].mean()
    return ["## Switching more often", "",
            f"We tried {len(d)} combinations: the best {', '.join(map(str, SIZES[:-1]))} or {SIZES[-1]} S&P 500 stocks of the last 1, 3, 6, 9 or 12 months, switching every week, 2 weeks, month, 3 months or 6 months. "
            f"Each started on {STARTS} different days. Amounts are what {money(capital)} became from the middle start day.", "",
            f"**{x.strategy}** turned {money(capital)} into {money(x.final)} since 2017, or {money(x.after_tax_final)} after tax, against {money(a.spy)} and {money(a.after_tax_spy)} for SPY. "
            f"It never lost money over 10 years, but it ended behind SPY in {pct(x['10y_behind_spy_pct'])} of ten-year stretches, and its worst drop was {pct(x.max_drawdown_pct)}.", "",
            "### How often to switch, for the best 5 of the last 6 months", "", table(pace, head, row), "",
            "### How far back to look, for the best 5 switched every 2 weeks", "", table(back, head, row), "",
            f"SPY: {money(a.early_spy)}, {money(a.spy)} and {money(a.after_tax_spy)} after tax. It lost money in {pct(a['10y_spy_lost_money_pct'])} of ten-year stretches, and its worst drop was {pct(a.spy_max_drawdown_pct)}.", "",
            "### Best for a long-term investor", "",
            f"{len(steady)} of {len(d)} combinations beat SPY in both periods and after tax since 2017 from every start day, and never lost money over any ten years. These ended behind SPY least often:", "",
            table(steady.head(8), head, row), "",
            f"Looking back 9 months was the most dependable: on average those combinations ended ten years behind SPY {pct(by[9])} of the time, against {pct(by[6])} for 6 months and {pct(by[12])} for 12.", "",
            "### How far to trust it", "",
            f"- **Trading costs matter.** At {HIGH_COST / 100:.2f}% a trade instead of 0.05%, {x.strategy[0].lower() + x.strategy[1:]} ends with {money(x.high_cost_final)} since 2017 instead of {money(x.final)}. It places about {x.orders_a_year:.0f} orders a year.",
            f"- **Drops are deep.** The smallest worst drop of any combination is {pct(d.max_drawdown_pct.max())}, against {pct(a.spy_max_drawdown_pct)} for SPY.",
            f"- **The early years are flattered**, because many failed companies are missing from free data. Against simply holding every stock we have, {x.strategy[0].lower() + x.strategy[1:]} ended ten years behind {pct(x['10y_behind_same_stocks_pct'])} of the time.",
            f"- **Choosing on the past.** The combination with the most money in 2000 to 2016 was \"{older.strategy}\". Since 2017 it turned {money(capital)} into {money(older.final)}. Across all {len(d)}, the link between the two periods' rankings is {order:.2f}, where 1 is a perfect match and 0 is none.",
            f"- **Chance of luck** counts all {int(a.tests_counted):,} tests in this project. It is {pct(x.luck_all_tests_pct)} for {x.strategy[0].lower() + x.strategy[1:]}. The lowest is {pct(low.luck_all_tests_pct)}, for \"{low.strategy}\". The usual bar is 5%.",
            "- Ten-year stretches overlap, one starting each month, so they are far fewer independent tests than they look. They are before tax.", "",
            "All combinations are in `results/fast_switch.csv`.", ""]
