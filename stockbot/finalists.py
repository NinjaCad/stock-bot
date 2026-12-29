"""A short list, fixed before any result was seen, held up against four tests set in advance.

1. The yearly pick, exactly as tested before.
2. A blend: the money split evenly over all 36 recent-winner strategies and their five start days, traded once a month.
3. Real momentum funds, whose track records include companies that later failed.
"""
import numpy as np
import pandas as pd

from . import academic, config, engine, fast_switch, taxes, warning_signs as signs, yearly_choice
from .data import Market, fetch
from .steady import drop, growth

FUNDS = {"MTUM": "iShares MSCI USA Momentum Factor", "SPMO": "Invesco S&P 500 Momentum", "PDP": "Invesco Dorsey Wright Momentum"}
BEGIN, HIGH_COST = "2016-01-04", 20
TESTS = {"after_tax": "Beats SPY after tax", "stretches": "Beats SPY in most five-year stretches", "years": "Still ahead without its two best years", "luck": "Under 5% chance of luck, counting everything tried"}


def blend(book):
    """Average intended holdings of every plain strategy and start day, reset on the last trading day of each month."""
    from .strategies import month_ends
    total, parts = None, 0
    for n in signs.SIZES:
        for look in signs.LOOKS:
            for switch in signs.SWITCHES:
                for k in range(fast_switch.STARTS):
                    w = book.weights(signs.key(n, look, switch, "none"), k).ffill().fillna(0.0)
                    total = w if total is None else total.add(w, fill_value=0.0)
                    parts += 1
    out = total / parts
    out[~np.asarray(month_ends(book.m.dates))] = np.nan
    return out


def fund_market(base, ticker, refresh=False):
    d = fetch(ticker, refresh)
    days = base.dates[base.dates >= d.index[0]]
    m = Market({ticker: d}, fetch(config.TBILL), days)
    return m


def judge(e, spy):
    """How one account did against SPY over the same days."""
    a, b = fast_switch.stretches(e, 5), fast_switch.stretches(spy, 5)
    y, s = (yearly_choice.yearly(x, config.CAPITAL) for x in (e, spy))
    best = y.sub(s).sort_values(ascending=False).index[:2]
    return {"stretches": len(a), "stretches_beating_spy_pct": 100 * (a > b).mean() if len(a) else np.nan, "years": len(y), "years_beating_spy": int((y > s).sum()),
            "best_years": " and ".join(map(str, sorted(best))), "without_best": (1 + y.drop(best)).prod(), "spy_without_best": (1 + s.drop(best)).prod(), "drop": drop(e)}


def long_record(refresh=False):
    """Momentum since 1927 from a library that keeps failed companies. After trading costs, before tax."""
    data = academic.load(refresh)
    market = data["Whole US market"][0]
    rows = []
    for name in ("Momentum, top 10%", "Momentum, large stocks only"):
        r, traded = data[name]
        net = (r - traded * config.COST_BPS / 1e4).dropna()
        for a, b in (("1927", "1999"), ("2000", "2015"), ("2016", None), ("1927", None)):
            x = net.loc[a:b]
            y = market.reindex(x.index)
            five = lambda v: ((1 + v).cumprod() / (1 + v).cumprod().shift(60).fillna(1)).iloc[59:]
            gap = x - y
            rows.append({"portfolio": name, "from": x.index[0].year, "to": x.index[-1].year, "yearly_pct": 100 * ((1 + x).prod() ** (12 / len(x)) - 1), "market_yearly_pct": 100 * ((1 + y).prod() ** (12 / len(y)) - 1),
                         "five_year_beating_pct": 100 * (five(x) > five(y)).mean(), "edge_t": gap.mean() / gap.std() * np.sqrt(len(gap)),
                         "worst_drop_pct": 100 * ((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min()})
    return pd.DataFrame(rows)


def evaluate(m, base, flag, kept, capital=config.CAPITAL, cost=config.COST_BPS, end=None, others=None, refresh=False):
    """`kept` comes from the yearly choice; `others` holds the monthly leads of everything tried before."""
    from .luck import leads, score
    from .report import hold
    spy = hold(base, BEGIN, end, capital, cost)
    stop = spy.equity.index[-1]
    book = yearly_choice.Book(m, flag)
    mix = blend(book).shift(1)
    plan_runs = kept[yearly_choice.MAIN][1]
    plan = kept[yearly_choice.MAIN][3]
    whole = engine.run(m, mix, None, signs.FIRST, end, capital, cost)
    items = {"yearly": ("Yearly pick", plan, m, plan_runs), "blend": ("Blend of all 36", engine.run(m, mix, None, BEGIN, end, capital, cost), m, None)}
    own, own_rows = {}, []
    for t, name in FUNDS.items():
        f = fund_market(base, t, refresh)
        signal = pd.DataFrame({t: [1.0] + [np.nan] * (len(f.dates) - 1)}, f.dates)
        items[t] = (f"{t} fund", engine.run(f, signal, None, BEGIN, stop, capital, cost), f, None)
        first = str(f.dates[1].date())
        a, b = engine.run(f, signal, None, first, stop, capital, cost), hold(base, first, stop, capital, cost)
        own_rows.append({"name": f"{t} fund", "since": first, "final": a.equity.iloc[-1], "spy": b.equity.iloc[-1], "after_tax": capital * taxes.from_trades(a, f, capital)[0],
                         "after_tax_spy": capital * taxes.from_trades(b, base, capital)[0], **judge(a.equity * config.CAPITAL / capital, b.equity * config.CAPITAL / capital)})
    whole_spy = hold(base, signs.FIRST, end, capital, cost)
    own_rows.append({"name": "Blend of all 36", "since": signs.FIRST, "final": whole.equity.iloc[-1], "spy": whole_spy.equity.iloc[-1], "after_tax": capital * taxes.from_trades(whole, m, capital)[0],
                     "after_tax_spy": capital * taxes.from_trades(whole_spy, base, capital)[0], **judge(whole.equity * config.CAPITAL / capital, whole_spy.equity * config.CAPITAL / capital)})
    curves = {k: x[1].equity for k, x in items.items()}
    mine = leads(curves, spy.equity)
    alone = score(mine)
    joint = score(mine if others is None else pd.concat([mine, others], axis=1, sort=True)).loc[mine.columns]
    # Versions of the same idea have an "@" and a start day in their name; the rest are unrelated earlier tests
    family = joint if others is None else score(pd.concat([mine, others[[c for c in others if "@" in str(c)]]], axis=1, sort=True)).loc[mine.columns]
    spy_tax = capital * taxes.from_trades(spy, base, capital)[0]
    rows = []
    for k, (name, r, where, starts) in items.items():
        tax = [capital * taxes.from_trades(x, where, capital)[0] for x in (starts or [r])]
        final = [x.equity.iloc[-1] for x in (starts or [r])]
        dear = engine.run(m, mix, None, BEGIN, end, capital, HIGH_COST).equity.iloc[-1] if k == "blend" else np.nan
        j = judge(r.equity * config.CAPITAL / capital, spy.equity * config.CAPITAL / capital)
        row = {"key": k, "name": name, "capital": capital, "final": np.median(final), "worst_start": min(final), "best_start": max(final), "spy": spy.equity.iloc[-1], "after_tax": np.median(tax), "after_tax_spy": spy_tax, "high_cost_final": dear,
               "end_2023": capital * growth(r.equity.loc[:"2023-12-31"]) * config.CAPITAL / capital, "spy_end_2023": spy.equity.loc[:"2023-12-31"].iloc[-1], **j, "drop": np.median([drop(x.equity) for x in (starts or [r])]), "spy_drop": drop(spy.equity),
               "orders_a_year": r.orders / (len(r.equity) / 252), "luck_pct": alone.luck_pct[k], "luck_same_idea_pct": family.luck_all_tests_pct[k], "same_idea_counted": int(family.tests_counted.iloc[0]), "luck_all_tests_pct": joint.luck_all_tests_pct[k], "tests_counted": int(joint.tests_counted.iloc[0])}
        row["without_best"], row["spy_without_best"] = capital * j["without_best"], capital * j["spy_without_best"]
        row |= {"pass_after_tax": row["after_tax"] > spy_tax, "pass_stretches": j["stretches_beating_spy_pct"] > 50, "pass_years": j["without_best"] > j["spy_without_best"], "pass_luck": row["luck_all_tests_pct"] < 5}
        rows.append(row)
    d = pd.DataFrame(rows).set_index("key")
    d["tests_passed"] = d[[f"pass_{t}" for t in TESTS]].sum(axis=1)
    held = (mix.ffill().loc[BEGIN:] > 0).sum(axis=1)
    by_year = pd.DataFrame({n: 100 * yearly_choice.yearly(x[1].equity, capital) for n, x in ((v[0], v) for v in items.values())}).assign(SPY=100 * yearly_choice.yearly(spy.equity, capital)).rename_axis("year")
    return d, by_year, pd.DataFrame(own_rows).set_index("name"), long_record(refresh), {"blend_stocks": int(held.median())}


def _all(long, name):
    return long[(long.portfolio == name) & (long["from"] == 1927)].sort_values("to").iloc[-1]


def section(d, by_year, own, long, facts, capital):
    """The short list, for RESULTS.md."""
    from .report import money, table
    pct = lambda v: "under 1%" if 0 < v < 1 else "over 99%" if 99 < v <= 100 else f"{v:.0f}%"
    mark = lambda ok: "Yes" if ok else "**No**"
    x, real, mix = d.iloc[0], d.loc["SPMO"], d.loc["blend"]
    full = int((d.tests_passed == len(TESTS)).sum())
    l = long.set_index(["portfolio", "from"]).sort_index()
    top, big = "Momentum, top 10%", "Momentum, large stocks only"
    count = "None of them passes" if not full else f"{full} of {len(d)} pass"
    return ["## The short list", "",
            f"**{count} all four tests.** We fixed five candidates and the tests before looking at any result: a strategy has to beat SPY after tax, beat it in most five-year stretches, stay ahead without its two best years, and have under a 5% chance of luck counting everything we have tried.", "",
            table(d, [f"{money(capital)} from 2016 to {by_year.index[-1]}", "Before tax", "After tax", "End of 2023", "Without its two best years", "SPY without those years", "Worst drop"],
                  lambda k, r: [r["name"], money(r.final), f"**{money(r.after_tax)}**", money(r.end_2023), f"{money(r.without_best)} ({r.best_years})", money(r.spy_without_best), pct(r["drop"])]), "",
            f"SPY: {money(x.spy)}, {money(x.after_tax_spy)} after tax, {money(x.spy_end_2023)} at the end of 2023, worst drop {pct(x.spy_drop)}.", "",
            table(d, ["Candidate", *TESTS.values(), "Luck: this one alone", "Luck: every version of this idea", "Luck: everything tried"],
                  lambda k, r: [r["name"], mark(r.pass_after_tax), f"{mark(r.pass_stretches)}, {pct(r.stretches_beating_spy_pct)}", mark(r.pass_years), mark(r.pass_luck), pct(r.luck_pct), pct(r.luck_same_idea_pct), pct(r.luck_all_tests_pct)]), "",
            f"Everything tried is {int(x.tests_counted):,} tests, including timing rules on single stocks that have little to do with these. Counting only the {int(x.same_idea_counted):,} versions of buying recent winners is kinder, and none pass that way either.", "",
            table(by_year, ["Year", *by_year.columns], lambda k, r: [str(k), *(pct(v) for v in r)]), "",
            f"- **The blend** holds about {facts['blend_stocks']} stocks and places about {mix.orders_a_year:.0f} orders a year. At {HIGH_COST / 100:.2f}% a trade instead of 0.05% it ends with {money(mix.high_cost_final)}.",
            f"- **The yearly pick** ended between {money(x.worst_start)} and {money(x.best_start)} depending on its start day. Its strategy list was made after seeing these years, and so was the blend's.",
            f"- **Real funds** cannot benefit from hindsight in our rules or from missing companies. But we could only choose from funds that are still open, and one of three doing well is not proof. Chance of luck for SPMO alone is {pct(real.luck_pct)}.", "",
            "### Full records", "",
            table(own, ["Candidate", "Since", "Grew to", "SPY", "After tax", "SPY after tax", "Five-year stretches that beat SPY", "Worst drop"],
                  lambda k, r: [k, r.since, money(r.final), money(r.spy), money(r.after_tax), money(r.after_tax_spy), pct(r.stretches_beating_spy_pct), pct(r["drop"])]), "",
            "The blend's record before 2016 is flattered by failed companies missing from free prices.", "",
            "### Does buying recent winners work at all?", "",
            "Kenneth French's library goes back to 1927 and keeps companies that failed. After trading costs, before tax:", "",
            table(long.assign(k=long.portfolio + "|" + long["from"].astype(str) + " to " + long["to"].astype(str)).set_index("k"), ["Stocks held", "Years", "Yearly return", "Whole market", "Five-year stretches ahead", "Worst drop"],
                  lambda k, r: [*k.split("|"), f"{r.yearly_pct:.1f}%", f"{r.market_yearly_pct:.1f}%", pct(r.five_year_beating_pct), pct(r.worst_drop_pct)]), "",
            f"The idea has a long record: the strongest 10% of stocks returned {_all(long, top).yearly_pct:.1f}% a year against {_all(long, top).market_yearly_pct:.1f}%. "
            f"Most of that came before 2000. Since 2016 the large-stock version returned {l.loc[(big, 2016)].yearly_pct:.1f}% against {l.loc[(big, 2016)].market_yearly_pct:.1f}%.", ""]
