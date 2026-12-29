"""Caedmon's idea: each January, put everything in last year's best stock, hold it for the year, then pick again.

The stock must have been in the S&P 500 at that year end, so today's famous names are not picked with hindsight.
"""
import numpy as np
import pandas as pd

from . import config, engine, taxes

FIRST = "2000-01-03"
SIZES = (1, 3, 5, 10, 50)
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def signals(m, n=1, month=1, names=None):
    """Equal weight in the n best stocks of the last 12 months, chosen on the last trading day before `month`."""
    from .strategies import month_ends
    c = m.close.drop(columns=config.MARKET, errors="ignore").ffill(limit=5)
    me = month_ends(m.dates)
    ends = c[me]
    score = ends / ends.shift(12) - 1
    if names is None:
        score = score.where(m.member.reindex(index=ends.index, columns=c.columns))
    else:
        score = score[[x for x in names if x in score]]
    score = score[(ends.index.month % 12 + 1) == month]
    score = score[score.notna().sum(axis=1) >= n]
    held = (score.rank(axis=1, ascending=False, method="first") <= n) / n
    return held.reindex(index=m.dates, columns=c.columns), score


def years(m, score, curve, spy):
    """What was bought each January and how it did."""
    rows = []
    ends = lambda e: e.groupby(e.index.year).last()
    mine, bench = ends(curve), ends(spy)
    for day, r in score.iterrows():
        y = day.year + 1
        if y not in mine.index:
            continue
        t = r.idxmax()
        before = lambda s, first: s[y] / s.get(y - 1, first) - 1
        rows.append({"year": y, "bought": t, "last_year_return_pct": 100 * r.max(), "return_pct": 100 * before(mine, config.CAPITAL),
                     "spy_return_pct": 100 * before(bench, config.CAPITAL), "account": mine[y], "spy_account": bench[y], "stocks_to_choose_from": int(r.notna().sum())})
    return pd.DataFrame(rows).set_index("year")


def evaluate(m, base, capital=config.CAPITAL, cost=config.COST_BPS, end=None, others=None):
    from .luck import leads, score as luck_score
    from .report import edge_t, hold, metrics
    begin, stop = config.HOLDOUT_START, "2016-12-31"
    plans = {f"last_winner_{n}" if n > 1 else "last_winner": (f"Last year's best {n} stocks" if n > 1 else "Last year's best stock", dict(n=n)) for n in SIZES}
    plans["last_winner_dow"] = ("Last year's best Dow stock", dict(names=config.DOW_2016))
    for k in range(2, 13):
        plans[f"last_winner_m{k}"] = (f"Best stock of the last 12 months, picked each {MONTHS[k - 1]}", dict(month=k))
    rows, curves, trades = [], {}, None
    for key, (name, kw) in plans.items():
        where = base if key.endswith("dow") else m
        sig, _ = signals(where, **kw)
        row = {"key": key, "strategy": name, "capital": capital}
        for tag, a, b in (("", begin, end), ("early_", FIRST, stop), ("all_", FIRST, end)):
            if tag and key.endswith("dow"):
                continue                                                      # that list is only known from the end of 2016
            r = engine.run(where, sig.shift(1), None, a, b, capital, cost)
            spy = hold(base, a, b, capital, cost)
            x, s = metrics(r, base.rate, capital), metrics(spy, base.rate, capital)
            row |= {f"{tag}start": r.equity.index[0].date(), f"{tag}end": r.equity.index[-1].date(),
                    **{tag + c: x[c] for c in ("final", "profit", "cagr_pct", "max_drawdown_pct", "sharpe")},
                    f"{tag}spy_profit": s["profit"], f"{tag}spy_max_drawdown_pct": s["max_drawdown_pct"], f"{tag}spy_sharpe": s["sharpe"],
                    f"{tag}edge_t": edge_t(r.equity, spy.equity),
                    f"{tag}after_tax_final": capital * taxes.from_trades(r, where, capital)[0], f"{tag}spy_after_tax_final": capital * taxes.from_trades(spy, base, capital)[0]}
            if not tag:
                curves[key], row["trades"] = r.equity, x["trades"]
            if tag == "all_":
                row["all_luck_pct"] = luck_score(leads({key: r.equity}, spy.equity)).luck_pct.iloc[0]
            if key == "last_winner" and tag != "early_":
                trades = trades or {}
                trades[tag or "now"] = r, spy
        rows.append(row)
    d = pd.DataFrame(rows).set_index("key")
    gaps = leads(curves, hold(base, begin, end, capital, cost).equity)
    odds = luck_score(gaps if others is None else pd.concat([gaps, others], axis=1, sort=True)).loc[gaps.columns]
    d["luck_pct"], d["luck_all_tests_pct"], d["tests_counted"] = odds.luck_pct, odds.luck_all_tests_pct, odds.tests_counted

    r, spy = trades["all_"]
    picks = years(m, signals(m)[1], r.equity, spy.equity)
    # Every ten-year stretch, and the newest one without its best year
    mine, bench = 1 + picks.return_pct / 100, 1 + picks.spy_return_pct / 100
    ten = [(y, mine.loc[y:y + 9].prod(), bench.loc[y:y + 9].prod()) for y in mine.index if y + 9 <= mine.index[-1]]
    recent, best = mine.loc[2017:], mine.loc[2017:].sort_values(ascending=False)
    facts = {"ten": ten, "without": [(k, capital * recent.drop(best.index[:k]).prod(), capital * bench.loc[2017:].drop(best.index[:k]).prod(), list(best.index[:k])) for k in (1, 2, 3)],
             "beat_years": int((mine > bench).sum()), "years": len(mine)}
    return d, picks, trades["now"][0].trades, pd.DataFrame(curves), facts


def section(d, picks, facts, capital):
    """This idea's part of RESULTS.md."""
    from .report import money, table
    pct = lambda v: f"{v:.0f}%"
    x = d.loc["last_winner"]
    sizes = d.loc[[k for k in d.index if "_m" not in k and k != "last_winner_dow"]]
    months = d.loc[[k for k in d.index if "_m" in k]]
    ahead = sum(a > b for _, a, b in facts["ten"])
    late = int(picks.index[picks.account > picks.spy_account][0]) if (picks.account > picks.spy_account).any() else None
    behind = [y for y in picks.index if picks.account[y] < picks.spy_account[y]]
    return ["## Buying last year's best stock", "",
            f"**Since 2017 it turned {money(capital)} into {money(x.final)}, against {money(capital + x.spy_profit)} for SPY. From 2000 to 2016 the same rule turned {money(capital)} into {money(x.early_final)}, against {money(capital + x.early_spy_profit)}.**", "",
            "The rule: on the first trading day of January, put everything in the S&P 500 stock that rose most the year before, hold it all year, then pick again.", "",
            table(picks, ["Year", "Bought", "Its gain the year before", "Its gain while held", "SPY", "Account", "SPY account"],
                  lambda k, r: [str(k), r.bought, pct(r.last_year_return_pct), f"**{pct(r.return_pct)}**", pct(r.spy_return_pct), money(r.account), money(r.spy_account)]), "",
            f"Started in 2000, the account was still behind SPY at the end of {max(behind)}." if behind else "", "",
            "### More than one stock", "",
            table(sizes, ["Plan", "2000 to 2016", "Since 2017", "2000 to now", "After tax, 2000 to now", "Worst drop since 2000", "Chance of luck since 2000, alone"],
                  lambda k, r: [r.strategy, money(r.early_final), money(r.final), f"**{money(r.all_final)}**", money(r.all_after_tax_final), pct(r.all_max_drawdown_pct), "under 1%" if r.all_luck_pct < 1 else pct(r.all_luck_pct)]), "",
            f"SPY over the same dates: {money(capital + x.early_spy_profit)}, {money(capital + x.spy_profit)} and {money(capital + x.all_spy_profit)}, or {money(x.all_spy_after_tax_final)} after tax. Its worst drop was {pct(x.all_spy_max_drawdown_pct)}.", "",
            "### Does it have to be January?", "",
            "The same rule, but picking the best stock of the last 12 months at the start of a different month:", "",
            table(months, ["Picked each", "Since 2017", "Worst drop since 2017", "2000 to now"],
                  lambda k, r: [r.strategy.rsplit(" ", 1)[1], money(r.final), pct(r.max_drawdown_pct), money(r.all_final)]), "",
            f"{int((months.profit > months.spy_profit).sum())} of the 11 other months beat SPY since 2017, and {int((months.all_profit > months.all_spy_profit).sum())} of 11 since 2000.", "",
            "### How far to trust it", "",
            f"- It beat SPY in {facts['beat_years']} of {facts['years']} calendar years, and in {ahead} of {len(facts['ten'])} ten-year stretches.",
            f"- Its worst drop was {pct(x.max_drawdown_pct)} since 2017 and {pct(x.all_max_drawdown_pct)} since 2000.",
            f"- Chance of luck since 2017 is {x.luck_all_tests_pct:.1f}% after counting all {int(x.tests_counted):,} tests, but that only looks at the good stretch. Over the full history it is {x.all_luck_pct:.0f}% even before allowing for the other tests.",
            f"- **How stocks were chosen:** only companies in the S&P 500 at each year end, and listed for that whole year. Our free prices cover {picks.stocks_to_choose_from.iloc[0]} of about 500 companies for the first pick and {picks.stocks_to_choose_from.iloc[-1]} for the latest. "
            "Missing ones mostly failed or were bought, so early results are less certain and may name the wrong winner. "
            "The winners for 2015 to 2024 match [a published list](https://finviz.com/news/266652/the-sp-500s-best-stock-in-2025-may-soar-in-2026-as-the-artificial-intelligence-ai-boom-continues-hint-not-palantir). "
            "That list names Sandisk for 2025. It is left out here because it only began trading in February 2025.",
            f"- From the 30 Dow stocks as they stood at the end of 2016, the same rule turned {money(capital)} into {money(d.final['last_winner_dow'])} since 2017.",
            "- Holding from one January to the next is often a few days short of the full year needed for the lower tax rate.", ""]
