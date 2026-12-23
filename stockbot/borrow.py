"""Can borrowing or options turn a little money into a lot? Compared with simply holding SPY.

Margin loans use real SPY prices and today's broker rates relative to T-bills.
2x and 3x funds use the real funds (SSO, UPRO), and a model before they existed.
Option prices are MODELLED from the VIX, tuned to match Cboe's real covered-call indexes.
"""
from math import erf, sqrt

import numpy as np
import pandas as pd

from . import config
from .derivatives import option_index

LOANS = {"cheap broker": 0.012, "big broker": 0.08}  # yearly rate above T-bills: about 5.5% and 12.3% in December 2026
MAINTAIN = 0.30      # broker steps in when your own money falls below this share of the shares' value
FUND_FEE, SWAP = 0.009, 0.004
OPTION_FEE, SPREAD = 0.65, 0.01  # dollars per contract, and share of the price lost to the spread
YEARS = 5
MIN_MARGIN = 2_000   # US brokers must require at least this much of your own money before lending


def _phi(x):
    return 0.5 * (1 + np.vectorize(erf)(x / sqrt(2)))


def call_price(s, k, t, r, q, vol):
    d1 = (np.log(s / k) + (r - q + vol ** 2 / 2) * t) / (vol * np.sqrt(t))
    return s * np.exp(-q * t) * _phi(d1) - k * np.exp(-r * t) * _phi(d1 - vol * np.sqrt(t))


class Lab:
    def __init__(self, base):
        self.m, self.dates = base, base.dates
        self.tr = base.close["SPY"]
        self.raw = base.raw_close["SPY"]
        self.rate = base.rate
        days = np.r_[0, np.diff(self.dates.to_numpy()).astype("timedelta64[D]").astype(int)]
        self.gap = pd.Series(days / 365, self.dates)
        self._funds()
        self._options()

    # ----- 2x and 3x funds -----
    def _funds(self):
        r, bill = self.tr.pct_change().fillna(0), self.rate.shift(1).bfill()
        self.fund, self.fit = {}, {}
        for lev, t in ((2, "SSO"), (3, "UPRO")):
            model = lev * r - (lev - 1) * (bill + SWAP) * self.gap - FUND_FEE * self.gap
            real = self.m.close[t].pct_change(fill_method=None)
            both = real.dropna().index
            years = (both[-1] - both[0]).days / 365.25
            self.fit[t] = tuple(100 * ((1 + x[both]).prod() ** (1 / years) - 1) for x in (real, model))
            self.fund[t] = real.where(real.notna(), model)

    # ----- monthly calls -----
    def _options(self):
        d = self.dates
        # Third Friday of each month, or the trading day before it if the market was shut.
        firsts = pd.date_range("1993-03-01", d[-1], freq="MS")
        fridays = [f + pd.Timedelta(days=(4 - f.weekday()) % 7 + 14) for f in firsts]
        roll = pd.DatetimeIndex([d[d.searchsorted(f, side="right") - 1] for f in fridays if f <= d[-1]])
        self.roll = roll
        s, self.pay, self.cost, self.scale = self.raw[roll].to_numpy(), {}, {}, {}
        t = np.diff(roll.to_numpy()).astype("timedelta64[D]").astype(int) / 365
        r, vix = self.rate[roll].to_numpy()[:-1], self.m.close["^VIX"].reindex(d).ffill()[roll].to_numpy()[:-1] / 100
        q = (self.m.dividend["SPY"].rolling(252).sum() / self.raw).bfill()[roll].to_numpy()[:-1]
        total = (self.tr[roll].to_numpy()[1:] / self.tr[roll].to_numpy()[:-1])
        for up, index in ((0.0, "BXM"), (0.02, "BXY")):
            k = s[:-1] * (1 + up)
            pay = np.maximum(s[1:] - k, 0) / s[:-1]
            real = option_index(index).reindex(roll, method="ffill").to_numpy()
            ok = np.isfinite(real[:-1])
            target = np.log(real[-1] / real[:-1][ok][0])

            def gap(x):  # growth of a covered call at this volatility, against the real index
                c = call_price(s[:-1], k, t, r, q, vix * x) / s[:-1]
                return np.log((total - pay + c * (1 + r * t))[ok]).sum() - target
            lo, hi = 0.5, 1.5
            for _ in range(40):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if gap(mid) < 0 else (lo, mid)
            self.scale[up] = lo
            self.cost[up] = call_price(s[:-1], k, t, r, q, vix * lo) / s[:-1]
            self.pay[up] = pay

    # ----- plans: each returns (daily or monthly account values, info) -----
    def hold(self, a, b, cash):
        s = self.tr.loc[a:b]
        return cash * s / s.iloc[0], {}

    def lever_fund(self, a, b, cash, t):
        g = (1 + self.fund[t].loc[a:b]).copy()
        g.iloc[0] = 1
        return cash * g.cumprod(), {}

    def margin(self, a, b, cash, extra):
        """Borrow as much as you put in, buy SPY, and never add money. If your share falls below 30%,
        the broker sells enough SPY to bring it back to 50%."""
        s, bill, gap = (x.loc[a:b].to_numpy() for x in (self.tr, self.rate.shift(1).bfill(), self.gap))
        value, loan, interest, calls = 2.0 * cash, float(cash), 0.0, 0
        out = np.empty(len(s))
        for i in range(len(s)):
            if i:
                value *= s[i] / s[i - 1]
                due = loan * (bill[i] + extra) * gap[i]
                loan, interest = loan + due, interest + due
            own = value - loan
            if own < MAINTAIN * value:
                calls += 1
                value, loan = max(2 * own, 0.0), max(own, 0.0)
            out[i] = max(own, 0.0)
        return pd.Series(out, self.tr.loc[a:b].index), {"interest": interest, "calls": calls}

    def calls(self, a, b, cash, share, up, whole=True, dearer=0.0):
        """On each monthly expiry, spend `share` of the account on 1-month SPY calls and hold them to expiry."""
        i0, i1 = self.roll.searchsorted(pd.Timestamp(a)), self.roll.searchsorted(pd.Timestamp(b), side="right") - 1
        s, r = self.raw[self.roll].to_numpy(), self.rate[self.roll].to_numpy()
        days = np.diff(self.roll.to_numpy()).astype("timedelta64[D]").astype(int)
        eq, spent, bought, won, out = float(cash), 0.0, 0, 0, [float(cash)]
        for i in range(i0, i1):
            each = 100 * s[i] * self.cost[up][i] * (1 + SPREAD) * (1 + dearer) + OPTION_FEE
            n = share * eq / each
            n = np.floor(n + 1e-9) if whole else n
            back = n * 100 * s[i] * self.pay[up][i]
            eq = (eq - n * each) * (1 + r[i] * days[i] / 365) + back
            spent += n * each
            bought += n > 0
            won += back > n * each
            out.append(eq)
        return pd.Series(out, self.roll[i0:i1 + 1]), {"premium": spent, "bought": bought, "won": won}


PLANS = {
    "Hold SPY, no borrowing": lambda L, a, b, c: L.hold(a, b, c),
    "Margin loan, cheap broker (T-bills + 1.2%)": lambda L, a, b, c: L.margin(a, b, c, LOANS["cheap broker"]),
    "Margin loan, big broker (T-bills + 8%)": lambda L, a, b, c: L.margin(a, b, c, LOANS["big broker"]),
    "2x fund (SSO)": lambda L, a, b, c: L.lever_fund(a, b, c, "SSO"),
    "3x fund (UPRO)": lambda L, a, b, c: L.lever_fund(a, b, c, "UPRO"),
    "Calls at today's price, 5% of account a month": lambda L, a, b, c: L.calls(a, b, c, .05, 0.0),
    "Calls at today's price, 25% of account a month": lambda L, a, b, c: L.calls(a, b, c, .25, 0.0),
    "Calls at today's price, everything each month": lambda L, a, b, c: L.calls(a, b, c, 1, 0.0),
    "Calls 2% higher, 5% of account a month": lambda L, a, b, c: L.calls(a, b, c, .05, 0.02),
    "Calls 2% higher, everything each month": lambda L, a, b, c: L.calls(a, b, c, 1, 0.02),
}


def summary(plan, curve, info, cash, spy):
    low = 100 * (curve / curve.cummax() - 1).min()
    return {"plan": plan, "start": curve.index[0].date(), "cash": cash, "final": curve.iloc[-1], "profit": curve.iloc[-1] - cash,
            "spy_profit": spy.iloc[-1] - cash, "max_drawdown_pct": low, "cost": info.get("interest", info.get("premium", np.nan)),
            "margin_calls": info.get("calls", np.nan), "options_bought": info.get("bought", np.nan), "options_won": info.get("won", np.nan),
            "wiped_out": bool(curve.min() < 0.1 * cash)}


def evaluate(base, end=None):
    L = Lab(base)
    end = end or base.dates[-1]
    rows = []
    for start in (config.HOLDOUT_START, "2000-01-03", "2007-10-01"):
        for cash in (500, 2_000, 10_000):
            for plan, f in PLANS.items():
                if "Margin" in plan and cash < MIN_MARGIN:
                    continue
                curve, info = f(L, start, end, cash)
                spy, _ = L.hold(curve.index[0], curve.index[-1], cash)
                rows.append({"asked": start, **summary(plan, curve, info, cash, spy)})
    # Every month as a possible starting point, held for five years
    luck = []
    starts = [d for d in pd.date_range("2000-01-01", pd.Timestamp(end) - pd.DateOffset(years=YEARS), freq="MS")]
    for plan, f in PLANS.items():
        res = []
        for a in starts:
            b = a + pd.DateOffset(years=YEARS)
            fn = f if "Calls" not in plan else lambda L, a, b, c, f=f: f(L, a, b, 1_000_000)  # big enough that contract size never matters
            curve, info = fn(L, a, b, 10_000)
            spy, _ = L.hold(curve.index[0], curve.index[-1], 1)
            grow = curve.iloc[-1] / curve.iloc[0]
            res.append((grow, grow > spy.iloc[-1] + 1e-9, info.get("calls", 0) > 0, curve.min() < 0.1 * curve.iloc[0]))
        g, beat, called, wiped = (np.array(x) for x in zip(*res))
        luck.append({"plan": plan, "starts": len(g), "made_money_pct": 100 * (g > 1).mean(), "beat_spy_pct": 100 * beat.mean(),
                     "margin_call_pct": 100 * called.mean(), "wiped_out_pct": 100 * wiped.mean(),
                     "typical_final": 10_000 * np.median(g), "worst_final": 10_000 * g.min()})
    a, b = config.HOLDOUT_START, end
    dear = {x: L.calls(a, b, 10_000, 0.25, 0.0, dearer=x)[0].iloc[-1] - 10_000 for x in (0.0, 0.05, 0.10)}
    i = -1
    facts = {"dearer": dear, "fit": L.fit, "scale": L.scale, "call_today": 100 * L.raw[L.roll[i - 1]] * L.cost[0.0][i], "call_date": L.roll[i - 1].date(),
             "months_lost": {k: 100 * (L.pay[k] < L.cost[k] * (1 + SPREAD)).mean() for k in L.pay}}
    return pd.DataFrame(rows), pd.DataFrame(luck).set_index("plan"), facts, L


def section(rows, luck, f):
    """The borrowing part of RESULTS.md."""
    from .report import money, table
    pct = lambda v: f"{v:.0f}%"

    def detail(r):
        if r.margin_calls == r.margin_calls:
            return f"{money(r.cost)} interest, {r.margin_calls:.0f} forced sales"
        if r.options_bought == r.options_bought:
            return "could not afford one contract" if not r.options_bought else f"{r.options_won:.0f} of {r.options_bought:.0f} bets paid off"
        return ""

    def block(start, cash):
        d = rows[(rows.asked == start) & (rows.cash == cash)].set_index("plan")
        return table(d, ["Plan", "Ends with", "Profit", "Worst drop", "Wiped out?", "Detail"],
                     lambda k, r: [k, money(r.final), f"**{money(r.profit)}**", pct(r.max_drawdown_pct), "yes" if r.wiped_out else "no", detail(r)])
    out = ["## Could borrowing or options grow a small account?", "",
           "**Sometimes, but the same plans can lose almost everything.** In the good years since 2017, borrowing beat plain SPY, and a cheap loan nearly doubled its profit. "
           "Started in 2000, a margin loan made less than plain SPY and was down about 90% along the way. "
           "Putting the whole account into monthly calls lost at least 90% within five years from every starting month we tested.", "",
           f"### Every possible start: $10,000 held for {YEARS} years", "",
           f"One test for each starting month since 2000 ({luck.starts.iloc[0]} starts). They overlap, so treat the percentages as rough.", "",
           table(luck, ["Plan", "Made money", "Beat SPY", "Forced sale by broker", "Lost 90% or more at some point", "Typical ending", "Worst ending"],
                 lambda k, r: [k, pct(r.made_money_pct), "n/a" if "no borrowing" in k else pct(r.beat_spy_pct), pct(r.margin_call_pct) if "Margin" in k else "n/a",
                               pct(r.wiped_out_pct), money(r.typical_final), money(r.worst_final)]), ""]
    for start, label in ((config.HOLDOUT_START, "Starting in January 2017, a good time"), ("2000-01-03", "Starting in January 2000, a bad time")):
        for cash in (10_000, 500):
            out += [f"### {label}, with {money(cash)}", "", block(start, cash), ""]
    return out + [
        "### Details", "",
        f"- **Margin loans** need at least {money(MIN_MARGIN)} of your own money in the US, so they are missing from the $500 tables. We borrow as much as you put in, never add cash, and the broker sells when your share falls below {MAINTAIN:.0%}. "
        f"Loan rates are T-bills plus {LOANS['cheap broker']:.1%} or {LOANS['big broker']:.1%}, set to match December 2026 prices of about 5.5% and 12.3%.",
        f"- **2x and 3x funds** borrow inside the fund, so you cannot owe money or get a margin call. Before the funds launched (2006 and 2009) we use a model. Where both exist, the model earned {f['fit']['SSO'][1]:.1f}% a year against the real {f['fit']['SSO'][0]:.1f}% for 2x, and {f['fit']['UPRO'][1]:.1f}% against {f['fit']['UPRO'][0]:.1f}% for 3x.",
        f"- **Call options are modelled, not real quotes.** We price them from the VIX, tuned so that selling them matches Cboe's real covered-call indexes. One contract at today's price cost about {money(f['call_today'])} on {f['call_date']}, so $500 cannot buy one today. Where the $500 tables show a few bets, that is because SPY was cheaper then. "
        f"Calls at today's price lost money in {f['months_lost'][0.0]:.0f}% of months, and calls 2% higher in {f['months_lost'][0.02]:.0f}%.",
        "- We compared the model with real quotes from DoltHub's free SPY option data on twelve days from 2020 to 2024. For calls at the money it was typically 2% too cheap, and between 14% too cheap and 17% too dear on single days. Calls 2% higher were less accurate, up to 79% too dear, so trust those rows least.",
        f"- The 25%-a-month result is fragile. If calls had cost 5% more, its profit since 2017 falls from {money(f['dearer'][0.0])} to {money(f['dearer'][0.05])}, and at 10% more to {money(f['dearer'][0.10])}.",
        "- For call plans, the account is checked once a month at expiry, so their real worst drops were deeper than shown.",
        "- Taxes are not included. Monthly options are normally taxed every year.", ""]
