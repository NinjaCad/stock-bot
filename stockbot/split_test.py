"""Choose one combination using only 2000 to 2014, then run that single choice on 2015 to 2025.

The rule was fixed before looking at how any choice did afterwards. For a long-term investor: the combination that
ended behind SPY in the fewest five-year stretches, with ties going to the one that made the most money.
Three other rules are shown so the result does not hang on that wording.
"""
import numpy as np
import pandas as pd

from . import config, engine, fast_switch, steady, taxes
from .fast_switch import stretches
from .steady import drop, growth

CHOOSE_END, TEST_START, TEST_END = "2014-12-31", "2015-01-02", "2025-12-31"
RULES = {"behind5": "Fewest five-year stretches behind SPY (the rule we fixed first)", "money": "Most money",
         "behind10": "Fewest ten-year stretches behind SPY", "sharpe": "Best return for its risk"}


def score_past(curves, spy, rate, end):
    """Every combination judged only on days up to `end`, averaged over its start days."""
    s = spy.loc[:end]
    bench = {y: stretches(s, y) for y in (5, 10)}
    rows = []
    for name, e in curves.items():
        e = e.loc[:end]
        g = e.pct_change().dropna()
        x = g - rate.reindex(g.index) / 252
        rows.append({"key": name.split("@")[0], "money": growth(e), "sharpe": np.sqrt(252) * x.mean() / g.std(),
                     **{f"behind{y}": 100 * (stretches(e, y) < bench[y]).mean() if len(bench[y]) else np.nan for y in (5, 10)}})
    d = pd.DataFrame(rows).groupby("key", sort=False)
    return d[["behind5", "behind10"]].mean().join(d[["money", "sharpe"]].median())


def choose(past, rule):
    up = rule in ("money", "sharpe")
    return past.sort_values([rule, "money"], ascending=[not up, False]).index[0]


def rebuild(m, key):
    """The signals behind a key, one table for each start day."""
    if key.startswith("top") and "_every" in key:
        n, look, every = key[3:].split("_")
        n, look, every = int(n), fast_switch.LOOKBACK[int(look[4:])], int(every[5:-1])
        return [fast_switch.signals(m, n, look, every, k * every // fast_switch.STARTS) for k in range(fast_switch.STARTS)]
    bits = key[3:].split("_")
    n, look, hold = int(bits[0]), int(bits[1][4:]), int(bits[2][4:])
    return [steady.signals(m, n, hold, look, "safe" in bits, k) for k in range(hold)]


def evaluate(m, base, curves, names, capital=config.CAPITAL, cost=config.COST_BPS):
    from .luck import leads, score
    from .report import hold
    from .strategies import equal_weight
    spy_all = hold(base, steady.FIRST, TEST_END, capital, cost).equity
    past = score_past(curves, spy_all, base.rate, CHOOSE_END)
    spy = hold(base, TEST_START, TEST_END, capital, cost)
    same = engine.run(m, equal_weight("member")(m)[0].shift(1), None, TEST_START, TEST_END, capital, cost).equity
    bench5 = stretches(spy.equity, 5)
    after = pd.Series({k: growth(e.loc[:TEST_END], "2015-01-01") for k, e in curves.items()})
    later = after.groupby(after.index.str.split("@").str[0], sort=False).median()
    spy_later = growth(spy_all, "2015-01-01")
    rows, years = [], {}
    for rule, words in RULES.items():
        k = choose(past, rule)
        runs = [engine.run(m, s.shift(1), None, TEST_START, TEST_END, capital, cost) for s in rebuild(m, k)]
        end = np.array([r.equity.iloc[-1] for r in runs])
        tax = np.array([capital * taxes.from_trades(r, m, capital)[0] for r in runs])
        odds = score(leads({i: r.equity for i, r in enumerate(runs)}, spy.equity))
        by_year = lambda e: e.groupby(e.index.year).last().pct_change().fillna(e.groupby(e.index.year).last().iloc[0] / capital - 1)
        years[k] = pd.concat([by_year(r.equity) for r in runs], axis=1).median(axis=1) * 100
        rows.append({"rule": rule, "rule_words": words, "key": k, "strategy": names[k], "starts": len(runs), "capital": capital,
                     "choosing_final": capital * past.money[k], "choosing_spy": capital * growth(spy_all, None, CHOOSE_END), "choosing_behind_spy_5y_pct": past.behind5[k],
                     "test_final": np.median(end), "test_worst": end.min(), "test_best": end.max(), "test_spy": spy.equity.iloc[-1], "test_same_stocks": same.iloc[-1],
                     "test_after_tax": np.median(tax), "test_after_tax_spy": capital * taxes.from_trades(spy, base, capital)[0],
                     "starts_beating_spy": int((end > spy.equity.iloc[-1]).sum()), "starts_beating_after_tax": int((tax > capital * taxes.from_trades(spy, base, capital)[0]).sum()),
                     "test_drawdown_pct": np.median([drop(r.equity) for r in runs]), "test_spy_drawdown_pct": drop(spy.equity),
                     "test_5y_behind_spy_pct": 100 * np.mean([(stretches(r.equity, 5) < bench5).mean() for r in runs]),
                     "test_5y_lost_money_pct": 100 * np.mean([(stretches(r.equity, 5) < 1).mean() for r in runs]),
                     "luck_pct": odds.luck_pct.median(), "luck_highest_pct": odds.luck_pct.max(),
                     "rank_in_test": int(later.rank(ascending=False)[k]), "combinations": len(later), "combinations_beating_spy": int((later > spy_later).sum())})
    d = pd.DataFrame(rows).set_index("rule")
    table = pd.DataFrame(years).assign(SPY=by_year(spy.equity) * 100)
    cuts = []
    for y in range(2009, 2021):
        p = score_past(curves, spy_all, base.rate, f"{y}-12-31")
        for rule in ("behind5", "money"):
            k = choose(p, rule)
            g = np.median([growth(e.loc[:TEST_END], f"{y + 1}-01-01") for c, e in curves.items() if c.split("@")[0] == k])
            cuts.append({"chosen_with_data_to": y, "rule": rule, "strategy": names[k], "final": capital * g, "spy": capital * growth(spy_all, f"{y + 1}-01-01")})
    past = past.assign(strategy=pd.Series(names), choosing_final=capital * past.money, test_final=capital * later, place_when_choosing=past.sort_values(["behind5", "money"], ascending=[True, False]).assign(i=range(1, len(past) + 1)).i,
                       place_in_test=later.rank(ascending=False).astype(int))
    return d, table, pd.DataFrame(cuts), past.drop(columns="money")


# S&P 500 companies that collapsed, with the ticker and the day each left the index in the membership list
CRASHED = {"Enron": "ENE", "WorldCom": "WCOM", "Nortel Networks": "NT", "Global Crossing": "GX", "Kmart": "KM", "Lehman Brothers": "LEH", "Washington Mutual": "WM",
           "Bear Stearns": "BSC", "Countrywide": "CFC", "Fannie Mae": "FNM", "Eastman Kodak": "EK", "Silicon Valley Bank": "SIVB", "First Republic": "FRC"}


def coverage(m):
    """How many S&P 500 companies we have prices for at each year end, and which collapsed ones are there."""
    from . import sources
    raw = sources.members()
    ends = pd.Series(m.dates, m.dates).groupby(m.dates.year).last()
    count = pd.DataFrame([{"year": y, "in_index": int(((raw.start_date <= d) & (raw.end_date.isna() | (raw.end_date > d))).sum()),
                           "with_prices": int(m.member.loc[d].drop(config.MARKET, errors="ignore").sum())} for y, d in ends.items() if y >= 1999]).set_index("year")
    rows = []
    for name, t in CRASHED.items():
        r = raw[(raw.ticker == t) & raw.end_date.notna()].iloc[0]
        there = t in m.member and bool(m.member.loc[r.start_date:r.end_date, t].any())
        rows.append({"company": name, "ticker": t, "left_index": r.end_date.date(), "in_index_list": True, "prices_found": there})
    return count, pd.DataFrame(rows)


def section(d, years, cuts, past, count, crashed, capital):
    """The choose-then-test split, for RESULTS.md."""
    from .report import money, table
    pct = lambda v: f"{v:.0f}%"
    x = d.loc["behind5"]
    main = cuts[cuts.rule == "behind5"]
    plain = past[~past.index.str.contains("safe")].sort_values(["behind5", "choosing_final"], ascending=[True, False]).iloc[0]
    fav = past.loc[fast_switch.key(5, 6, "3 months")]
    wins = int((main.final > main.spy).sum())
    return ["## Choosing on 2000 to 2014, then testing on 2015 to 2025", "",
            f"**The strategy that looked best in 2000 to 2014 went on to lose to SPY.** It turned {money(capital)} into {money(x.test_final)} from 2015 to 2025, against {money(x.test_spy)}.", "",
            f"We let the {int(x.combinations)} combinations in the two sections below compete using only 2000 to 2014. The winner was the one that ended behind SPY in the fewest five-year stretches, a rule fixed before looking at what came next. "
            f"It chose \"{x.strategy}\", which had turned {money(capital)} into {money(x.choosing_final)} against {money(x.choosing_spy)} for SPY.", "",
            table(d, ["Rule for choosing", "It chose", "2000 to 2014", "2015 to 2025", "After tax", "Start months that beat SPY", "Worst drop"],
                  lambda k, r: [r.rule_words, r.strategy, money(r.choosing_final), f"**{money(r.test_final)}**", money(r.test_after_tax), f"{r.starts_beating_spy} of {r.starts}", pct(r.test_drawdown_pct)]), "",
            f"SPY: {money(x.choosing_spy)} for 2000 to 2014, {money(x.test_spy)} for 2015 to 2025, {money(x.test_after_tax_spy)} after tax, worst drop {pct(x.test_spy_drawdown_pct)}.", "",
            f"- **Its place:** first of {int(x.combinations)} when choosing, {int(x.rank_in_test)} of {int(x.combinations)} afterwards. {int(x.combinations_beating_spy)} of the {int(x.combinations)} beat SPY in the later period, but the earlier ranking did not point to them.",
            f"- **Without the safety switch**, the same rule picks \"{plain.strategy}\", which turned {money(capital)} into {money(plain.test_final)} in 2015 to 2025. That also trails SPY.",
            f"- **\"{fav.strategy}\"**, which looked best when we judged on all years, was number {int(fav.place_when_choosing)} of {int(x.combinations)} on 2000 to 2014. It ended 2015 to 2025 with {money(fav.test_final)}, but only hindsight would have picked it.",
            f"- **Its luck score** for 2015 to 2025 is {pct(x.luck_pct)}, counting this one choice only. The usual bar is 5%.",
            f"- **Other cut years:** choosing with data up to the end of each year from {main.chosen_with_data_to.min()} to {main.chosen_with_data_to.max()} and then running to 2025, the choice beat SPY in {wins} of {len(main)}.",
            "- **Not a fully clean test:** we had already seen 2015 to 2025 when we decided which combinations to try, which should help the later results, not hurt them.", "",
            "### Are crashed companies in our data?", "",
            "They are in the list of index members, so the rules know they existed. Their prices are not in the free Yahoo data, so the rules can never buy them:", "",
            table(crashed.set_index("company"), ["Company", "Left the S&P 500", "Prices in our data"], lambda k, r: [k, str(r.left_index), "Yes" if r.prices_found else "**No**"]), "",
            f"We have prices for {count.with_prices[1999]} of {count.in_index[1999]} members at the end of 1999, {count.with_prices[2007]} of {count.in_index[2007]} at the end of 2007, {count.with_prices[2014]} of {count.in_index[2014]} at the end of 2014 and {count.with_prices[2025]} of {count.in_index[2025]} at the end of 2025. "
            "Companies that were bought by others are missing too, so the gap is not only failures.", ""]
