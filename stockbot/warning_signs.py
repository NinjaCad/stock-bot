"""Recent winners, minus stocks that look past their peak, with an exit on plain warning signs.

Every rule and the split were fixed before any result was seen. Each uses only what was public by that day's close.
"""
import os
from concurrent.futures import ProcessPoolExecutor
from itertools import product

import numpy as np
import pandas as pd

from . import company, config, engine, fast_switch, taxes
from .steady import FIRST, drop, growth

CHOOSE_START, CHOOSE_END, TEST_START = "2011-01-03", "2018-12-31", "2019-01-02"     # free sales data starts around 2011; two equal halves
RULES = {"old_peak": "No new all-time high in 3 years", "stretched": "Price over 3 times its 5-year average", "sales": "Sales down on a year ago, two reports running",
         "losses": "Lost money, two reports running", "filing": "Late report, unreliable accounts or bankruptcy notice in the past year",
         "crash": "Fell 15% more than SPY in one day in the past 3 months", "market": "SPY under its 10-month average while news mood is below normal"}
PEAK, WARN = ("old_peak", "stretched", "sales", "losses"), ("filing", "crash", "market")
LAYERS = {"none": (), **{r: (r,) for r in RULES}, "peak": PEAK, "warn": WARN, "all": PEAK + WARN}
LAYER_NAMES = {"none": "No extra rules", **RULES, "peak": "All four past-its-peak rules", "warn": "All three warning rules", "all": "Everything together"}
SIZES, LOOKS, SWITCHES = (3, 5, 10, 20), (6, 9, 12), ("month", "3 months", "6 months")
_shared = {}


def _known(events, days, columns):
    """Latest value of a dated event table on each trading day, usable from the day after it was filed."""
    t = events.pivot_table(index="filed", columns="ticker", values="flag", aggfunc="last").reindex(columns=columns)
    t.index = t.index + pd.Timedelta(days=1)
    return t.reindex(t.index.union(days)).ffill().reindex(days)


def flags(m, prices, reports, warnings):
    """One True/False table per stock rule, plus the market rule as a single series."""
    stocks, days = m.close.columns.drop(config.MARKET), m.dates
    p = prices.reindex(columns=stocks).loc[:days[-1]]
    listed = p.notna().cumsum()
    high = p.cummax()
    pos = pd.DataFrame(np.arange(len(p))[:, None] * np.ones(p.shape[1]), p.index, p.columns)
    since = pos - pos.where(p >= high).ffill()
    out = {"old_peak": ((since > 756) & (listed > 756)), "stretched": p > 3 * p.rolling(1260, min_periods=756).mean()}
    out = {k: v.reindex(days, method="ffill").fillna(False).astype(bool) for k, v in out.items()}
    for what, name in (("sales", "sales"), ("profit", "losses")):
        r = reports[reports.what == what].sort_values(["ticker", "filed"])
        bad = (r.value < r.year_before).where(r.year_before.notna()) if what == "sales" else r.value < 0
        r = r.assign(bad=bad.astype(float)).dropna(subset=["bad"])
        r["flag"] = ((r.bad == 1) & (r.groupby("ticker").bad.shift() == 1)).astype(float)
        out[name] = _known(r, days, stocks) == 1
    w = warnings[warnings.why != "checked"].drop_duplicates(["ticker", "filed"])
    hit = w.assign(n=1).pivot_table(index="filed", columns="ticker", values="n", aggfunc="max").reindex(columns=stocks)
    hit.index = hit.index + pd.Timedelta(days=1)
    recent = hit.reindex(pd.date_range("1997-01-01", days[-1])).fillna(0).rolling(365, min_periods=1).max()
    out["filing"] = recent.reindex(days) > 0
    move = m.close.ffill(limit=5).pct_change(fill_method=None)
    out["crash"] = (move[stocks].sub(move[config.MARKET], axis=0) <= -0.15).rolling(63, min_periods=1).max() > 0
    from .strategies import known_by, month_ends
    spy = m.close[config.MARKET][month_ends(days)]
    mood = known_by((m.mood - m.mood.rolling(365).mean()).dropna(), days, 10)
    out["market"] = ((spy < spy.rolling(10).mean()) & (mood.reindex(spy.index) < 0)).reindex(days).astype(float).where(month_ends(days)).ffill().fillna(0) > 0
    return out


def signals(m, n, look, every, offset=0, rules=(), flag=None):
    """The n best recent winners that no rule objects to. Warning rules also sell between switches, into cash."""
    c = m.close.drop(columns=config.MARKET, errors="ignore").ffill(limit=5)
    score = (c / c.shift(look) - 1).where(m.member.reindex(index=c.index, columns=c.columns))
    for r in rules:
        if r != "market":
            score = score.mask(flag[r].reindex(columns=c.columns))
    anchor = c.index.searchsorted(pd.Timestamp(FIRST)) - 1 + offset
    when = pd.Series((np.arange(len(c)) - anchor) % every == 0, c.index) & (score.notna().sum(axis=1) >= n)
    chosen = (score[when].rank(axis=1, ascending=False, method="first") <= n) / n
    chosen = chosen[chosen.columns[(chosen > 0).any()]]
    want = chosen.reindex(c.index).ffill().fillna(0.0)
    block = when.cumsum()
    for r in set(rules) & {"filing", "crash"}:
        gone = flag[r][want.columns].astype(int).groupby(block).cummax().astype(bool)
        want = want.mask(gone, 0.0)
    if "market" in rules:
        want = want.mask(flag["market"], 0.0)
    # Everything is reset on a switch day; in between, only what changed is traded
    out = want.where(want.ne(want.shift()) | when.to_numpy()[:, None], np.nan)
    out[(block == 0).to_numpy()] = np.nan
    return out


def key(n, look, switch, layer):
    return f"{layer}_top{n}_look{look}_every{fast_switch.SWITCH[switch]}d"


def _setup(m, flag, end, capital, cost):
    _shared.update(m=m, flag=flag, end=end, capital=capital, cost=cost)


def _one(job):
    n, look, switch, layer, k = job
    s, every = _shared, fast_switch.SWITCH[switch]
    sig = signals(s["m"], n, fast_switch.LOOKBACK[look], every, k * every // fast_switch.STARTS, LAYERS[layer], s["flag"])
    r = engine.run(s["m"], sig.shift(1), None, FIRST, s["end"], s["capital"], s["cost"])
    late = engine.run(s["m"], sig.shift(1), None, TEST_START, s["end"], s["capital"], s["cost"])
    return job, r.equity, s["capital"] * taxes.from_trades(late, s["m"], s["capital"])[0], late.exposure


def missed(m, flag, look=126, ahead=252):
    """What each rule skipped among each month's 20 strongest stocks, and how those did over the next year."""
    from .strategies import month_ends
    c = m.close.drop(columns=config.MARKET).ffill()
    score = (c / c.shift(look) - 1).where(m.member.reindex(columns=c.columns))
    future = c.shift(-ahead) / c - 1
    days = m.dates[month_ends(m.dates) & (m.dates >= CHOOSE_START)]
    days = days[days <= m.dates[-ahead - 1]]
    top = score.loc[days].rank(axis=1, ascending=False, method="first") <= 20
    long = future.loc[days].where(top).rename_axis(index="day", columns="ticker").stack().dropna().mul(100).rename("next_year_pct").reset_index()
    for r in RULES:
        if r != "market":
            long[r] = [bool(flag[r].at[d, t]) for d, t in zip(long.day, long.ticker)]
    rows = []
    for r in [x for x in RULES if x != "market"]:
        a, b = long[long[r]], long[~long[r]]
        rows.append({"rule": r, "skipped": len(a), "of": len(long), "skipped_next_year_avg_pct": a.next_year_pct.mean(), "kept_next_year_avg_pct": b.next_year_pct.mean(),
                     "skipped_next_year_middle_pct": a.next_year_pct.median(), "kept_next_year_middle_pct": b.next_year_pct.median(),
                     "skipped_lost_over_20_pct": 100 * (a.next_year_pct < -20).mean(), "kept_lost_over_20_pct": 100 * (b.next_year_pct < -20).mean()})
    big = [x for x in RULES if x != "market"]
    worst = long[long[big].any(axis=1)].sort_values("next_year_pct", ascending=False).drop_duplicates("ticker").head(15)
    worst = worst.assign(rules=[", ".join(r for r in big if row[r]) for _, row in worst.iterrows()])
    return pd.DataFrame(rows).set_index("rule"), worst[["day", "ticker", "next_year_pct", "rules"]], long


def _judge(curves, spy, start, end):
    """Each combination over one period: how often behind SPY after three years, money made, worst drop."""
    rebase = lambda e: e.loc[start:end] / (growth(e.loc[:end]) / growth(e.loc[:end], start)) if len(e.loc[:pd.Timestamp(start) - pd.Timedelta(days=1)]) else e.loc[start:end]
    bench = fast_switch.stretches(rebase(spy), 3)                              # each period starts from the same amount
    rows = []
    for name, e in curves.items():
        x = e.loc[start:end]
        rows.append({"key": name.split("@")[0], "money": growth(e.loc[:end], start), "drop": drop(x), "behind3": 100 * (fast_switch.stretches(rebase(e), 3) < bench).mean()})
    d = pd.DataFrame(rows).groupby("key", sort=False)
    return d[["money", "drop"]].median().join(d[["behind3"]].mean())


def _pick(past):
    return past.sort_values(["behind3", "money"], ascending=[True, False]).index[0]


def evaluate(m, base, flag, capital=config.CAPITAL, cost=config.COST_BPS, end=None):
    from .luck import leads, score
    from .report import hold
    spy = hold(base, FIRST, end, capital, cost).equity
    late_spy = hold(base, TEST_START, end, capital, cost)
    jobs = list(product(SIZES, LOOKS, SWITCHES, LAYERS, range(fast_switch.STARTS)))
    with ProcessPoolExecutor(max(1, min(8, (os.cpu_count() or 2) - 1)), initializer=_setup, initargs=(m, flag, end, capital, cost)) as pool:
        done = list(pool.map(_one, jobs, chunksize=10))
    curves = {f"{key(*j[:4])}@{j[4]}": e for j, e, _, _ in done}
    tax = pd.Series({k: x[2] for k, x in zip(curves, done)})
    held = pd.Series({k: x[3] for k, x in zip(curves, done)})
    of = lambda s: s.groupby(s.index.str.split("@").str[0], sort=False).median()
    last = spy.index[-1]
    old, past, test = _judge(curves, spy, FIRST, "2010-12-31"), _judge(curves, spy, CHOOSE_START, CHOOSE_END), _judge(curves, spy, TEST_START, last)
    d = pd.DataFrame([{"key": key(*j[:4]), "strategy": fast_switch.label(*j[:3]), "layer": j[3], "extra_rules": LAYER_NAMES[j[3]], "same": key(*j[:3], "")} for j in jobs if j[4] == 0]).set_index("key")
    for tag, x in (("before_2011", old), ("choosing", past), ("test", test)):
        d[[f"{tag}_final", f"{tag}_drawdown_pct", f"{tag}_behind_spy_3y_pct"]] = (x[["money", "drop", "behind3"]] * [capital, 1, 1]).loc[d.index].to_numpy()
    d["test_after_tax"], d["test_invested_pct"] = of(tax)[d.index], 100 * of(held)[d.index]
    d["place_when_choosing"] = d.sort_values(["choosing_behind_spy_3y_pct", "choosing_final"], ascending=[True, False]).assign(i=range(1, len(d) + 1)).i
    d["place_in_test"] = d.test_final.rank(ascending=False).astype(int)
    bench = {"before_2011": capital * growth(spy.loc[:"2010-12-31"]), "choosing": capital * growth(spy.loc[:CHOOSE_END], CHOOSE_START), "test": capital * growth(spy, TEST_START),
             "after_tax": capital * taxes.from_trades(late_spy, base, capital)[0], "drop_choosing": drop(spy.loc[CHOOSE_START:CHOOSE_END]), "drop_test": drop(spy.loc[TEST_START:]), "drop_before": drop(spy.loc[:"2010-12-31"])}
    # What each layer adds: the same strategy with and without it
    rows = []
    for layer in LAYERS:
        a, b = d[d.layer == layer].set_index("same"), d[d.layer == "none"].set_index("same")
        row = {"layer": layer, "rules": LAYER_NAMES[layer], "strategies": len(a)}
        for tag in ("before_2011", "choosing", "test"):
            ratio = a[f"{tag}_final"] / b[f"{tag}_final"]
            row |= {f"{tag}_final": a[f"{tag}_final"].median(), f"{tag}_money_change_pct": 100 * (ratio.median() - 1), f"{tag}_improved": int((ratio > 1).sum()),
                    f"{tag}_drawdown_pct": a[f"{tag}_drawdown_pct"].median(), f"{tag}_beat_spy": int((a[f"{tag}_final"] > bench[tag]).sum())}
        rows.append(row | {"test_after_tax": a.test_after_tax.median(), "test_invested_pct": a.test_invested_pct.median()})
    layers = pd.DataFrame(rows).set_index("layer")
    # The one choice, its own luck score, then a fresh choice every year
    choices = {"all": _pick(past), "none": _pick(past.loc[d.index[d.layer == "none"]]), "everything": _pick(past.loc[d.index[d.layer == "all"]])}
    luck = {}
    for name, k in choices.items():
        runs = {c: curves[c].loc["2018-12-31":] for c in curves if c.split("@")[0] == k}
        luck[name] = {"key": k, "luck_pct": score(leads(runs, spy)).luck_pct.median(), "worst": capital * min(growth(e, TEST_START) for e in runs.values()),
                      "starts_beating_spy": sum(growth(e, TEST_START) > growth(spy, TEST_START) for e in runs.values()), "after_tax_beating": int((tax[list(runs)] > bench["after_tax"]).sum())}
    steps, mine, market = [], capital, capital
    for y in range(2015, last.year):
        k = _pick(_judge(curves, spy, CHOOSE_START, f"{y}-12-31"))
        stop = f"{y + 1}-12-31"
        g = np.median([growth(e.loc[:stop], f"{y + 1}-01-01") for c, e in curves.items() if c.split("@")[0] == k])
        s = growth(spy.loc[:stop], f"{y + 1}-01-01")
        mine, market = mine * g, market * s
        steps.append({"year": y + 1, "strategy": d.strategy[k], "extra_rules": d.extra_rules[k], "return_pct": 100 * (g - 1), "spy_return_pct": 100 * (s - 1), "account": mine, "spy_account": market})
    return d.drop(columns="same"), layers, luck, pd.DataFrame(steps).set_index("year"), bench, curves


FAMOUS = {"NVDA": "Nvidia", "AMD": "AMD", "TSLA": "Tesla", "PLTR": "Palantir", "NFLX": "Netflix", "AAPL": "Apple"}


def famous(long):
    """Months each well-known winner was among the 20 strongest, and how many of those a rule would have skipped it."""
    rows = []
    for t, name in FAMOUS.items():
        x = long[long.ticker == t]
        for r in [r for r in RULES if r != "market" and x[r].any()]:
            y = x[x[r]]
            rows.append({"company": name, "months_among_strongest": len(x), "rule": r, "months_skipped": len(y), "first_skipped": y.day.min().date(), "last_skipped": y.day.max().date(), "next_year_avg_pct": y.next_year_pct.mean()})
    return pd.DataFrame(rows)


def section(d, layers, luck, steps, bench, curves, skipped, worst, known, spy, capital):
    """The past-its-peak and warning-sign rules, for RESULTS.md."""
    from .report import money, table
    pct = lambda v: f"{v:.0f}%"
    signed = lambda v: f"{v:+.0f}%"
    x, plain = d.loc[luck["all"]["key"]], d.loc[luck["none"]["key"]]
    both = d.loc[luck["everything"]["key"]]
    mine = [c for c in curves if c.split("@")[0] == luck["all"]["key"]]
    by_2023 = capital * np.median([growth(curves[c].loc[:"2023-12-31"], TEST_START) for c in mine])
    spy_2023 = capital * growth(spy.loc[:"2023-12-31"], TEST_START)
    end = f"{spy.index[-1]:%Y}"
    none = layers.loc["none"]
    helped = [r for r in RULES if layers.choosing_money_change_pct[r] > 0 and layers.test_money_change_pct[r] > 0]
    return ["## Skipping stocks past their peak, and leaving on warning signs", "",
            f"**The full set of rules made things worse.** With everything together, the middle strategy turned {money(capital)} into {money(layers.test_final['all'])} from 2019 to {end}, against {money(none.test_final)} without the rules and {money(bench['test'])} for SPY.", "",
            f"We added seven rules to {int(none.strategies)} recent-winner strategies. The rules and the split were fixed first. We chose on 2011 to 2018 and tested on 2019 to {end}, because free sales data starts around 2011 and that gives two equal halves.", "",
            "### What each rule did", "",
            table(layers, ["Rule added", "Change in money, 2011 to 2018", f"Change in money, 2019 to {end}", f"Strategies it helped, 2019 to {end}", f"Middle result, 2019 to {end}", f"Worst drop, 2019 to {end}"],
                  lambda k, r: [r.rules, "" if k == "none" else signed(r.choosing_money_change_pct), "" if k == "none" else signed(r.test_money_change_pct), "" if k == "none" else f"{r.test_improved} of {r.strategies}", money(r.test_final), pct(r.test_drawdown_pct)]), "",
            f"SPY: {money(bench['choosing'])} for 2011 to 2018 and {money(bench['test'])} since 2019, worst drop {pct(bench['drop_test'])}.", "",
            f"- **Helped in both halves:** {'; '.join(RULES[r].lower() for r in helped) or 'none'}. The gains were small.",
            f"- **The market warning cost the most.** It sold after falls and missed the rebounds. It did work from 2000 to 2010, cutting the middle worst drop from {pct(none.before_2011_drawdown_pct)} to {pct(layers.before_2011_drawdown_pct['market'])}.", "",
            "### Choosing one strategy, then testing it", "",
            f"Out of all {len(d)} versions, the one behind SPY in the fewest three-year stretches of 2011 to 2018 was \"{x.strategy}\" with the rule \"{x.extra_rules.lower()}\".", "",
            table(pd.DataFrame({"a": x, "b": plain, "c": both}).T, ["Choice", "Extra rules", "2011 to 2018", f"2019 to {end}", "After tax", "Three-year stretches behind SPY", "Worst drop"],
                  lambda k, r: [r.strategy, r.extra_rules, money(r.choosing_final), f"**{money(r.test_final)}**", money(r.test_after_tax), pct(r.test_behind_spy_3y_pct), pct(r.test_drawdown_pct)]), "",
            f"SPY: {money(bench['test'])}, {money(bench['after_tax'])} after tax. The first row is the best of everything, the second the best with no extra rules, the third the best with all rules.", "",
            f"- **Much of its lead came late.** At the end of 2023 it had {money(by_2023)} against {money(spy_2023)} for SPY.",
            f"- **A narrow choice.** {int((d.choosing_behind_spy_3y_pct == x.choosing_behind_spy_3y_pct).sum())} versions tied on the rule when choosing, and the tie went to the one with the most money. The tied ones ended the test between {money(d.test_final[d.choosing_behind_spy_3y_pct == x.choosing_behind_spy_3y_pct].min())} and {money(d.test_final[d.choosing_behind_spy_3y_pct == x.choosing_behind_spy_3y_pct].max())}.",
            f"- **Chance of luck** in the test years is {pct(luck['all']['luck_pct'])}, counting this one choice only. The usual bar is 5%.",
            "- **Choosing again every year** is tested in the section above.", "",
            "### Winners the rules skipped", "",
            "Each month we took the 20 strongest S&P 500 stocks of the last 6 months and checked how the skipped ones did over the next year:", "",
            table(skipped, ["Rule", "Skipped", "Average next year, skipped", "Average next year, kept", "Skipped ones that lost over 20%", "Kept ones that lost over 20%"],
                  lambda k, r: [RULES[k], f"{r.skipped:.0f} of {r.of:.0f}", pct(r.skipped_next_year_avg_pct), pct(r.kept_next_year_avg_pct), pct(r.skipped_lost_over_20_pct), pct(r.kept_lost_over_20_pct)]), "",
            table(known.set_index("company"), ["Company", "Rule that skipped it", "Months skipped", "Between", "Average gain over the next year"],
                  lambda k, r: [k, RULES[r.rule], f"{r.months_skipped} of {r.months_among_strongest}", f"{r.first_skipped} and {r.last_skipped}", pct(r.next_year_avg_pct)]), "",
            "### Limits", "",
            "- Sales and profit come from company reports filed with the SEC. They start in 2009, so those rules do nothing before then. A company whose figures we could not read is never skipped.",
            "- News means late-report notices, notices that old accounts cannot be trusted, bankruptcy notices, and the San Francisco Fed's daily news mood. Free headlines about single companies do not go back far enough.",
            "- The rules were new, but we had already seen how the strategies under them did in the later years, so this is not a fully clean test.",
            "- Companies that failed are still missing from the free prices, so the warning rules cannot show how well they avoid a collapse like Enron.", ""]
