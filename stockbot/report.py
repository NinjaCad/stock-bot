"""Run all strategies, judge them, and write the results files."""
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, engine
from .strategies import DOW, STRATEGIES, buy_and_hold

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results"
WORKED, PROFIT, LOST = "Worked", "Made money, lost to buy and hold", "Lost money"


def metrics(r, rate, capital):
    e = r.equity
    full = pd.concat([pd.Series([capital], index=[e.index[0] - pd.Timedelta(days=1)]), e])
    ret = full.pct_change().dropna()
    excess = ret - rate.reindex(ret.index) / 252
    years = (e.index[-1] - e.index[0]).days / 365.25
    done = r.trades[r.trades.status == "closed"]
    return {
        "final": e.iloc[-1], "profit": e.iloc[-1] - capital,
        "return_pct": 100 * (e.iloc[-1] / capital - 1),
        "cagr_pct": 100 * ((e.iloc[-1] / capital) ** (1 / years) - 1),
        "max_drawdown_pct": 100 * (full / full.cummax() - 1).min(),
        "sharpe": excess.mean() / excess.std() * np.sqrt(252),
        "trades": len(r.trades), "orders": r.orders,
        "win_rate_pct": 100 * (done.profit > 0).mean() if len(done) else np.nan,
        "avg_invested_pct": 100 * r.exposure, "costs_paid": r.costs,
    }


def edge_t(equity, bench):
    """t-statistic of the monthly return gap versus the benchmark. Roughly, under 2 could be luck."""
    gap = equity.resample("ME").last().pct_change().sub(bench.resample("ME").last().pct_change()).dropna()
    return gap.mean() / gap.std() * np.sqrt(len(gap)) if gap.std() > 0 else 0.0


def verdict(profit, *benchmarks):
    if profit > max(benchmarks):
        return WORKED
    return PROFIT if profit > 0 else LOST


def simulate(m, strat, start, end, capital, cost):
    sig, close = strat.build(m)
    return engine.run(m, sig.shift(1), close, start, end, capital, cost)


def hold(m, start, end, capital, cost, tickers=(config.MARKET,)):
    return engine.run(m, buy_and_hold(m, tickers)[0].shift(1), None, start, end, capital, cost)


def evaluate(m, start, end, capital, cost, only_early=False):
    rows, runs = [], {}
    for s in STRATEGIES:
        if only_early:
            if not s.early_start:
                continue
            begin, stop = s.early_start, pd.Timestamp(config.HOLDOUT_START) - pd.Timedelta(days=1)
        else:
            begin, stop = start or s.holdout_start, end
        r = simulate(m, s, begin, stop, capital, cost)
        spy = hold(m, begin, stop, capital, cost)
        benches = {"spy_profit": spy.equity.iloc[-1] - capital}
        if s.universe == DOW:
            dow = hold(m, begin, stop, capital, cost, config.DOW_2016)
            benches["dow_profit"] = dow.equity.iloc[-1] - capital
        row = metrics(r, m.rate, capital)
        rows.append({"key": s.key, "strategy": s.name, "start": r.equity.index[0].date(), "end": r.equity.index[-1].date(),
                     "capital": capital, **row, **benches, "edge_t": edge_t(r.equity, spy.equity),
                     "verdict": verdict(row["profit"], *benches.values())})
        runs[s.key] = r
    return pd.DataFrame(rows).set_index("key"), runs


def robustness(m, keys, end, capital, cost, start):
    """Do the winners still win with nearby settings and other start years?"""
    rows = []
    for s in (s for s in STRATEGIES if s.key in keys):
        def beats(begin, **kw):
            sig, close = s.build(m, **kw)
            mine = engine.run(m, sig.shift(1), close, begin, end, capital, cost).equity.iloc[-1]
            marks = [hold(m, begin, end, capital, cost).equity.iloc[-1]]
            if s.universe == DOW:
                marks.append(hold(m, begin, end, capital, cost, config.DOW_2016).equity.iloc[-1])
            return mine > max(marks)
        near = [(kw, beats(start, **kw)) for kw in s.variants]
        first = pd.Timestamp(start).year + 1
        years = [(y, beats(f"{y}-01-01")) for y in range(first, first + 6)]
        rows.append({"key": s.key, "strategy": s.name, "near": near, "years": years})
    return pd.DataFrame(rows).set_index("key") if rows else pd.DataFrame()


def tally(pairs):
    won = [str(k) if not isinstance(k, dict) else " ".join(f"{a}={b}" for a, b in k.items()) for k, ok in pairs if ok]
    return f"{len(won)} of {len(pairs)}" + (f" ({', '.join(won)})" if won else "")


def money(x):
    return f"-${-x:,.0f}" if x < 0 else f"${x:,.0f}"


def table(df, head, cells):
    lines = ["| " + " | ".join(head) + " |", "|" + "|".join(["---"] + ["---:"] * (len(head) - 1)) + "|"]
    return "\n".join(lines + ["| " + " | ".join(cells(k, r)) + " |" for k, r in df.iterrows()])


def main_table(df):
    return table(df, ["Strategy", "Capital in", "Profit", "SPY hold profit", "Final value", "Trades", "Orders", "Win rate", "Per year", "Worst drop", "Sharpe"],
                 lambda k, r: [f"[{r.strategy}](results/trades/{k}.csv)", money(r.capital), f"**{money(r.profit)}**", money(r.spy_profit),
                               money(r.final), f"{r.trades:,}", f"{r.orders:,}", "n/a" if pd.isna(r.win_rate_pct) else f"{r.win_rate_pct:.0f}%",
                               f"{r.cagr_pct:.1f}%", f"{r.max_drawdown_pct:.0f}%", f"{r.sharpe:.2f}"])


def chart(df, spy_profit, span, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, soft, grid = "#191919", "#666666", "#e6e6e6"
    d = df.sort_values("profit")
    fig, ax = plt.subplots(figsize=(10, 0.36 * len(d) + 1.7), facecolor="white")
    worked = d.verdict == WORKED
    ax.barh(d.strategy, d.profit, height=0.62, color=np.where(worked, "#257de0", "#b9bec5"))
    ax.axvline(spy_profit, color=ink, lw=1.5)
    ax.axvline(0, color=soft, lw=0.8)
    top = max(d.profit.max(), spy_profit)
    for y, v in enumerate(d.profit):
        ax.text(max(v, 0) + top * 0.01, y, money(v), va="center", fontsize=9, color=ink,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
    ax.text(spy_profit, len(d) - 0.35, f"Buy and hold SPY {money(spy_profit)}", ha="center", va="bottom", fontsize=9, color=ink)
    ax.set_xlim(min(d.profit.min() * 1.1, 0), top * 1.13)
    ax.set_ylim(-0.6, len(d) - 0.4)
    ax.xaxis.set_major_formatter(lambda v, _: money(v))
    ax.tick_params(colors=soft, length=0, labelsize=9)
    ax.tick_params(axis="y", labelcolor=ink)
    ax.grid(axis="x", color=grid, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)
    n = int(worked.sum())
    fig.suptitle(f"{n} of {len(d)} strategies beat simply holding the S&P 500 (blue = beat it)",
                 x=0.01, ha="left", fontsize=13, color=ink, weight="bold")
    ax.set_xlabel(f"Profit on {money(d.capital.iloc[0])}, {span}, after trading costs, before tax", color=soft, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def build(m, capital=config.CAPITAL, cost=config.COST_BPS, start=None, end=None):
    now, runs = evaluate(m, start, end, capital, cost)
    early, _ = evaluate(m, None, None, capital, cost, only_early=True)
    begin = start or config.HOLDOUT_START
    spy = metrics(hold(m, begin, end, capital, cost), m.rate, capital)
    dow = metrics(hold(m, begin, end, capital, cost, config.DOW_2016), m.rate, capital)
    sso = hold(m, begin, end, capital, cost, ("SSO",)).equity.iloc[-1] - capital
    solid = robustness(m, set(now.index[now.verdict == WORKED]), end, capital, cost, begin)
    levels = [0, 2, 5, 10, 20]
    by_cost = pd.DataFrame({c: evaluate(m, start, end, capital, c)[0].profit for c in levels})
    spy_cost = {c: hold(m, begin, end, capital, c).equity.iloc[-1] - capital for c in levels}

    (OUT / "trades").mkdir(parents=True, exist_ok=True)
    now["early_verdict"] = early.verdict
    now.round(2).to_csv(OUT / "summary.csv")
    early.round(2).to_csv(OUT / "earlier_period.csv")
    pd.DataFrame({k: r.equity for k, r in runs.items()}).round(2).to_csv(OUT / "daily_account_values.csv")
    for k, r in runs.items():
        t = r.trades.copy()
        t["entry_date"], t["exit_date"] = pd.to_datetime(t.entry_date).dt.date, pd.to_datetime(t.exit_date).dt.date
        t.round(4).to_csv(OUT / "trades" / f"{k}.csv", index=False)
    span = f"{now.start.min()} to {now.end.max()}"
    chart(now, spy["profit"], span, OUT / "profit.png")

    now = now.sort_values("profit", ascending=False)
    groups = {v: now[now.verdict == v] for v in (WORKED, PROFIT, LOST)}
    safer = now[(now.sharpe > spy["sharpe"]) & (now.verdict != WORKED)]
    both = [r.strategy for k, r in groups[WORKED].iterrows() if r.early_verdict == WORKED]
    info = {s.key: s for s in STRATEGIES}

    md = [f"# Results: {span}", "",
          f"**{len(groups[WORKED])} of {len(now)} strategies beat buying and holding SPY.** "
          f"Holding SPY turned {money(capital)} into {money(spy['final'])}, a profit of {money(spy['profit'])} from one trade "
          f"({spy['cagr_pct']:.1f}% a year, worst drop {spy['max_drawdown_pct']:.0f}%, Sharpe {spy['sharpe']:.2f}).", "",
          "![Profit by strategy](results/profit.png)", "",
          '**"Worked" means:** more final profit than buying and holding SPY over the same dates, after trading costs. '
          f"Dow stock strategies must also beat holding all 30 stocks equally ({money(dow['profit'])} profit). "
          "The dates come after each rule was published, and no rule was tuned on this data.", ""]
    for v, title in ((WORKED, "Worked: beat buy and hold"), (PROFIT, "Didn't work: made money, but less than buy and hold"), (LOST, "Didn't work: lost money")):
        md += [f"## {title}", "", main_table(groups[v]) if len(groups[v]) else "None.", ""]
    md += ["A trade is one position from first buy to full sale. Orders count every buy and sell, including rebalancing. Positions still open on the last day are counted at that day's price. "
           "Click a strategy for its full trade list. Sharpe is return per unit of risk (higher is better).", "",
           "## Could the winners be luck?", "",
           table(groups[WORKED], ["Strategy", "Edge t-stat", "Earlier period", "Average invested"],
                 lambda k, r: [r.strategy, f"{r.edge_t:.1f}", r.early_verdict if isinstance(r.early_verdict, str) else "not tested",
                               f"{r.avg_invested_pct:.0f}%"]) if len(groups[WORKED]) else "No winners to check.", "",
           f"A t-stat under about 2 means the monthly edge over SPY could easily be chance, and with {len(now)} strategies tested, "
           "some should come out ahead by accident. "
           f"Beat SPY in both periods: {', '.join(both) if both else 'none'}.", "",
           "Do they still beat buy and hold with slightly different settings, or from a different start year?", "",
           table(solid, ["Strategy", "Nearby settings that also won", "Later start years that also won"],
                 lambda k, r: [r.strategy, tally(r.near), tally(r.years)]).replace("---:", "---") if len(solid) else "", "",
           f"Two of these rules can borrow or use a 2x fund, so extra risk explains part of any win. Simply holding the 2x fund SSO made {money(sso)}.", "",
           "## Smoother ride than SPY, but less profit", "",
           (table(safer, ["Strategy", "Sharpe", "Worst drop", "Profit"],
                  lambda k, r: [r.strategy, f"{r.sharpe:.2f}", f"{r.max_drawdown_pct:.0f}%", money(r.profit)])
            if len(safer) else "None had a better Sharpe ratio than SPY."), "",
           "## Earlier period (up to the end of 2016)", "",
           "Weaker evidence, because many of these rules were published using some of these years. "
           "Start dates differ because some funds are newer. Dow stock rules are left out: the end-2016 list would be hindsight.", "",
           table(early.sort_values("profit", ascending=False), ["Strategy", "From", "Profit", "SPY hold profit", "Trades", "Worst drop", "Verdict"],
                 lambda k, r: [r.strategy, str(r.start), money(r.profit), money(r.spy_profit), f"{r.trades:,}", f"{r.max_drawdown_pct:.0f}%", r.verdict]), "",
           "## Profit at different trading costs", "",
           "Cost is per side, in basis points (5 = 0.05%).", "",
           table(pd.concat([pd.DataFrame(spy_cost, index=["SPY"]), by_cost.loc[now.index]]), ["Strategy", *[f"{c} bps" for c in levels]],
                 lambda k, r: ["*Buy and hold SPY*" if k == "SPY" else info[k].name, *[money(r[c]) for c in levels]]), "",
           "## The rules", "",
           table(now, ["Strategy", "Rule", "Traded", "Source"],
                 lambda k, r: [r.strategy, info[k].rule, info[k].universe,
                               f"[link]({info[k].source})" if info[k].source.startswith("http") else info[k].source]).replace("---:", "---"), "",
           "## Assumptions and weak spots", "",
           f"- {money(capital)} starting cash, no deposits, fractional shares, profits reinvested.",
           f"- {cost:g} basis points per side for spread and slippage, no commission. Taxes are ignored, which flatters frequent traders.",
           "- Signals use the closing price and trade at the next open. Calendar rules trade at the close.",
           f"- Idle cash earns the 3-month T-bill rate. Borrowing costs T-bills plus {config.BORROW_SPREAD:.0%}.",
           "- Prices are Yahoo Finance daily bars, adjusted for dividends and splits. They have not been checked against a second source.",
           "- Dow strategies use the 30 members at the end of 2016, so later winners are not hand-picked. The list is not updated after that.",
           "- One ten-year window dominated by a rising US market favours whatever stays invested. It says little about a long bear market.",
           "- Past results do not predict future ones. This is research, not financial advice.", ""]
    (ROOT / "RESULTS.md").write_text("\n".join(md))
    print(now[["strategy", "profit", "trades", "win_rate_pct", "max_drawdown_pct", "sharpe", "edge_t", "early_verdict", "verdict"]].round(2).to_string(index=False))
    print(f"\nBuy and hold SPY: {money(spy['profit'])} profit. Wrote RESULTS.md and results/.")
