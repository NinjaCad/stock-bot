"""Published timing rules applied to one stock at a time, compared with simply holding that same stock.

The rules are the ones already tested on SPY, unchanged. Nothing is tuned to a stock.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from . import config, engine, strategies, taxes
from .data import Market, fetch

# The same 68 as the dashboard's History page. Chosen because people know them today, so failed companies are missing.
STOCKS = """AAPL ABBV ADBE AIG AMD AMZN AVGO AXP BA BAC BB BRK-B C CAT COST CRM CSCO CVS CVX DD DIS F FDX GE GM GOOGL GS HD IBM INTC JNJ JPM KO KSS
LLY LOW M MCD META MMM MRK MSFT NFLX NKE NVDA ORCL PEP PFE PG PLTR PTON PYPL RTX SBUX SNAP T TGT TRV TSLA UBER UNH UPS V VZ WFC WMT XOM XRX""".split()
# Every rule from the main test that needs only the price of the thing it trades.
RULES = ["sma200", "golden_cross", "faber_10m", "tsmom_12m", "macd", "rsi2", "double7", "ibs", "bollinger",
         "turn_of_month", "halloween", "overnight", "vol_managed", "three_down"]
WARM_UP = 300        # trading days of history before a test may start
SHORTEST = 500       # trading days an earlier-period test must cover


def stock_market(d, tbill, calendar):
    """A market where the stock sits in the slot the rules normally use for SPY."""
    return Market({config.MARKET: d}, tbill, calendar[(calendar >= d.index[0]) & (calendar <= d.index[-1])])


def test_stock(ticker, d, tbill, base, capital, cost, end=None):
    from .report import edge_t, hold
    m = stock_market(d, tbill, base.dates)
    info = {s.key: s for s in strategies.STRATEGIES}
    ready = m.dates[min(WARM_UP, len(m.dates) - 1)]
    windows = {"": (max(pd.Timestamp(config.HOLDOUT_START), ready), end), "early_": (max(pd.Timestamp(config.EARLY_START), ready), "2016-12-31")}
    windows = {w: (a, b) for w, (a, b) in windows.items() if m.dates.searchsorted(pd.Timestamp(b or m.dates[-1])) - m.dates.searchsorted(a) >= SHORTEST}
    keep = {}
    for w, (a, b) in windows.items():
        s, c = strategies.buy_and_hold(m)
        keep[w] = engine.run(m, s.shift(1), c, a, b, capital, cost), hold(base, a, b, capital, cost).equity
    drop = lambda e: 100 * (e / e.cummax() - 1).min()
    after = lambda r: capital * taxes.from_trades(r, m, capital)[0] - capital
    kept_after = after(keep[""][0])
    rows, gaps = [], {}
    for rule in RULES:
        sig, close = info[rule].build(m)
        row = {"ticker": ticker, "rule": rule, "strategy": info[rule].name, "capital": capital}
        for w, (a, b) in windows.items():
            r = engine.run(m, sig.shift(1), close, a, b, capital, cost)
            same, spy = keep[w]
            row |= {f"{w}start": r.equity.index[0].date(), f"{w}end": r.equity.index[-1].date(), f"{w}profit": r.equity.iloc[-1] - capital,
                    f"{w}hold_profit": same.equity.iloc[-1] - capital, f"{w}spy_profit": spy.iloc[-1] - capital,
                    f"{w}max_drawdown_pct": drop(r.equity), f"{w}hold_max_drawdown_pct": drop(same.equity)}
            row[f"{w}beat_hold"] = row[f"{w}profit"] > row[f"{w}hold_profit"]
            if not w:
                row |= {"trades": len(r.trades), "edge_t": edge_t(r.equity, same.equity), "after_tax_profit": after(r), "hold_after_tax_profit": kept_after}
                monthly = lambda e: e.resample("ME").last().pct_change()
                gaps[f"{ticker}:{rule}"] = monthly(r.equity) - monthly(same.equity)
        rows.append(row)
    return rows, gaps


def evaluate(base, capital=config.CAPITAL, cost=config.COST_BPS, end=None, refresh=False, others=None):
    """`others` holds the monthly leads of every other test, so the luck score counts them all."""
    from .luck import score
    with ThreadPoolExecutor(4) as pool:
        prices = dict(zip(STOCKS, pool.map(lambda t: fetch(t, refresh), STOCKS)))
    tbill = fetch(config.TBILL)
    rows, gaps = [], {}
    for t, d in prices.items():
        r, g = test_stock(t, d, tbill, base, capital, cost, end)
        rows += r
        gaps |= g
    d, gaps = pd.DataFrame(rows), pd.DataFrame(gaps).dropna(how="all")
    every = gaps if others is None else pd.concat([gaps, others], axis=1, sort=True)
    joint = score(every)
    odds = joint.loc[gaps.columns]
    d["luck_pct"], d["luck_all_tests_pct"], d["tests_counted"] = odds.luck_pct.to_numpy(), odds.luck_all_tests_pct.to_numpy(), odds.tests_counted.to_numpy()

    # One score per rule: its average lead across all the stocks each month
    average = pd.DataFrame({r: gaps[[c for c in gaps if c.endswith(":" + r)]].mean(axis=1) for r in RULES})
    rule_odds = score(average)
    out = []
    for rule in RULES:
        x = d[d.rule == rule]
        e = x[x.early_profit.notna()]
        both = x[x.early_profit.notna() & x.beat_hold]
        out.append({"rule": rule, "strategy": x.strategy.iloc[0], "stocks": len(x), "beat_hold": int(x.beat_hold.sum()),
                    "beat_hold_after_tax": int((x.after_tax_profit > x.hold_after_tax_profit).sum()), "beat_spy": int((x.profit > x.spy_profit).sum()),
                    "smaller_drop": int((x.max_drawdown_pct > x.hold_max_drawdown_pct).sum()), "median_profit": x.profit.median(),
                    "median_hold_profit": x.hold_profit.median(), "median_gap": (x.profit - x.hold_profit).median(), "median_trades": x.trades.median(),
                    "early_stocks": len(e), "early_beat_hold": int((e.early_beat_hold == True).sum()),  # noqa: E712
                    "winners_with_early": len(both), "winners_that_also_won_early": int((both.early_beat_hold == True).sum()),  # noqa: E712
                    "edge_t": rule_odds.edge_t[rule], "luck_pct": rule_odds.luck_pct[rule], "luck_all_rules_pct": rule_odds.luck_all_tests_pct[rule]})
    return d, pd.DataFrame(out).set_index("rule"), joint.drop(index=gaps.columns), every


def section(d, rules, joint, names, capital):
    """The single-stock part of RESULTS.md."""
    from .report import money, table
    n, stocks = len(d), d.ticker.nunique()
    one = d.drop_duplicates("ticker")
    ahead = one.hold_profit > one.spy_profit
    lag, lead = d[d.ticker.isin(one.ticker[~ahead])], d[d.ticker.isin(one.ticker[ahead])]
    share = lambda x: f"{x.beat_hold.sum():,} of {len(x):,} ({100 * x.beat_hold.mean():.0f}%)"
    r = rules.sort_values("beat_hold", ascending=False)
    early = d[d.early_profit.notna()]
    won = early[early.beat_hold]
    again = (won.early_beat_hold == True).mean()  # noqa: E712
    usual = (early.early_beat_hold == True).mean()  # noqa: E712
    best = d.loc[d.luck_all_tests_pct.idxmin()]
    out = ["## Trading one stock at a time", "",
           f"**The rules beat simply holding the same stock in {share(d)} tests.** We ran {len(rules)} published timing rules on each of {stocks} well-known stocks, since 2017 or about 14 months after the stock listed.", "",
           table(r, ["Rule", "Beat holding the stock", "After tax", "Beat SPY", "Smaller worst drop", "Typical profit", "Typical profit from holding", "Beat holding before 2017"],
                 lambda k, x: [x.strategy, f"**{x.beat_hold} of {x.stocks}**", f"{x.beat_hold_after_tax} of {x.stocks}", f"{x.beat_spy} of {x.stocks}", f"{x.smaller_drop} of {x.stocks}",
                               money(x.median_profit), money(x.median_hold_profit), f"{x.early_beat_hold} of {x.early_stocks}"]), "",
           f"Typical means the middle stock of the {stocks}, on {money(capital)}. Volatility managed can borrow up to half the account again, so its wins come partly from extra risk.", "",
           "### Is a win on one stock worth trusting?", "",
           f"- **Wins mostly did not repeat.** Of the {len(won)} winning pairs that could also be tested before 2017, {100 * again:.0f}% had won back then too. Across all pairs, winners or not, the figure was {100 * usual:.0f}%.",
           f"- **None passes a luck test.** The strongest case, {best.strategy} on {best.ticker}, still has a {best.luck_all_tests_pct:.0f}% chance of being luck after counting all {best.tests_counted:,} tests in this project. The usual bar is 5%."
           if best.luck_all_tests_pct >= 5 else f"- **{int((d.luck_all_tests_pct < 5).sum())} pass a luck test** at the usual 5% bar, after counting all {best.tests_counted:,} tests in this project.",
           f"- Averaged over all the stocks, {'no rule had a lead over holding that passes the same bar' if rules.luck_all_rules_pct.min() >= 5 else 'some rules had a lead that passes the same bar'}. "
           f"The best was {rules.strategy[rules.luck_all_rules_pct.idxmin()]}, with a {rules.luck_all_rules_pct.min():.0f}% chance of luck.",
           f"- Counting these extra tests also raises the luck score of the best result in the main tests, {names[joint.luck_all_tests_pct.idxmin()]}, to {joint.luck_all_tests_pct.min():.0f}%.", "",
           "### How the choice of stocks tilts this", "",
           f"The {stocks} stocks were picked because people know them today, so companies that went bust are missing. That makes holding look better than it would have been for stocks picked back then. "
           f"Holding beat SPY for {int(ahead.sum())} of the {stocks}. The rules beat holding in {share(lag)} tests on stocks that trailed SPY, and in {share(lead)} on stocks that beat it. "
           "Rules that step aside help most on stocks that did badly, but you only know which those are afterwards.", "",
           "Every pair is in `results/single_stocks.csv`.", ""]
    return out
