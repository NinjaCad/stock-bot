"""Run all strategies, judge them, and write the results files."""
from pathlib import Path

import numpy as np
import pandas as pd

from . import academic, borrow, combos, config, derivatives, company, engine, fast_switch, finalists, last_winner, luck as chance, single_stocks, split_test, steady, taxes, warning_signs, yearly_choice
from .strategies import STRATEGIES, buy_and_hold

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


def signals(m, build, cache={}, **kw):
    """Signals do not depend on costs or dates, so work each one out once."""
    key = (id(m), build, tuple(sorted(kw.items())))
    if key not in cache:
        sig, close = build(m, **kw)
        cache[key] = sig.shift(1), close
    return cache[key]


def play(m, build, start, end, capital, cost, **kw):
    sig, close = signals(m, build, **kw)
    return engine.run(m, sig, close, start, end, capital, cost)


def hold(m, start, end, capital, cost):
    return play(m, buy_and_hold, start, end, capital, cost)


def rivals(m, s, begin, stop, capital, cost):
    out = {"spy_profit": hold(m, begin, stop, capital, cost)}
    if s.rival:
        out["same_stocks_profit"] = play(m, s.rival, begin, stop, capital, cost)
    return out


def evaluate(markets, start, end, capital, cost, only_early=False):
    rows, runs = [], {}
    for s in STRATEGIES:
        m = markets[s.market]
        if only_early:
            if not s.early_start:
                continue
            begin, stop = s.early_start, pd.Timestamp(config.HOLDOUT_START) - pd.Timedelta(days=1)
        else:
            begin, stop = max(start or s.holdout_start, s.holdout_start), end
        r = play(m, s.build, begin, stop, capital, cost)
        against = rivals(m, s, begin, stop, capital, cost)
        benches = {k: v.equity.iloc[-1] - capital for k, v in against.items()}
        row = metrics(r, m.rate, capital)
        spy = metrics(against["spy_profit"], m.rate, capital)
        rows.append({"key": s.key, "strategy": s.name, "news": s.news, "start": r.equity.index[0].date(),
                     "end": r.equity.index[-1].date(), "capital": capital, **row, **benches,
                     "vs_spy": row["profit"] - benches["spy_profit"], "spy_sharpe": spy["sharpe"],
                     "edge_t": edge_t(r.equity, against["spy_profit"].equity),
                     "verdict": verdict(row["profit"], *benches.values())})
        runs[s.key] = r
    return pd.DataFrame(rows).set_index("key"), runs


def robustness(markets, keys, end, capital, cost, start):
    """Do the winners still win with nearby settings and other start years?"""
    rows = []
    for s in (s for s in STRATEGIES if s.key in keys):
        m = markets[s.market]

        def beats(begin, **kw):
            mine = play(m, s.build, begin, end, capital, cost, **kw).equity.iloc[-1]
            return mine > max(v.equity.iloc[-1] for v in rivals(m, s, begin, end, capital, cost).values())
        begin = max(start, s.holdout_start)
        first = pd.Timestamp(begin).year + 1
        rows.append({"key": s.key, "strategy": s.name, "near": [(kw, beats(begin, **kw)) for kw in s.variants],
                     "years": [(y, beats(f"{y}-01-01")) for y in range(first, 2024)]})
    return pd.DataFrame(rows).set_index("key") if rows else pd.DataFrame()


def tally(pairs):
    if not pairs:
        return "none tried"
    won = [str(k) if not isinstance(k, dict) else " ".join(f"{a}={b}" for a, b in k.items()) for k, ok in pairs if ok]
    return f"{len(won)} of {len(pairs)}" + (f" ({', '.join(won)})" if won else "")


def money(x):
    return f"-${-x:,.0f}" if x < 0 else f"${x:,.0f}"


def table(df, head, cells):
    lines = ["| " + " | ".join(head) + " |", "|" + "|".join(["---"] + ["---:"] * (len(head) - 1)) + "|"]
    return "\n".join(lines + ["| " + " | ".join(cells(k, r)) + " |" for k, r in df.iterrows()])


def main_table(df):
    return table(df, ["Strategy", "From", "Capital in", "Profit", "SPY hold profit", "Final value", "Trades", "Win rate", "Per year", "Worst drop", "Sharpe"],
                 lambda k, r: [f"[{r.strategy}](results/trades/{k}.csv)", str(r.start.year), money(r.capital), f"**{money(r.profit)}**", money(r.spy_profit),
                               money(r.final), f"{r.trades:,}", "n/a" if pd.isna(r.win_rate_pct) else f"{r.win_rate_pct:.0f}%",
                               f"{r.cagr_pct:.1f}%", f"{r.max_drawdown_pct:.0f}%", f"{r.sharpe:.2f}"])


def chart(df, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, soft, grid = "#191919", "#666666", "#e6e6e6"
    d = df.sort_values("vs_spy")
    fig, ax = plt.subplots(figsize=(10, 0.3 * len(d) + 1.8), facecolor="white")
    won = d.verdict == WORKED
    names = d.strategy + np.where(d.news, " (news)", "")
    ax.barh(names, d.vs_spy, height=0.62, color=np.where(won, "#257de0", "#b9bec5"))
    ax.axvline(0, color=ink, lw=1.2)
    span = d.vs_spy.max() - min(d.vs_spy.min(), 0)
    for y, v in enumerate(d.vs_spy):
        ax.text(v + (span * 0.008 if v >= 0 else -span * 0.008), y, ("+" if v > 0 else "") + money(v),
                va="center", ha="left" if v >= 0 else "right", fontsize=8.5, color=ink)
    ax.set_xlim(min(d.vs_spy.min(), 0) - span * 0.1, max(d.vs_spy.max(), 0) + span * 0.1)
    ax.set_ylim(-0.6, len(d) - 0.4)
    ax.xaxis.set_major_formatter(lambda v, _: money(v))
    ax.tick_params(colors=soft, length=0, labelsize=9)
    ax.tick_params(axis="y", labelcolor=ink)
    ax.grid(axis="x", color=grid, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)
    fig.suptitle(f"{int(won.sum())} of {len(d)} strategies beat buy and hold (blue)", x=0.01, ha="left", fontsize=13, color=ink, weight="bold")
    ax.set_xlabel(f"Extra profit versus holding SPY over the same dates, on {money(d.capital.iloc[0])}, after trading costs, before tax", color=soft, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def coverage(m):
    """How much of the real index we have prices for, and how much that flatters results."""
    from . import sources
    all_ = sources.members()
    out = {}
    for y in (2001, 2005, 2009, 2013, 2017, 2021, 2025):
        d = m.dates[m.dates.searchsorted(pd.Timestamp(f"{y}-01-01"))]
        real = all_[(all_.start_date <= d) & (all_.end_date.isna() | (all_.end_date > d))].ticker.nunique()
        out[y] = 100 * (m.member.loc[d].sum() - m.member.loc[d].get(config.MARKET, False)) / real
    return out


def combo_section(d, capital):
    better = lambda w: d[f"{w}_profit"] > d[f"{w}_no_news_profit"]
    good = d[d.news_rule.str.contains("better than|less than usual|well received")]
    good_wins = int((good.full_profit > good.full_no_news_profit).sum())
    picks = d[d.chosen]
    held = picks[better("check")[picks.index]]
    before = d.dropna(subset=["before_2017_profit"])
    steady = [k for k in before.index if better("choose")[k] and better("check")[k] and better("before_2017")[k]]
    head = ["Strategy", "Acts only when", "News mix", "Same without news", "SPY"]

    def row(w):
        return lambda k, r: [r.strategy, r.news_rule, money(r[f"{w}_profit"]), money(r[f"{w}_no_news_profit"]), money(r[f"{w}_spy_profit"])]
    return ["## Best strategies backed up by news", "",
            f"We took the 4 winners plus S&P 500 momentum and let each act only when the news agreed, trying {len(d)} mixes. "
            f"**Adding news raised profit in {int(better('full').sum())} of {len(d)}.** When we waited for good or calm news, it helped in {good_wins} of {len(good)}.", "",
            "### The fair test: choose on 2017 to 2021, then check on 2022 onwards", "",
            f"For each strategy we kept the news rule that earned most in 2017 to 2021. After that, {len(held)} of {len(picks)} beat the same strategy without news"
            + (f" ({', '.join(held.strategy)})." if len(held) else "."), "",
            "Profit from 2022 onwards:", "", table(picks, head, row("check")), "",
            f"Mixes that beat the no-news version in all three periods (before 2017, 2017 to 2021, and since): {len(steady)} of the {len(before)} we could test that far back.", "",
            f"### All {len(d)} mixes, 2017 onwards", "",
            table(d.sort_values("full_profit", ascending=False),
                  [*head[:2], "Capital in", "Profit", *head[3:], "Trades", "Worst drop", "Gain t-stat"],
                  lambda k, r: [f"[{r.strategy}](results/trades_with_news/{k}.csv)", r.news_rule, money(capital), f"**{money(r.full_profit)}**",
                                money(r.full_no_news_profit), money(r.full_spy_profit), f"{r.trades:,}", f"{r.max_drawdown_pct:.0f}%", f"{r.full_edge_t:.1f}"]), "",
            "The t-stat compares each mix with its no-news version. None is convincing unless it is near 3. "
            "The base strategies were picked because they did well since 2017, so compare each mix with its own no-news column, not only with SPY.", ""]


def build(markets, capital=config.CAPITAL, cost=config.COST_BPS, start=None, end=None, refresh=False):
    now, runs = evaluate(markets, start, end, capital, cost)
    early, _ = evaluate(markets, None, None, capital, cost, only_early=True)
    begin = start or config.HOLDOUT_START
    funds = markets["funds"]
    spy = metrics(hold(funds, begin, end, capital, cost), funds.rate, capital)
    solid = robustness(markets, set(now.index[now.verdict == WORKED]), end, capital, cost, begin)
    levels = [0, 5, 10, 20]
    gaps = pd.DataFrame({c: evaluate(markets, start, end, capital, c)[0].vs_spy for c in levels})
    mixed, mixed_trades, mixed_runs = combos.evaluate(markets, capital, cost, end)
    (OUT / "trades_with_news").mkdir(parents=True, exist_ok=True)
    mixed.round(2).to_csv(OUT / "with_news.csv")
    for k, t in mixed_trades.items():
        t = t.assign(entry_date=pd.to_datetime(t.entry_date).dt.date, exit_date=pd.to_datetime(t.exit_date).dt.date)
        t.round(4).to_csv(OUT / "trades_with_news" / f"{k}.csv", index=False)
    deriv, deriv_trades, deriv_curves, deriv_extra = derivatives.evaluate(funds, capital, cost, end, refresh)
    (OUT / "trades_futures").mkdir(parents=True, exist_ok=True)
    deriv.round(2).to_csv(OUT / "futures_options.csv")
    pd.DataFrame(deriv_curves).round(2).to_csv(OUT / "futures_options_daily.csv", index_label="date")
    for k, t in deriv_trades.items():
        t = t.assign(entry_date=pd.to_datetime(t.entry_date).dt.date, exit_date=pd.to_datetime(t.exit_date).dt.date)
        t.round(4).to_csv(OUT / "trades_futures" / f"{k}.csv", index=False)
    loans, luck, loan_facts, _ = borrow.evaluate(funds, end)
    loans.drop(columns="asked").round(2).to_csv(OUT / "borrowing.csv", index=False)
    luck.round(2).to_csv(OUT / "borrowing_every_start.csv")
    taxes.add_stock_payouts(markets["sp500"], funds, refresh)
    taxed = taxes.table(markets, runs, mixed_runs, deriv, deriv_curves, deriv_extra, cost, capital)
    taxed.round(2).to_csv(OUT / "after_tax.csv")
    curves = {k: r.equity for k, r in {**runs, **mixed_runs}.items()} | deriv_curves
    pd.DataFrame({k: r.equity for k, r in mixed_runs.items()}).round(2).to_csv(OUT / "with_news_daily.csv", index_label="date")
    market = hold(funds, begin, end, capital, cost).equity
    leads = chance.leads(curves, market)
    odds = chance.score(leads)
    odds["beta"] = chance.beta(curves, market)
    odds.round(3).rename_axis("key").to_csv(OUT / "luck.csv")
    single, single_rules, joint, every_lead = single_stocks.evaluate(funds, capital, cost, end, refresh, leads)
    single.round(2).to_csv(OUT / "single_stocks.csv", index=False)
    single_rules.round(2).to_csv(OUT / "single_stocks_by_rule.csv")
    winner, picks, winner_trades, winner_curves, winner_facts = last_winner.evaluate(markets["sp500"], funds, capital, cost, end, every_lead)
    winner.round(2).to_csv(OUT / "last_winner.csv")
    picks.round(2).to_csv(OUT / "last_winner_by_year.csv")
    winner_curves.round(2).to_csv(OUT / "last_winner_daily.csv", index_label="date")
    winner_trades.assign(entry_date=pd.to_datetime(winner_trades.entry_date).dt.date, exit_date=pd.to_datetime(winner_trades.exit_date).dt.date).round(4).to_csv(OUT / "last_winner_trades.csv", index=False)
    extra_leads = pd.concat([every_lead, chance.leads(winner_curves, market)], axis=1, sort=True)
    versions, version_curves, version_facts = steady.evaluate(markets["sp500"], funds, capital, cost, end, extra_leads)
    versions.round(2).to_csv(OUT / "steady.csv")
    steady.picks(markets["sp500"], (10, 6, 6, False)).to_csv(OUT / "steady_picks_top10_6months.csv", index=False)
    whole = hold(funds, fast_switch.FIRST, end, capital, cost).equity
    extra_leads = pd.concat([extra_leads, chance.leads(version_curves, whole)], axis=1, sort=True)
    quick, quick_curves = fast_switch.evaluate(markets["sp500"], funds, capital, cost, end, extra_leads)
    quick.round(2).to_csv(OUT / "fast_switch.csv")
    fast_switch.picks(markets["sp500"]).to_csv(OUT / "fast_switch_picks_top5_6months_2weeks.csv", index=False)
    split, split_years, cuts, places = split_test.evaluate(markets["sp500"], funds, version_curves | quick_curves, pd.concat([versions.strategy, quick.strategy]).to_dict(), capital, cost)
    members, crashed = split_test.coverage(markets["sp500"])
    for name, t in {"split_test": split, "split_test_by_year": split_years, "split_test_all_combinations": places, "price_coverage": members}.items():
        t.round(2).to_csv(OUT / f"{name}.csv")
    cuts.round(2).to_csv(OUT / "split_test_other_cuts.csv", index=False)
    crashed.to_csv(OUT / "crashed_companies.csv", index=False)
    stocks = markets["sp500"]
    names_in = [t for t in stocks.close if t != config.MARKET and stocks.member[t].any()]
    flag = warning_signs.flags(stocks, *(get(names_in, refresh) for get in (company.long_prices, company.reports, company.warnings)))
    signs, layers, sign_luck, sign_steps, sign_bench, sign_curves = warning_signs.evaluate(stocks, funds, flag, capital, cost, end)
    skipped, missed, long = warning_signs.missed(stocks, flag)
    known = warning_signs.famous(long)
    for name, t in {"warning_signs": signs, "warning_signs_each_rule": layers, "warning_signs_by_year": sign_steps, "warning_signs_skipped": skipped}.items():
        t.round(2).to_csv(OUT / f"{name}.csv")
    known.round(2).to_csv(OUT / "warning_signs_famous.csv", index=False)
    ways, record, way_facts, way_runs = yearly_choice.evaluate(stocks, funds, flag, sign_curves, capital, cost, end)
    ways.round(2).to_csv(OUT / "yearly_choice.csv", index=False)
    record.round(2).to_csv(OUT / "yearly_choice_by_year.csv")
    late = hold(funds, finalists.BEGIN, end, capital, cost).equity
    tried = pd.concat([extra_leads, chance.leads(quick_curves, whole), chance.leads({k: c.loc["2015-12-31":] for k, c in sign_curves.items()}, whole),
                       chance.leads({f"yearly{k}@{i}": r.equity for k, v in way_runs.items() for i, r in enumerate(v[1])}, late)], axis=1, sort=True)
    final, final_years, final_own, final_long, final_facts = finalists.evaluate(stocks, funds, flag, way_runs, capital, cost, end, tried, refresh)
    for name, t in {"finalists": final, "finalists_by_year": final_years, "finalists_full_records": final_own}.items():
        t.round(2).to_csv(OUT / f"{name}.csv")
    final_long.round(2).to_csv(OUT / "momentum_since_1927.csv", index=False)
    broad = academic.table(refresh, capital, cost)
    have = coverage(markets["sp500"])

    (OUT / "trades").mkdir(parents=True, exist_ok=True)
    now["early_verdict"] = early.verdict
    now.round(2).to_csv(OUT / "summary.csv")
    early.round(2).to_csv(OUT / "earlier_period.csv")
    broad.round(2).to_csv(OUT / "all_us_stocks.csv")
    pd.DataFrame({k: r.equity for k, r in runs.items()}).round(2).to_csv(OUT / "daily_account_values.csv")
    for k, r in runs.items():
        t = r.trades.copy()
        t["entry_date"], t["exit_date"] = pd.to_datetime(t.entry_date).dt.date, pd.to_datetime(t.exit_date).dt.date
        t.round(4).to_csv(OUT / "trades" / f"{k}.csv", index=False)
    span = f"{now.start.min()} to {now.end.max()}"
    chart(now, OUT / "profit.png")

    now = now.sort_values("vs_spy", ascending=False)
    groups = {v: now[now.verdict == v] for v in (WORKED, PROFIT, LOST)}
    won = groups[WORKED]
    safer = now[(now.sharpe > now.spy_sharpe) & (now.verdict != WORKED)]
    both = [r.strategy for k, r in won.iterrows() if r.early_verdict == WORKED]
    info = {s.key: s for s in STRATEGIES}
    news = now[now.news]
    pct = lambda x: f"{x:.0f}%"
    names = {**now.strategy, **{k: f"{r.strategy} + news ({r.news_rule})" for k, r in mixed.iterrows()}, **deriv.strategy}

    md = [f"# Results: {span}", "",
          f"**{len(won)} of {len(now)} strategies beat buying and holding.** "
          f"Holding SPY turned {money(capital)} into {money(spy['final'])}, a profit of {money(spy['profit'])} from one trade "
          f"({spy['cagr_pct']:.1f}% a year, worst drop {spy['max_drawdown_pct']:.0f}%, Sharpe {spy['sharpe']:.2f}).", "",
          f"These {len(now)} trade stocks and funds. [Futures and options](#futures-and-options) are scored separately below.", "",
          "![Extra profit versus SPY](results/profit.png)", "",
          '**"Worked" means:** more final profit than buying and holding SPY over the same dates, after trading costs. '
          "Stock-picking strategies must also beat holding all the stocks they choose from equally. "
          "The dates come after each rule was published, so newer rules start later, and no rule was tuned on this data.", ""]
    for v, title in ((WORKED, "Worked: beat buy and hold"), (PROFIT, "Didn't work: made money, but less than buy and hold"), (LOST, "Didn't work: lost money")):
        md += [f"## {title}", "", main_table(groups[v]) if len(groups[v]) else "None.", ""]
    md += ["A trade is one position from first buy to full sale. "
           "Positions still open on the last day are counted at that day's price. "
           "Click a strategy for its full trade list. Sharpe is return per unit of risk (higher is better).", "",
           "## Did tracking news help?", "",
           table(news, ["News strategy", "From", "Profit", "SPY hold profit", "Same stocks, equal weight", "Trades", "Earlier period", "Verdict"],
                 lambda k, r: [r.strategy, str(r.start.year), money(r.profit), money(r.spy_profit),
                               "n/a" if pd.isna(r.same_stocks_profit) else money(r.same_stocks_profit), f"{r.trades:,}",
                               r.early_verdict if isinstance(r.early_verdict, str) else "not tested", r.verdict]), "",
           "- **News mood** is the San Francisco Fed's daily score of US newspaper economics articles. It is used 10 days late, because it is released weekly. "
           "The Fed built the method in 2020 and can revise old values, so older results may contain some hindsight.",
           "- **Policy worry** counts newspaper articles about policy uncertainty. It is used 3 days late.",
           "- **Earnings news** uses the exact time each release reached the SEC. The trade comes at the open after the first full trading day. "
           "It covers companies in the index at the end of 2016 that still trade today, so both it and its equal-weight benchmark are flattered.",
           "- Individual headlines are not tested. The main free archive, GDELT, refused our requests for being too frequent, even when spaced minutes apart.", "",
           *combo_section(mixed, capital),
           *derivatives.section(deriv, deriv_extra, capital),
           *derivatives.other_section(deriv),
           *borrow.section(loans, luck, loan_facts),
           *last_winner.section(winner, picks, winner_facts, capital),
           *finalists.section(final, final_years, final_own, final_long, final_facts, capital),
           *yearly_choice.section(ways, record, way_facts, capital),
           *warning_signs.section(signs, layers, sign_luck, sign_steps, sign_bench, sign_curves, skipped, missed, known, whole, capital),
           *split_test.section(split, split_years, cuts, places, members, crashed, capital),
           *fast_switch.section(quick, capital),
           *steady.section(versions, version_facts, broad, capital),
           *single_stocks.section(single, single_rules, joint, names, capital),
           *taxes.section(taxed, odds, names, capital),
           "## Could the winners be luck?", "",
           table(won, ["Strategy", "Edge t-stat", "Earlier period", "Average invested"],
                 lambda k, r: [r.strategy, f"{r.edge_t:.1f}", r.early_verdict if isinstance(r.early_verdict, str) else "not tested", pct(r.avg_invested_pct)])
           if len(won) else "No winners to check.", "",
           f"A t-stat under about 2 means the monthly edge over SPY could easily be chance. With {len(now)} strategies tested, "
           "about 3 is a fairer bar, because some will come out ahead by accident. "
           f"Beat buy and hold in both periods: {', '.join(both) if both else 'none'}.", "",
           "Do they still win with slightly different settings, or from a different start year?", "",
           table(solid, ["Strategy", "Nearby settings that also won", "Later start years that also won"],
                 lambda k, r: [r.strategy, tally(r.near), tally(r.years)]).replace("---:", "---") if len(solid) else "", "",
           "## Every US stock, including dead ones, back to 2000", "",
           f"Ready-made portfolios from Kenneth French's free library, which includes companies that went bust. Profit on {money(capital)}. "
           "There are no trade lists. The costs use our rough guess of how much each portfolio trades, and small stocks cost more than this in real life.", "",
           table(broad, ["Portfolio", "2000 to 2016", "t-stat", f"2017 to {broad.end_2017.iloc[0]}", "t-stat", *academic.CRASHES],
                 lambda k, r: [k, money(r.profit_2000), "" if pd.isna(r.t_2000) else f"{r.t_2000:.1f}", money(r.profit_2017),
                               "" if pd.isna(r.t_2017) else f"{r.t_2017:.1f}", *[pct(r[c]) for c in academic.CRASHES]]), "",
           "## Earlier period (up to the end of 2016)", "",
           "Weaker evidence, because many of these rules were published using some of these years. "
           "Start dates differ because some funds are newer. Rules that need the end-2016 stock list are left out, since that would be hindsight.", "",
           table(early.sort_values("vs_spy", ascending=False), ["Strategy", "From", "Profit", "SPY hold profit", "Trades", "Worst drop", "Verdict"],
                 lambda k, r: [r.strategy, str(r.start), money(r.profit), money(r.spy_profit), f"{r.trades:,}", pct(r.max_drawdown_pct), r.verdict]), "",
           "## Smoother ride than SPY, but less profit", "",
           (table(safer, ["Strategy", "Sharpe", "SPY Sharpe", "Worst drop", "Profit"],
                  lambda k, r: [r.strategy, f"{r.sharpe:.2f}", f"{r.spy_sharpe:.2f}", pct(r.max_drawdown_pct), money(r.profit)])
            if len(safer) else "None had a better Sharpe ratio than SPY."), "",
           "## Extra profit versus SPY at different trading costs", "",
           "Cost is per side, in basis points (5 = 0.05%).", "",
           table(gaps.loc[now.index], ["Strategy", *[f"{c} bps" for c in levels]], lambda k, r: [info[k].name, *[money(r[c]) for c in levels]]), "",
           "## The rules", "",
           table(now, ["Strategy", "Rule", "Traded", "Source"],
                 lambda k, r: [r.strategy, info[k].rule, info[k].universe,
                               f"[link]({info[k].source})" if info[k].source.startswith("http") else info[k].source]).replace("---:", "---"), "",
           "## Assumptions and weak spots", "",
           "- **Missing dead companies.** Yahoo drops most delisted stocks. Share of the real S&P 500 we have prices for: "
           + ", ".join(f"{y}: {v:.0f}%" for y, v in have.items()) + ". The missing ones skew towards companies that failed or were bought, so S&P 500 stock results are flattered, most of all in the early years. "
           "The table of every US stock does not have this problem.",
           f"- {money(capital)} starting cash, no deposits except in the after-tax section, fractional shares, profits reinvested.",
           f"- {cost:g} basis points per side for spread and slippage, no commission. Taxes are left out except in [the after-tax section](#after-tax-with-monthly-deposits-and-luck).",
           "- Signals use the closing price and trade at the next open. Calendar rules trade at the close.",
           f"- Idle cash earns the 3-month T-bill rate. Borrowing costs T-bills plus {config.BORROW_SPREAD:.0%}.",
           "- Prices are Yahoo Finance daily bars, adjusted for dividends and splits. They have not been checked against a second source.",
           "- Dow strategies use the 30 members at the end of 2016, so later winners are not hand-picked. The list is not updated after that.",
           "- One ten-year window dominated by a rising US market favours whatever stays invested. It says little about a long bear market.",
           "- Past results do not predict future ones. This is research, not financial advice.", ""]
    (ROOT / "RESULTS.md").write_text("\n".join(md))
    print(now[["strategy", "profit", "spy_profit", "same_stocks_profit", "vs_spy", "trades", "max_drawdown_pct", "sharpe", "edge_t", "early_verdict", "verdict"]].round(2).to_string(index=False))
    print(f"\nBuy and hold SPY: {money(spy['profit'])} profit. Wrote RESULTS.md and results/.")
