"""Pick a new strategy every January using only earlier years, and trade the result as one account.

The main version repeats the rule from the previous test unchanged: judge every combination since 2011, take the one
behind SPY in the fewest three-year stretches, ties to the most money. The other ways of choosing are there to see
whether the result depends on that wording.
"""
from itertools import product

import numpy as np
import pandas as pd

from . import config, engine, fast_switch, taxes, warning_signs as signs
from .steady import drop, growth

FIRST_YEAR = 2016
RULES = {"behind3": "Fewest three-year stretches behind SPY", "behind1": "Fewest one-year stretches behind SPY", "money": "Most money", "sharpe": "Best return for its risk"}
WINDOWS = {"2011": "Since 2011", "2000": "Since 2000", 3: "Last 3 years", 5: "Last 5 years", 10: "Last 10 years"}
POOLS = {"all": "All 396", "none": "Only the 36 without extra rules"}
MAIN = ("behind3", "2011", "all")
SHUFFLES = 10_000


def parse(key):
    layer, n, look, every = key.rsplit("_", 3)
    return layer, int(n[3:]), int(look[4:]), int(every[5:-1])


def monthly(curves, spy):
    """Month-end values, so thousands of judgements stay quick. The month still running counts up to its last day."""
    t = pd.DataFrame({**curves, "SPY": spy}).resample("ME").last()
    first = pd.DataFrame(float(config.CAPITAL), index=[t.index[0] - pd.offsets.MonthEnd(1)], columns=t.columns)
    return pd.concat([first, t])


def choose(t, year, rule, window, pool):
    """The best combination for `year`, judged only on months that ended before it."""
    start = pd.Timestamp(int(window) - 1 if isinstance(window, str) else year - window - 1, 12, 31)
    x = t.loc[start:f"{year - 1}-12-31"]
    names = [c for c in x.columns if c != "SPY" and (pool == "all" or c.startswith("none_"))]
    keys = [c.split("@")[0] for c in names]
    mine, spy = x[names], x["SPY"]
    d = pd.DataFrame({"money": mine.iloc[-1] / mine.iloc[0]})
    if rule == "sharpe":
        r = mine.pct_change().iloc[1:]
        d["score"] = -r.mean() / r.std()
    elif rule == "money":
        d["score"] = 0.0
    else:
        k = 12 * int(rule[-1])
        d["score"] = ((mine / mine.shift(k)).iloc[k:].lt((spy / spy.shift(k)).iloc[k:], axis=0)).mean()
    g = d.groupby(keys, sort=False)
    d = pd.DataFrame({"money": g.money.median(), "score": g.score.mean() if rule.startswith("behind") else g.score.median()})
    return d.sort_values(["score", "money"], ascending=[True, False]).index[0]


class Book:
    """Builds each strategy's intended holdings once."""
    def __init__(self, m, flag):
        self.m, self.flag, self.made = m, flag, {}

    def weights(self, key, k):
        if (key, k) not in self.made:
            layer, n, look, every = parse(key)
            s = signs.signals(self.m, n, fast_switch.LOOKBACK[look], every, k * every // fast_switch.STARTS, signs.LAYERS[layer], self.flag)
            self.made[key, k] = s
        return self.made[key, k]


def join(book, plan, k):
    """One signal table from {year: strategy}. The change of strategy is decided at the last close of the old year."""
    days = book.m.dates
    parts = []
    for y, key in plan.items():
        s = book.weights(key, k)
        last = days[days < pd.Timestamp(y, 1, 1)][-1]
        opening = s.loc[:last].ffill().iloc[[-1]].fillna(0.0)
        parts.append((opening, s.loc[(s.index > last) & (s.index < days[days < pd.Timestamp(y + 1, 1, 1)][-1])]))
    cols = sorted(set().union(*(s.columns for s, _ in parts)))
    rows = [x for a, b in parts for x in (a.reindex(columns=cols, fill_value=0.0), b.reindex(columns=cols))]
    return pd.concat(rows).reindex(days)


def yearly(e, capital):
    v = e.groupby(e.index.year).last()
    return v / v.shift().fillna(capital) - 1


def evaluate(m, base, flag, curves, capital=config.CAPITAL, cost=config.COST_BPS, end=None):
    from .luck import leads, score
    from .report import hold
    t = monthly(curves, hold(base, signs.FIRST, end, capital, cost).equity)
    begin = f"{FIRST_YEAR}-01-04"
    spy = hold(base, begin, end, capital, cost)
    last = spy.equity.index[-1].year
    spy_tax, spy_year = capital * taxes.from_trades(spy, base, capital)[0], yearly(spy.equity, capital)
    book, rows, kept = Book(m, flag), [], {}
    for rule, window, pool in product(RULES, WINDOWS, POOLS):
        if rule == "behind3" and window == 3:
            continue                                                          # only one three-year stretch to judge
        plan = {y: choose(t, y, rule, window, pool) for y in range(FIRST_YEAR, last + 1)}
        runs = [engine.run(m, join(book, plan, k).shift(1), None, begin, end, capital, cost) for k in range(fast_switch.STARTS)]
        final = np.array([r.equity.iloc[-1] for r in runs])
        tax = np.array([capital * taxes.from_trades(r, m, capital)[0] for r in runs])
        middle = runs[int(np.argsort(final)[len(final) // 2])]                # the start day with the middle result, one real path
        by_year = yearly(middle.equity, capital)
        odds = score(leads({i: r.equity for i, r in enumerate(runs)}, spy.equity)).luck_pct
        to23 = np.median([growth(r.equity.loc[:"2023-12-31"]) for r in runs]) * config.CAPITAL / capital
        kept[rule, window, pool] = plan, runs, by_year, middle
        rows.append({"rule": RULES[rule], "years_judged": WINDOWS[window], "pool": POOLS[pool], "main": (rule, window, pool) == MAIN, "capital": capital,
                     "final": np.median(final), "worst_start": final.min(), "best_start": final.max(), "spy": spy.equity.iloc[-1], "after_tax": np.median(tax), "after_tax_spy": spy_tax,
                     "starts_beating_spy": int((final > spy.equity.iloc[-1]).sum()), "starts": len(runs), "years_beating_spy": int((by_year > spy_year).sum()), "years": len(by_year),
                     "end_2023": capital * to23, "spy_end_2023": capital * growth(spy.equity.loc[:"2023-12-31"]) * config.CAPITAL / capital,
                     "max_drawdown_pct": np.median([drop(r.equity) for r in runs]), "spy_max_drawdown_pct": drop(spy.equity), "luck_pct": odds.median(),
                     "different_strategies": len(set(plan.values())), "next_year": choose(t, last + 1, rule, window, pool)})
    d = pd.DataFrame(rows)
    joint = score(leads({f"{k}@{i}": r.equity for k, (_, runs, _, _) in kept.items() for i, r in enumerate(runs)}, spy.equity)).luck_all_tests_pct.to_numpy()
    d["luck_all_ways_pct"] = np.median(joint.reshape(len(d), -1), axis=1)
    # The same idea in the ten years before, judged on everything since 2000 (thin price data, no sales reports)
    old = {y: choose(t, y, MAIN[0], "2000", "all") for y in range(2006, FIRST_YEAR)}
    before = [engine.run(m, join(book, old, k).shift(1), None, "2006-01-03", f"{FIRST_YEAR - 1}-12-31", capital, cost).equity for k in range(fast_switch.STARTS)]
    before_spy = hold(base, "2006-01-03", f"{FIRST_YEAR - 1}-12-31", capital, cost).equity
    d["next_year"] = [describe(k) for k in d.next_year]
    plan, runs, by_year, middle = kept[MAIN]
    path = middle.equity.groupby(middle.equity.index.year).last()
    record = pd.DataFrame({"strategy": [describe(k) for k in plan.values()], "return_pct": 100 * by_year.to_numpy(), "spy_return_pct": 100 * spy_year.to_numpy(),
                           "account": path.to_numpy(), "spy_account": spy.equity.groupby(spy.equity.index.year).last().to_numpy()}, index=pd.Index(plan, name="year"))
    # A strategy drawn at random every year, from the same pool
    names = [c for c in t if c != "SPY"]
    ends = t.groupby(t.index.year).last()
    each = (ends / ends.shift())[names].T.groupby([c.split("@")[0] for c in names], sort=False).median().T.loc[FIRST_YEAR:last]
    rng = np.random.default_rng(0)
    luck = np.prod([each.loc[y].to_numpy()[rng.integers(0, each.shape[1], SHUFFLES)] for y in each.index], axis=0) * capital
    chained = capital * np.prod([each.loc[y, plan[y]] for y in each.index])
    place = pd.Series({y: 100 * (each.loc[y] < each.loc[y, plan[y]]).mean() for y in each.index})
    record["better_than_pct_of_strategies"] = place
    order = by_year.sub(spy_year).sort_values(ascending=False).index
    facts = {"before": np.median([e.iloc[-1] for e in before]), "before_spy": before_spy.iloc[-1], "before_starts": sum(e.iloc[-1] > before_spy.iloc[-1] for e in before),
             "before_drop": np.median([drop(e) for e in before]), "before_spy_drop": drop(before_spy), "random_middle": np.median(luck), "random_beats_spy_pct": 100 * (luck > spy.equity.iloc[-1]).mean(), "random_as_good_pct": 100 * (luck >= chained).mean(), "average_place": place.mean(),
             "without": [(list(order[:k]), capital * (1 + by_year.drop(order[:k])).prod(), capital * (1 + spy_year.drop(order[:k])).prod()) for k in (1, 2, 3)]}
    return d, record, facts, kept


def describe(key):
    layer, n, look, every = parse(key)
    switch = next(k for k, v in fast_switch.SWITCH.items() if v == every)
    extra = "" if layer == "none" else f"; {signs.LAYER_NAMES[layer][0].lower() + signs.LAYER_NAMES[layer][1:]}"
    return fast_switch.label(n, look, switch) + (f" (rule: {extra[2:]})" if extra else "")


def section(d, record, facts, capital):
    """The new-strategy-every-year test, for RESULTS.md."""
    from .report import money, table
    pct = lambda v: "under 1%" if 0 < v < 1 else f"{v:.0f}%"
    x = d[d.main].iloc[0]
    last = record.index[-1]
    behind = [y for y in record.index if record.account[y] < record.spy_account[y]]
    ahead = d[d.final > d.spy]
    grid = d.assign(row=d.rule + "|" + d.pool).pivot(index="row", columns="years_judged", values="final").reindex(columns=list(WINDOWS.values()))
    grid = grid.loc[list(dict.fromkeys(d.rule + "|" + d.pool))]
    return ["## Picking a new strategy every year", "",
            f"**Choosing again every January turned {money(capital)} into {money(x.final)} from {record.index[0]} to {last}, against {money(x.spy)} for SPY, or {money(x.after_tax)} against {money(x.after_tax_spy)} after tax.** Its worst drop was {pct(x.max_drawdown_pct)}, against {pct(x.spy_max_drawdown_pct)}.", "",
            "Each January it judges all 396 versions from the next section on the years since 2011, takes the one that ended behind SPY in the fewest three-year stretches, and holds it for that year. It never sees the year it is about to trade.", "",
            table(record, ["Year", "Strategy chosen", "Return", "SPY", "Account", "SPY account", "Share of all versions it beat that year"],
                  lambda k, r: [str(k), r.strategy, f"**{pct(r.return_pct)}**", pct(r.spy_return_pct), money(r.account), money(r.spy_account), pct(r.better_than_pct_of_strategies)]), "",
            f"It beat SPY in {x.years_beating_spy} of {x.years} years" + (f" and was last behind at the end of {max(behind)}." if behind else "."), "",
            "### How solid is it?", "",
            table(pd.DataFrame([{"k": "All years", "a": record.account.iloc[-1], "b": record.spy_account.iloc[-1]}] + [{"k": "Without " + ", ".join(map(str, sorted(y))), "a": a, "b": b} for y, a, b in facts["without"]]).set_index("k"),
                  ["Leaving out its best years against SPY", "This plan", "SPY"], lambda k, r: [k, money(r.a), money(r.b)]), "",
            f"- **Chance of luck:** {pct(x.luck_pct)} counting this one plan, {pct(x.luck_all_ways_pct)} counting all {len(d)} ways of choosing below. The usual bar is 5%.",
            f"- **Against random picks:** drawing one of the 396 versions at random each January gave {money(facts['random_middle'])} in the middle case, and {pct(facts['random_as_good_pct'])} of random draws did as well as this plan. "
            f"But {pct(facts['random_beats_spy_pct'])} of random draws also beat SPY, so much of the lead comes from which strategies are on the list, and we made that list after seeing these years.",
            f"- **The ten years before**, 2006 to 2015, choosing on everything since 2000: {money(facts['before'])} against {money(facts['before_spy'])} for SPY, with a worst drop of {pct(facts['before_drop'])} against {pct(facts['before_spy_drop'])}. Free prices miss many failed companies in those years, which flatters this.", "",
            "### Other ways of choosing", "",
            "What the same yearly plan ended with if it judged differently:", "",
            table(grid, ["How it chooses", "From", *grid.columns], lambda k, r: [*k.split("|"), *("" if pd.isna(v) else money(v) for v in r)]), "",
            f"{len(ahead)} of {len(d)} ways beat SPY's {money(x.spy)} by {last}, but only {int((d.end_2023 > d.spy_end_2023).sum())} of {len(d)} were ahead at the end of 2023. Results ran from {money(d.final.min())} to {money(d.final.max())}.", "",
            "### What it would choose next", "",
            f"For {last + 1}, the main plan picks \"{x.next_year}\". The {len(d)} ways of choosing name {d.next_year.nunique()} different strategies, so the choice is not clear-cut. This is what the test would do next, not advice.", "",
            "All ways of choosing are in `results/yearly_choice.csv`.", ""]
