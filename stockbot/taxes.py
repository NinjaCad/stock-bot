"""What is left after US federal tax in a regular taxable account, for a lump sum and for monthly deposits.

Every deposit is treated as its own small account that joins the strategy at that day's closing prices and then
copies each trade. With flat tax rates that makes results scale exactly with the amount put in.

Rules used: first shares bought are the first sold. Gains and losses net within the year, and leftover losses carry
forward. Tax is paid from the account on the last trading day of the year. Everything is sold on the last day.
Not included: state tax, the $3,000 a year of losses that can offset wages, wash sales, and changes in tax law.
"""
import numpy as np
import pandas as pd

from . import config

BOND_LIKE = {"IEF", "TLT", "AGG", "LQD", "SHY", "TMF", "DBC", "VNQ",       # payouts taxed like interest
             "CWB", "ICVT", "XYLD", "QYLD", "JEPI", "TAIL", "DBMF", "SH", "SDS", "PSQ", "SQQQ", "SSO", "UPRO"}
METALS = {"GLD"}                                                         # long-term gains taxed as collectibles
MIXED = {"bxm", "bxy", "bxmd", "cll", "pput", "vxth"}                      # stock plus options: not estimated


def deposit_days(dates):
    """Position of the first trading day of each month, from the month after the start."""
    month = dates.to_period("M")
    return np.flatnonzero(month[1:] != month[:-1]) + 1


def _year_tax(short, long, carry_s, carry_l, other, dividends):
    s, l = short - carry_s, long - carry_l
    s, l = np.where((s < 0) & (l > 0), np.minimum(s + l, 0), np.where((l < 0) & (s > 0), np.maximum(s + l, 0), s)), \
        np.where((s < 0) & (l > 0), np.maximum(s + l, 0), np.where((l < 0) & (s > 0), np.minimum(s + l, 0), l))
    tax = config.TAX_ORDINARY * (np.maximum(s, 0) + np.maximum(other, 0)) + config.TAX_LONG * (np.maximum(l, 0) + dividends)
    return tax, np.maximum(-s, 0), np.maximum(-l, 0)


def _settle(equity, capital, starts, short, long, other, dividends):
    """Pay each year's tax out of the account. Returns what $1 put in on each start day ends up as."""
    eq, year = equity.to_numpy(), equity.index.year.to_numpy()
    years = np.unique(year)
    keep, cs, cl = np.ones(len(starts)), np.zeros(len(starts)), np.zeros(len(starts))
    for n, y in enumerate(years):
        e = np.flatnonzero(year == y)[-1]
        tax, cs, cl = _year_tax(short[n], long[n], cs, cl, other[n], dividends[n])
        left = np.maximum(1 - np.where(starts <= e, tax, 0) / eq[e], 1e-9)
        keep, cs, cl = keep * left, cs / left, cl / left
    first = np.r_[capital, eq[starts[1:]]]
    return keep * eq[-1] / first


def _by_year(daily, year, starts):
    """Sum a daily series by year, counting only days after each start."""
    out = np.zeros((len(np.unique(year)), len(starts)))
    total = np.r_[0, np.cumsum(daily)]
    for n, y in enumerate(np.unique(year)):
        days = np.flatnonzero(year == y)
        lo, hi = days[0], days[-1] + 1
        begin = np.clip(np.r_[0, starts[1:] + 1], lo, hi)
        out[n] = total[hi] - total[begin]
    return out


def from_trades(run, market, capital):
    """After-tax growth of $1 for the starting lump sum (first) and for each monthly deposit."""
    dates = run.equity.index
    i0, n = market.dates.searchsorted(dates[0]), len(dates)
    names = sorted({f[1] for f in run.fills})
    at = {t: j for j, t in enumerate(names)}
    part = lambda table: table[names].iloc[max(i0 - 1, 0):i0 + n]
    close = part(market.close).ffill()
    share = part(market.payout) if hasattr(market, "payout") else part(market.dividend) / part(market.raw_close).ffill().shift()
    paid = (share * close.shift()).fillna(0)                                # dividend per unit held overnight
    skip = len(close) - n
    close, paid = close.to_numpy()[skip:], paid.to_numpy()[skip:]
    payouts = np.cumsum(paid, axis=0)

    starts = np.r_[-1, deposit_days(dates)]                                  # -1: there from the beginning
    year = dates.year.to_numpy()
    row = {y: k for k, y in enumerate(np.unique(year))}
    day = dates.to_numpy().astype("datetime64[D]").astype(int)
    short, long, extra, moved = (np.zeros((len(row), len(starts))) for _ in range(4))
    lots, change = [[] for _ in names], np.zeros((n, len(names)))
    joined = close[np.maximum(starts, 0)]                                    # prices and payouts when each deposit joins
    joined_paid = payouts[np.maximum(starts, 0)]

    def sell(i, j, units, price, fee):
        cost = fee / units
        while units > 1e-12 and lots[j]:
            b, size, basis = lots[j][0]
            q = min(size, units)
            units -= q
            if size - q <= 1e-12:
                lots[j].pop(0)
            else:
                lots[j][0] = (b, size - q, basis)
            late, here = starts >= b, starts < i                             # joined after this purchase; joined before this sale
            here = here | (starts == -1)
            since = np.where(late, starts, b)
            got = payouts[i, j] - np.where(late, joined_paid[:, j], payouts[b, j])
            gain = q * (price - cost - np.where(late, joined[:, j], basis) - got) * here
            age = day[i] - day[since]
            is_long = (age > 365) & (names[j] not in METALS)
            k = row[year[i]]
            short[k] += np.where(is_long, 0, gain)
            long[k] += np.where(is_long, gain, 0)
            if names[j] not in BOND_LIKE:                                    # dividends need about 60 days of holding for the lower rate
                moved[k] += np.where(age <= 60, q * got, 0) * here

    for i, t, units, price, fee in run.fills:
        j = at[t]
        change[i, j] += units
        if units > 0:
            lots[j].append((i, units, price + fee / units))
        else:
            sell(i, j, -units, price, fee)
    for j in range(len(names)):
        size = sum(x[1] for x in lots[j])
        if size > 1e-12:
            sell(n - 1, j, size, close[-1, j], 0.0)
    held = np.vstack([np.zeros(len(names)), np.cumsum(change, axis=0)[:-1]])  # units held overnight into each day
    income = held * paid
    bond = np.array([t in BOND_LIKE for t in names], dtype=bool)
    dividends = _by_year(income[:, ~bond].sum(axis=1), year, starts) - moved
    other = _by_year(income[:, bond].sum(axis=1) + run.interest, year, starts) + moved
    return _settle(run.equity, capital, starts, short, long, other, dividends)


def from_futures(equity, rate, capital):
    """Futures and index options: gains count every year, 60% long-term and 40% short-term. The cash earns T-bill interest."""
    dates = equity.index
    starts, year = np.r_[-1, deposit_days(dates)], dates.year.to_numpy()
    eq = equity.to_numpy()
    days = np.r_[0, np.diff(dates.to_numpy()).astype("timedelta64[D]").astype(int)]
    interest = np.r_[0, eq[:-1] * rate.reindex(dates).ffill().to_numpy()[:-1]] * days / 365
    gain = np.r_[eq[0] - capital, np.diff(eq)] - interest
    g = _by_year(gain, year, starts)
    return _settle(equity, capital, starts, 0.4 * g, 0.6 * g, _by_year(interest, year, starts), np.zeros_like(g))


def summary(key, equity, after, capital, monthly=config.MONTHLY, note=""):
    dates, eq = equity.index, equity.to_numpy()
    days = deposit_days(dates)
    out = {"key": key, "start": dates[0].date(), "end": dates[-1].date(), "capital": capital, "monthly": monthly,
           "deposits": len(days), "final_start": eq[-1], "final_monthly": monthly * (eq[-1] / eq[days]).sum()}
    if after is not None:
        out |= {"after_tax_final_start": capital * after[0], "after_tax_final_monthly": monthly * after[1:].sum()}
    return out | {"note": note}


def buy_and_hold_fund(d, curve, cost_bps, capital):
    """A one-fund purchase in the shape `from_trades` expects."""
    from types import SimpleNamespace
    t, dates = d.attrs["ticker"], curve.index
    d = d.reindex(dates)
    m = SimpleNamespace(dates=dates, close=pd.DataFrame({t: d["adjclose"]}), raw_close=pd.DataFrame({t: d["close"]}),
                        dividend=pd.DataFrame({t: d["dividend"]}))
    fee = capital * cost_bps / 1e4
    units = curve.iloc[0] / d["adjclose"].iloc[0]
    return SimpleNamespace(equity=curve, fills=[(0, t, units, d["adjclose"].iloc[0], fee)], interest=np.zeros(len(dates))), m


def add_stock_payouts(stocks, base, refresh=False):
    """Give the S&P 500 stock table its dividends. Only the tax estimate needs them, so only it pays for the download."""
    from .sources import sp500_payouts
    names = [t for t in stocks.close.columns if t != config.MARKET]
    p = sp500_payouts(names, refresh).reindex(index=stocks.dates, columns=names)
    spy = (base.dividend[config.MARKET] / base.raw_close[config.MARKET].shift()).reindex(stocks.dates)
    stocks.payout = pd.concat([p, spy.rename(config.MARKET)], axis=1).fillna(0.0)


def table(markets, runs, mixes, derivs, deriv_curves, extra, cost, capital):
    """One row per test, plus SPY over each set of dates."""
    from .combos import mixes as all_mixes
    from .data import fetch
    from .report import hold
    from .strategies import STRATEGIES
    base = markets["funds"]
    where = {s.key: s.market for s in STRATEGIES} | {k: s.market for k, s, *_ in all_mixes()}
    rows = [summary(k, r.equity, from_trades(r, markets[where[k]], capital), capital) for k, r in {**runs, **mixes}.items()]
    contracts = extra["contracts"]
    need = {"sp_2x": contracts["SPY"] / 2, "sp_2x_trend": contracts["SPY"] / 2, "trend": 100_000, "turtle": 100_000,
            "vix_short": 100 * extra["vix"] / 0.25, "vix_both": 100 * extra["vix"] / 0.25}
    for k, r in derivs.iterrows():
        curve = deriv_curves[k]
        if r["kind"] == "real fund":
            d = fetch(k.upper())
            d.attrs["ticker"] = k.upper()
            rows.append(summary(k, curve, from_trades(*buy_and_hold_fund(d, curve, cost, capital), capital), capital))
            continue
        least = need.get(k, 100 * extra["spy"])
        after = None if k in MIXED else from_futures(curve, base.rate, capital)
        rows.append(summary(k, curve, after, capital, note="not estimated: mixes stock and options" if after is None else "")
                    | {"min_amount": round(least, -2)})
    seen = dict.fromkeys((r["start"], r["end"]) for r in rows)
    for a, b in seen:
        r = hold(base, a, b, capital, cost)
        rows.append(summary("SPY", r.equity, from_trades(r, base, capital), capital))
    d = pd.DataFrame(rows).set_index("key")
    return d[[c for c in d if c != "note"] + ["note"]]


def section(tax, luck, names, capital):
    """Deposits, tax and luck, for RESULTS.md."""
    from .report import money
    from .report import table as show
    spy = {(r.start, r.end): r for r in tax.loc[["SPY"]].itertuples()}
    d = tax.drop(index="SPY").join(luck[["luck_pct", "luck_all_tests_pct", "beta"]])
    bench = [spy[(r.start, r.end)] for r in d.itertuples()]
    for c in ("final_start", "final_monthly", "after_tax_final_start", "after_tax_final_monthly"):
        d["spy_" + c] = [getattr(b, c) for b in bench]
    ok = d.after_tax_final_start.notna()
    n = len(d)
    beat = lambda c, x=d: int((x[c] > x["spy_" + c]).sum())
    top = d[ok & (d.final_start > d.spy_final_start)].sort_values("after_tax_final_start", ascending=False)
    paid = f"${config.MONTHLY:,.0f} a month"
    main = max(spy.values(), key=lambda r: r.deposits)
    lucky = int((d.luck_all_tests_pct < 5).sum())
    return ["## After tax, with monthly deposits, and luck", "",
            f"**{beat('final_start')} of {n} tests ended ahead of SPY before tax, and {beat('after_tax_final_start', d[ok])} of the {int(ok.sum())} we could tax ended ahead after tax.** "
            f"Allowing for all {n} tests, {'none pass' if not lucky else '1 passes' if lucky == 1 else f'{lucky} pass'} the usual 5% bar for ruling out luck.", "",
            f"These are ending values, not profits. The {paid} columns are the deposits alone, {main.deposits} of them for a test that starts in January 2017. "
            f"Holding SPY from then ends with {money(main.final_start)} from {money(capital)}, or {money(main.after_tax_final_start)} after tax. "
            f"The deposits end as {money(main.final_monthly)}, or {money(main.after_tax_final_monthly)} after tax. "
            "The tests that beat SPY before tax:", "",
            show(top, ["Test", "From", f"{money(capital)} once", "After tax", "SPY after tax", paid, "After tax", "SPY after tax", "Chance of luck, alone", "Chance of luck, all tests", "Moves with SPY"],
                 lambda k, r: [names[k], str(r.start.year), money(r.final_start), f"**{money(r.after_tax_final_start)}**", money(r.spy_after_tax_final_start),
                               money(r.final_monthly), f"**{money(r.after_tax_final_monthly)}**", money(r.spy_after_tax_final_monthly),
                               f"{r.luck_pct:.0f}%", f"{r.luck_all_tests_pct:.0f}%", f"{r.beta:.1f}x"]), "",
            f"- **Tax rates are a guess:** {config.TAX_ORDINARY:.0%} on interest, bond payouts and gains held a year or less, and {config.TAX_LONG:.0%} on longer gains and most stock dividends. "
            "That fits a single person with about $50,400 to $105,700 of taxable income in 2026. State tax is not included. Everything is sold and taxed on the last day. Change the rates in `stockbot/config.py`.",
            "- Futures and pure option tests use the 60% long-term, 40% short-term rule for index contracts. Tests that mix stock and options are not estimated.",
            "- Losses only cancel gains. The yearly $3,000 deduction against wages, wash sales and tax-deductible interest are left out. This keeps results in proportion, so you can scale them to any amount.",
            "- A retirement account such as an IRA would not pay these taxes each year.",
            f"- **Chance of luck** is how often a strategy with no real edge would look this good. We remove each strategy's average monthly lead over SPY, shuffle history in blocks of about six months {10_000:,} times, and count. "
            f"\"All tests\" asks how often the best of all {n} would look this good. This is White's Reality Check. The borrowing plans and the ready-made portfolios of every US stock are not counted, so the true chance is a little higher.",
            "- **Moves with SPY** above 1x means the lead came with extra market risk, which the luck score does not penalise.",
            "- Every test, including the news mixes, is in `results/after_tax.csv` and `results/luck.csv`.", ""]
