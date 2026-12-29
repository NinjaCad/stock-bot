"""Steadier versions of "buy last year's best stock": more stocks, faster switching, and a safety switch.

Every combination is run from every possible starting month, and all of them are counted in the luck score.
"""
from itertools import product

import numpy as np
import pandas as pd

from . import config, engine, taxes

SIZES = (1, 3, 5, 10, 20)
HOLD = (12, 6, 3)          # months between switches
LOOKBACK = (12, 6)         # months of past return used to rank the stocks
SAFETY = (False, True)     # True: sit in cash while SPY is under its 10-month average (Faber 2007), checked monthly
FIRST, SPLIT = "2000-01-03", "2016-12-31"


def signals(m, n, hold, look, safety, offset=0):
    """Equal weight in the n best S&P 500 members of the last `look` months. Offset 0 switches in January."""
    from .strategies import month_ends
    c = m.close.drop(columns=config.MARKET, errors="ignore").ffill(limit=5)
    ends = c[month_ends(m.dates)]
    score = (ends / ends.shift(look) - 1).where(m.member.reindex(index=ends.index, columns=c.columns))
    pick = pd.Series((ends.index.month % 12 - offset) % hold == 0, ends.index) & (score.notna().sum(axis=1) >= n)
    held = ((score.rank(axis=1, ascending=False, method="first") <= n) / n).where(pick, np.nan)
    if safety:
        spy = m.close[config.MARKET][ends.index]
        ok = spy > spy.rolling(10).mean()
        state = held.ffill().fillna(0.0)
        held = state.where(ok, 0.0, axis=0).where(pick | (ok != ok.shift()), np.nan)
    used = held.columns[(held > 0).any()]
    return held[used].reindex(m.dates)


def label(n, hold, look, safety):
    stocks = "Best stock" if n == 1 else f"Best {n} stocks"
    return f"{stocks} of the last {look} months, switch every {hold}{', with safety switch' if safety else ''}"


def key(n, hold, look, safety):
    return f"top{n}_look{look}_hold{hold}{'_safe' if safety else ''}"


def growth(e, a=None, b=None):
    """Growth of $1 between two dates, measured from the close before the first day."""
    before = e.loc[:pd.Timestamp(a) - pd.Timedelta(days=1)] if a else e.iloc[:0]
    return e.loc[:b].iloc[-1] / (before.iloc[-1] if len(before) else config.CAPITAL)


def drop(e):
    return 100 * (e / e.cummax() - 1).min()


def evaluate(m, base, capital=config.CAPITAL, cost=config.COST_BPS, end=None, others=None):
    from .luck import leads, score
    from .report import hold as hold_spy
    from .strategies import equal_weight
    spy = hold_spy(base, FIRST, end, capital, cost)
    sig, _ = equal_weight("member")(m)
    same = engine.run(m, sig.shift(1), None, FIRST, end, capital, cost).equity
    s, later = spy.equity, "2017-01-01"
    tens = [(f"{y}-01-01", f"{y + 9}-12-31") for y in range(2000, 2018)]
    spy_ten, same_ten = ([growth(x, a, b) for a, b in tens] for x in (s, same))
    rows, curves = [], {}
    for n, h, look, safe in product(SIZES, HOLD, LOOKBACK, SAFETY):
        runs = []
        for k in range(h):
            r = engine.run(m, signals(m, n, h, look, safe, k).shift(1), None, FIRST, end, capital, cost)
            curves[f"{key(n, h, look, safe)}@{k}"] = r.equity
            runs.append(r)
        e = [r.equity for r in runs]
        old, new, full = (np.array([growth(x, a, b) for x in e]) for a, b in ((None, SPLIT), (later, None), (None, None)))
        ten = np.array([[growth(x, a, b) for a, b in tens] for x in e])
        so, sn, sf = growth(s, None, SPLIT), growth(s, later), growth(s)
        sharpe = lambda x, a, b: (lambda g: np.sqrt(252) * g.mean() / g.std())(x.loc[a:b].pct_change().dropna() - base.rate.reindex(x.index).loc[a:b] / 252)
        rows.append({"key": key(n, h, look, safe), "strategy": label(n, h, look, safe), "stocks": n, "switch_months": h, "lookback_months": look, "safety_switch": safe,
                     "starts": h, "capital": capital,
                     "early_final": capital * np.median(old), "early_worst": capital * old.min(), "early_spy": capital * so, "early_same_stocks": capital * growth(same, None, SPLIT),
                     "final": capital * np.median(new), "worst": capital * new.min(), "spy": capital * sn, "same_stocks": capital * growth(same, later),
                     "all_final": capital * np.median(full), "all_worst": capital * full.min(), "all_spy": capital * sf, "all_same_stocks": capital * growth(same),
                     "starts_beating_spy_early": int((old > so).sum()), "starts_beating_spy_since_2017": int((new > sn).sum()), "starts_beating_both": int(((old > so) & (new > sn)).sum()),
                     "ten_year_beat_spy_pct": 100 * (ten > np.array(spy_ten)).mean(), "ten_year_beat_same_stocks_pct": 100 * (ten > np.array(same_ten)).mean(),
                     "ten_year_worst": capital * ten.min(), "ten_year_spy_worst": capital * min(spy_ten),
                     "max_drawdown_pct": np.median([drop(x) for x in e]), "worst_drawdown_pct": min(drop(x) for x in e),
                     "drawdown_since_2017_pct": np.median([drop(x.loc[later:]) for x in e]),
                     "early_sharpe": np.median([sharpe(x, None, SPLIT) for x in e]), "sharpe": np.median([sharpe(x, later, None) for x in e]),
                     "after_tax_all_final": capital * taxes.from_trades(runs[0], m, capital)[0]})
    d = pd.DataFrame(rows).set_index("key")
    # Luck over the whole history (every version and start), then since 2017 with every other test added
    whole = score(leads(curves, s))
    recent = leads({k: c.loc["2016-12-30":] for k, c in curves.items()}, s)
    joint = score(recent if others is None else pd.concat([recent, others], axis=1, sort=True)).loc[recent.columns]
    vs_same = score(leads(curves, same))
    for k in d.index:
        mine = [c for c in curves if c.split("@")[0] == k]
        d.loc[k, ["all_edge_t", "all_luck_pct", "all_luck_every_version_pct"]] = whole.loc[mine, ["edge_t", "luck_pct", "luck_all_tests_pct"]].median().to_numpy()
        d.loc[k, "luck_vs_same_stocks_pct"] = vs_same.loc[mine, "luck_all_tests_pct"].median()
        d.loc[k, "luck_since_2017_all_tests_pct"] = joint.loc[mine, "luck_all_tests_pct"].median()
    d["versions_counted"], d["tests_counted"] = len(curves), int(joint.tests_counted.iloc[0])
    facts = {"spy_drop": drop(s), "same_drop": drop(same), "spy_after_tax": capital * taxes.from_trades(spy, base, capital)[0],
             "spy_early_sharpe": sharpe(s, None, SPLIT), "spy_sharpe": sharpe(s, later, None)}
    return d, curves, facts


def picks(m, spec):
    """Every list of stocks one version bought, starting in January."""
    n, h, look, safe = spec
    sig = signals(m, n, h, look, safe).loc["1999-12-01":].dropna(how="all")
    return pd.DataFrame([{"decided": d.date(), "stocks": " ".join(sorted(r.index[r > 0]))} for d, r in sig.iterrows()])


def section(d, facts, academic, capital):
    """The steadier versions, for RESULTS.md."""
    from .report import money, table
    pct = lambda v: "under 1%" if 0 <= v < 1 else f"{v:.0f}%"
    a = d.iloc[0]
    total = int(d.versions_counted.iloc[0])
    row = lambda k, r: [r.strategy, money(r.early_final), money(r.final), f"{r.starts_beating_both} of {r.starts}", pct(r.ten_year_beat_spy_pct), pct(r.max_drawdown_pct), pct(r.all_luck_every_version_pct)]
    head = ["Version", "2000 to 2016", "Since 2017", "Start months that beat SPY in both", "Ten-year stretches that beat SPY", "Worst drop", "Chance of luck"]
    both = d[(d.starts_beating_both == d.starts) & (d.starts >= 6)].sort_values("max_drawdown_pct", ascending=False)
    asked = d.loc[[key(1, 12, 12, False), key(3, 12, 12, False), key(3, 6, 12, False), key(3, 6, 6, False), key(5, 6, 6, False), key(10, 6, 6, False), key(20, 6, 6, False)]]
    pick, rich = d.loc[d.early_sharpe.idxmax()], d.loc[d.early_final.idxmax()]
    safe, plain = d[d.safety_switch], d[~d.safety_switch]
    share = lambda x: f"{x.starts_beating_spy_since_2017.sum()} of {x.starts.sum()}"
    look = lambda n: d[(d.lookback_months == n) & ~d.safety_switch]
    m, w = academic.loc["Momentum, top 10%"], academic.loc["Whole US market"]
    return ["## A steadier version of last year's best stock", "",
            f"We tried {len(d)} versions: the best {', '.join(map(str, SIZES[:-1]))} or {SIZES[-1]} stocks, ranked on the last 12 or 6 months, switching every 12, 6 or 3 months, with and without a safety switch that sits in cash while SPY is under its 10-month average. "
            f"Each ran from every possible start month, {total} runs in all. Amounts are what {money(capital)} became in the middle start month.", "",
            table(asked, head, row), "",
            f"SPY: {money(a.early_spy)} for 2000 to 2016, {money(a.spy)} since 2017, worst drop {pct(facts['spy_drop'])}.", "",
            f"**Versions that beat SPY in both periods from every start month, switching every 6 or 12 months:** {'; '.join(both.strategy) if len(both) else 'none'}.", "",
            "### What made a difference", "",
            f"- **Ranking on 6 months beat ranking on 12.** Without the safety switch, {share(look(6))} runs beat SPY since 2017 against {share(look(12))}. In both periods it was {look(6).starts_beating_both.sum()} against {look(12).starts_beating_both.sum()}.",
            f"- **The safety switch cut drops but cost profit.** With it, {share(safe)} runs beat SPY since 2017. Without it, {share(plain)} did.",
            "- **More stocks meant smaller drops**, but every version that beat SPY in both periods still fell further than SPY at its worst.", "",
            "### Why this is not proven", "",
            f"- **Choosing on the past failed.** Picking the version with the best risk-adjusted return in 2000 to 2016 gives \"{pick.strategy}\". Since 2017 it turned {money(capital)} into {money(pick.final)}, and {pick.starts_beating_spy_since_2017} of its {pick.starts} start months beat SPY. "
            f"Picking the one with the most money gives \"{rich.strategy}\", which turned it into {money(rich.final)}, with {rich.starts_beating_spy_since_2017} of {rich.starts} ahead.",
            f"- **The early years are flattered by missing companies.** Simply holding every stock we have prices for turned {money(capital)} into {money(a.early_same_stocks)} in 2000 to 2016, against {money(a.early_spy)} for SPY, because many failed companies are missing. "
            f"The version with the best 10 stocks over 6 months ended with {money(d.early_final[key(10, 6, 6, False)])}, which is less than that. Since 2017 the gap is not there: holding them all ended with {money(a.same_stocks)}.",
            f"- **A library that includes dead companies shows a much smaller gain.** Its top 10% of stocks by past return turned {money(capital)} into {money(capital + m.profit_2000)} from 2000 to 2016 against {money(capital + w.profit_2000)} for the whole market, and {money(capital + m.profit_2017)} against {money(capital + w.profit_2017)} since 2017.",
            f"- **Chance of luck** counts all {total} runs over the full history. The lowest is {pct(d.all_luck_every_version_pct.min())}, for \"{d.strategy[d.all_luck_every_version_pct.idxmin()]}\". The usual bar is 5%. "
            f"Since 2017, counting all {int(a.tests_counted):,} tests in this project, the lowest is {pct(d.luck_since_2017_all_tests_pct.min())}.", "",
            "All versions are in `results/steady.csv`.", ""]
