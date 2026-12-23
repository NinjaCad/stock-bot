"""Futures and options tests, using only free data. Read the labels: not all of it is real quotes.

Options:  Cboe's published strategy indexes. Real option trade prices, but a paper portfolio with no fees.
Futures:  daily returns modelled from funds (fund return minus T-bills), sized with real contract values.
          Oil and gas funds hold futures themselves, so their rolling losses are included.
VIX:      real settlement prices of every VIX futures contract, from Cboe.
Funds:    real funds that run these strategies, after their fees.
"""
from concurrent.futures import ThreadPoolExecutor
from io import StringIO

import numpy as np
import pandas as pd
import requests

from . import config
from .data import Market, fetch
from .sources import _cached, _get

UA = {"headers": {"User-Agent": "Mozilla/5.0"}}
INDEX = "https://cdn.cboe.com/api/global/us_indices/daily_prices/{}_History.csv"
VX_NEW = "https://cdn.cboe.com/data/us/futures/market_statistics/historical_data/VX/VX_{:%Y-%m-%d}.csv"
VX_OLD = "https://cdn.cboe.com/resources/futures/archive/volume-and-price/CFE_{}{:%y}_VX.csv"

# key: (name, rule, option rolls a year)
OPTION_INDEXES = {
    "PUT": ("Sell S&P puts monthly", "Sell a 1-month at-the-money S&P 500 put every month, fully backed by T-bills.", 12),
    "WPUT": ("Sell S&P puts weekly", "Sell a 1-week at-the-money S&P 500 put every week, fully backed by T-bills.", 52),
    "BXM": ("Covered calls, at the money", "Own the S&P 500 and sell a 1-month at-the-money call every month.", 12),
    "BXY": ("Covered calls, 2% higher", "Own the S&P 500 and sell a 1-month call 2% above the price.", 12),
    "BXMD": ("Covered calls, 30 delta", "Own the S&P 500 and sell a 1-month call with roughly a 30% chance of paying out.", 12),
    "CLL": ("Collar", "Own the S&P 500, buy a put 5% below and sell a call 10% above.", 12),
    "PPUT": ("Buy put protection", "Own the S&P 500 and buy a put 5% below the price every month.", 12),
    "CNDR": ("Iron condor", "Sell an out-of-the-money S&P 500 put and call, buy further ones as protection, monthly.", 12),
    "BFLY": ("Iron butterfly", "Sell an at-the-money S&P 500 put and call, buy further ones as protection, monthly.", 12),
    "VXTH": ("S&P plus VIX calls", "Own the S&P 500 and spend up to 1% a month on VIX calls as crash insurance.", 12),
}
REAL_FUNDS = {
    "XYLD": ("Covered call fund (XYLD)", "Real fund: S&P 500 with monthly calls sold."),
    "QYLD": ("Nasdaq covered call fund (QYLD)", "Real fund: Nasdaq-100 with monthly calls sold."),
    "JEPI": ("Option income fund (JEPI)", "Real fund: calmer US stocks plus call selling."),
    "TAIL": ("Crash protection fund (TAIL)", "Real fund: Treasuries plus bought S&P 500 puts."),
    "DBMF": ("Trend-following futures fund (DBMF)", "Real fund: copies what trend-following futures funds hold."),
    "SVXY": ("Short VIX fund (SVXY)", "Real fund: bets against VIX futures. Cut its bet from 1x to 0.5x in February 2018."),
}
# Other ways to buy, through real funds: ticker: (group, name, rule)
OTHER_FUNDS = {
    "CWB": ("Convertible bonds", "Convertible bond fund (CWB)", "Real fund: company bonds that can be swapped for shares."),
    "ICVT": ("Convertible bonds", "Convertible bond fund (ICVT)", "Real fund: a second convertible bond fund, from a different company."),
    "PFF": ("Preferred stock", "Preferred stock fund (PFF)", "Real fund: shares that pay a set dividend, mostly from banks."),
    "PGX": ("Preferred stock", "Preferred stock fund (PGX)", "Real fund: a second preferred stock fund, from a different company."),
    "IPO": ("IPOs", "New IPO fund (IPO)", "Real fund: newly listed US companies, bought after they start trading."),
    "FPX": ("IPOs", "Larger IPO fund (FPX)", "Real fund: large, recently listed US companies, bought after they start trading."),
    "SH": ("Bets against the market", "Inverse S&P 500 fund (SH)", "Real fund: aims to move 1% up on a day the S&P 500 falls 1%."),
    "SDS": ("Bets against the market", "2x inverse S&P 500 fund (SDS)", "Real fund: aims to move 2% up on a day the S&P 500 falls 1%."),
    "PSQ": ("Bets against the market", "Inverse Nasdaq fund (PSQ)", "Real fund: aims to move 1% up on a day the Nasdaq-100 falls 1%."),
    "SQQQ": ("Bets against the market", "3x inverse Nasdaq fund (SQQQ)", "Real fund: aims to move 3% up on a day the Nasdaq-100 falls 1%."),
}
OPTION_FUNDS = ("xyld", "qyld", "jepi", "tail")
# fund used for returns: (futures price on Yahoo, dollars per point of the smallest contract, name, rolls a year)
FUTURES = {
    "SPY": ("ES=F", 5, "Micro S&P 500", 4), "QQQ": ("NQ=F", 2, "Micro Nasdaq-100", 4), "IWM": ("RTY=F", 5, "Micro Russell 2000", 4),
    "GLD": ("GC=F", 10, "Micro gold", 6), "SLV": ("SI=F", 1000, "Micro silver", 5), "CPER": ("HG=F", 2500, "Micro copper", 5),
    "USO": ("CL=F", 100, "Micro oil", 12), "UNG": ("NG=F", 1000, "Micro natural gas", 12),
    "IEF": ("ZN=F", 1000, "10-year Treasury", 4), "TLT": ("ZB=F", 1000, "30-year Treasury", 4),
    "FXE": ("6E=F", 12500, "Micro euro", 4), "FXY": ("6J=F", 1250000, "Micro yen", 4),
}
MARGIN = 0.10        # rough overnight margin as a share of contract value; quoted micro margins are about 7% to 10%
VIX_SHARE = 0.25     # VIX futures bet size, as a share of the account
VIX_TICK = 0.05      # cost per side for VIX futures, in points: one full tick


# ---------- data ----------
def option_index(ticker, refresh=False):
    if ticker == "PUT":  # Cboe's own file has a three-year hole, Yahoo's copy does not
        return fetch("^PUT", refresh)["close"]
    d = _cached(f"cboe_{ticker}.pkl", lambda: pd.read_csv(StringIO(_get(INDEX.format(ticker), **UA).text), index_col=0, parse_dates=True).iloc[:, 0], refresh)
    return d[~d.index.duplicated()]


def _vix_expiry(year, month):
    """30 days before the third Friday of the next month."""
    nxt = pd.Timestamp(year, month, 1) + pd.offsets.MonthBegin(1)
    friday = nxt + pd.Timedelta(days=(4 - nxt.weekday()) % 7 + 14)
    return friday - pd.Timedelta(days=30)


def vix_futures(refresh=False):
    """Settlement price of every monthly VIX contract: one row per day, one column per expiry."""
    def one(ym):
        due = _vix_expiry(*ym)
        code = "FGHJKMNQUVXZ"[ym[1] - 1]
        tries = [(due - pd.Timedelta(days=k), VX_NEW.format(due - pd.Timedelta(days=k))) for k in (0, 1)] if ym[0] >= 2013 else []
        for real_due, url in [*tries, (due, VX_OLD.format(code, due))]:
            r = requests.get(url, timeout=60, **UA)
            if r.ok and "Trade Date" in r.text[:300]:
                text = r.text[r.text.index("Trade Date"):]
                d = pd.read_csv(StringIO(text), index_col=False)
                s = pd.Series(pd.to_numeric(d["Settle"], errors="coerce").to_numpy(), index=pd.to_datetime(d["Trade Date"]))
                s = s[(s > 0) & ~s.index.duplicated()]
                return real_due, s * (0.1 if s.median() > 100 else 1)
        return due, None

    def make():
        last = pd.Timestamp.now() + pd.DateOffset(months=3)
        months = [(y, k) for y in range(2006, last.year + 1) for k in range(1, 13) if pd.Timestamp(y, k, 1) <= last]
        with ThreadPoolExecutor(8) as pool:
            return pd.concat({due: s for due, s in pool.map(one, months) if s is not None}, axis=1, sort=True)
    return _cached("vix_futures.pkl", make, refresh)


# ---------- futures simulator ----------
class Futures:
    def __init__(self, base, refresh=False):
        self.dates, self.rate = base.dates, base.rate
        names = list(FUTURES)
        with ThreadPoolExecutor(6) as pool:
            funds = dict(zip(names, pool.map(lambda t: fetch(t, refresh), names)))
            fut = dict(zip(names, pool.map(lambda t: fetch(FUTURES[t][0], refresh), names)))
        days = np.r_[0, np.diff(self.dates.to_numpy()).astype("timedelta64[D]").astype(int)]
        carry = self.rate.shift(1).fillna(0).to_numpy() * days / 365
        close, open_, value = {}, {}, {}
        for t in names:
            d = funds[t].reindex(self.dates)
            r = (d["adjclose"].pct_change(fill_method=None) - carry).where(d["adjclose"].notna() & d["adjclose"].shift().notna())
            close[t] = 100 * (1 + r.fillna(0)).cumprod().where(d["adjclose"].notna())
            open_[t] = close[t] * d["open"] / d["close"]
            value[t] = fut[t]["close"].reindex(self.dates).ffill(limit=10) * FUTURES[t][1]
        self.close, self.open, self.value = pd.DataFrame(close), pd.DataFrame(open_), pd.DataFrame(value)

    def run(self, targets, start, end=None, capital=config.CAPITAL, cost_bps=config.COST_BPS, whole=False, contracts=False):
        """targets: signed exposure as a share of the account (or a number of contracts), decided at the close.
        Blank rows mean no change. Orders fill at the next open. The account's cash earns the T-bill rate."""
        names = list(targets.columns)
        tg = targets.shift(1).to_numpy(float)
        C, O, V = (x[names].to_numpy() for x in (self.close.ffill(), self.open.ffill(), self.value.ffill()))
        rolls = np.array([FUTURES[t][3] for t in names]) * 2 * cost_bps / 1e4 / 252
        i0 = self.dates.searchsorted(pd.Timestamp(start))
        i1 = self.dates.searchsorted(pd.Timestamp(end), side="right") if end else len(self.dates)
        days = np.r_[0, np.diff(self.dates.to_numpy()).astype("timedelta64[D]").astype(int)]
        first = targets.shift(1).ffill().to_numpy(float)[i0]
        rate, c = self.rate.to_numpy(), cost_bps / 1e4
        eq, u = float(capital), np.zeros(len(names))
        live, done, curve, gross, calls = {}, [], [], [], 0
        margin_peak = 0.0

        def close_out(j, i, price):
            t = live.pop(j)
            done.append({**t, "exit_date": self.dates[i], "exit_price": price, "status": "closed"})

        for i in range(i0, i1):
            if i > i0:
                eq += eq * rate[i - 1] * days[i] / 365
                move = u * np.nan_to_num(O[i] - C[i - 1])
                eq += move.sum()
                for j in live:
                    live[j]["profit"] += move[j]
            want = first if i == i0 else tg[i]
            for j in np.flatnonzero(~np.isnan(want) & ~np.isnan(O[i]) & ~np.isnan(V[max(i - 1, 0)])):
                unit = V[max(i - 1, 0), j]
                n = want[j] if contracts else want[j] * eq / unit
                n = np.round(n) if whole else n
                new = n * unit / O[i, j]
                if new and np.sign(new) == np.sign(u[j]) and (abs(new - u[j]) * O[i, j] < 0.001 * eq or (contracts and n == want[j])):
                    continue
                fee = abs(new - u[j]) * O[i, j] * c
                eq -= fee
                if u[j] and np.sign(new) != np.sign(u[j]):
                    live[j]["profit"] -= abs(u[j]) * O[i, j] * c
                    fee -= abs(u[j]) * O[i, j] * c
                    close_out(j, i, O[i, j])
                if new and j not in live:
                    live[j] = {"ticker": FUTURES[names[j]][2], "direction": "long" if new > 0 else "short", "entry_date": self.dates[i],
                               "entry_price": O[i, j], "capital_in": 0.0, "profit": 0.0}
                if new:
                    live[j]["profit"] -= fee
                    live[j]["capital_in"] = max(live[j]["capital_in"], abs(new) * O[i, j])
                u[j] = new
            move = u * np.nan_to_num(C[i] - O[i]) - np.abs(u) * np.nan_to_num(C[i]) * rolls
            eq += move.sum()
            for j in live:
                live[j]["profit"] += move[j]
            exposure = np.nansum(np.abs(u) * C[i])
            margin_peak = max(margin_peak, exposure * MARGIN / eq if eq > 0 else 9)
            if exposure * MARGIN > eq:  # margin call: the broker closes everything
                calls += 1
                eq -= exposure * c
                for j in list(live):
                    live[j]["profit"] -= abs(u[j]) * C[i, j] * c
                    close_out(j, i, C[i, j])
                u[:] = 0
            gross.append(exposure / eq if eq > 0 else np.nan)
            curve.append(eq)
        for j, t in live.items():
            done.append({**t, "exit_date": self.dates[i1 - 1], "exit_price": C[i1 - 1, j], "status": "still open"})
        trades = pd.DataFrame(done, columns=["ticker", "direction", "entry_date", "exit_date", "entry_price", "exit_price", "capital_in", "profit", "status"])
        trades["return_pct"] = 100 * trades.profit / trades.capital_in
        info = {"exposure": float(np.nanmean(gross)), "margin_calls": calls, "margin_peak_pct": 100 * margin_peak}
        return pd.Series(curve, index=self.dates[i0:i1]), trades.sort_values("entry_date", kind="stable"), info

    # ----- rules -----
    def _risk(self):
        vol = self.close.pct_change(fill_method=None).rolling(60).std() * np.sqrt(252)
        return (0.40 / vol).div(vol.notna().sum(axis=1), axis=0)

    def trend(self):
        """Moskowitz, Ooi & Pedersen (2012): long what rose over 12 months, short what fell, 40% risk each over N markets."""
        when = _month_ends(self.dates)
        sign = np.sign(self.close / self.close.shift(252) - 1)
        return (sign * self._risk()).where(when, np.nan)

    def turtle(self):
        """55-day breakouts in either direction, out at the 20-day extreme the other way."""
        c, risk = self.close, self._risk().to_numpy()
        up, dn = c > c.rolling(55).max().shift(1), c < c.rolling(55).min().shift(1)
        xl, xs = c < c.rolling(20).min().shift(1), c > c.rolling(20).max().shift(1)
        up, dn, xl, xs = (x.to_numpy() for x in (up, dn, xl, xs))
        out, pos = np.full(c.shape, np.nan), np.zeros(c.shape[1])
        for i in range(len(c)):
            for j in range(c.shape[1]):
                new = 0 if (pos[j] > 0 and xl[i, j]) or (pos[j] < 0 and xs[i, j]) else pos[j]
                new = 1 if up[i, j] else -1 if dn[i, j] else new
                if new != pos[j] and (new == 0 or np.isfinite(risk[i, j])):
                    out[i, j], pos[j] = new * (risk[i, j] if new else 0), new
        return pd.DataFrame(out, c.index, c.columns)

    def sp500(self, size, filtered=False):
        """A fixed exposure (or contract count) in S&P futures, optionally only above the 200-day average."""
        c = self.close["SPY"]
        on = pd.Series(1.0, c.index)
        if filtered:
            on = (c > c.rolling(200).mean()).astype(float)
        w = on * size
        return w.where(_month_ends(self.dates) | w.ne(w.shift())).to_frame("SPY")


def _month_ends(dates):
    from .strategies import month_ends
    return month_ends(dates)


def vix_roll(table, vix, rate, start, end=None, capital=config.CAPITAL, both=False, share=VIX_SHARE):
    """Simon & Campasano (2014), without their stock hedge: short the front VIX future when it sits well above the VIX
    (it tends to slide down), and optionally buy it when it sits well below. Signals trade one day later."""
    t = table.loc[pd.Timestamp(start) - pd.Timedelta(days=40):end]
    dates, dues = t.index, t.columns
    left = np.array([[np.busday_count(d.date(), e.date()) for e in dues] for d in dates])
    px, spot, r = t.to_numpy(), vix.reindex(dates).ffill().to_numpy(), rate.reindex(dates).ffill().to_numpy()
    eq, side, col, units, plan = float(capital), 0, None, 0.0, (0, None)
    curve, trades, live = {}, [], None
    for i in range(1, len(dates)):
        if dates[i] < pd.Timestamp(start):
            continue
        eq += eq * r[i - 1] * (dates[i] - dates[i - 1]).days / 365
        if side:
            gain = units * (px[i, col] - px[i - 1, col])
            if np.isfinite(gain):
                eq, live["profit"] = eq + gain, live["profit"] + gain
        ok = [j for j in np.flatnonzero(left[i - 1] >= 10) if np.isfinite(px[i - 1, j]) and np.isfinite(px[i, j])]
        front = min(ok, key=lambda j: left[i - 1, j]) if ok else None
        want = side
        if front is not None:
            slope = (px[i - 1, front] - spot[i - 1]) / left[i - 1, front]
            if side == -1 and slope < 0.05 or side == 1 and slope > -0.05:
                want = 0
            if want == 0:
                want = -1 if slope > 0.10 else 1 if both and slope < -0.10 else 0
        if side and (want != side or front != col):
            fee = abs(units) * VIX_TICK
            eq, live["profit"] = eq - fee, live["profit"] - fee
            trades.append({**live, "exit_date": dates[i], "exit_price": px[i, col], "status": "closed"})
            side = 0
        if want and not side and front is not None and eq > 0:
            side, col, units = want, front, want * share * eq / px[i, front]
            fee = abs(units) * VIX_TICK
            eq -= fee
            live = {"ticker": f"VIX {dues[col]:%b %Y}", "direction": "long" if want > 0 else "short", "entry_date": dates[i],
                    "entry_price": px[i, col], "capital_in": share * eq, "profit": -fee}
        curve[dates[i]] = eq = max(eq, 0.0)
    if side:
        trades.append({**live, "exit_date": dates[-1], "exit_price": px[-1, col], "status": "still open"})
    d = pd.DataFrame(trades)
    d["return_pct"] = 100 * d.profit / d.capital_in
    return pd.Series(curve), d, {"exposure": np.nan, "margin_calls": 0, "margin_peak_pct": np.nan}


def index_curve(level, start, end, capital, rolls, cost_bps):
    """A paper index bought with the whole account, less our cost each time the option is replaced."""
    s = level.loc[start:end].dropna()
    drag = (1 - cost_bps / 1e4) ** (rolls * np.arange(len(s)) / 252)
    return capital * s / s.iloc[0] * drag * (1 - cost_bps / 1e4)


# ---------- evaluation ----------
WINDOWS = {"": (config.HOLDOUT_START, None), "early_": (None, "2016-12-31")}
CRASHES = {"2008 crash": ("2007-10-09", "2009-03-09"), "Feb 2018": ("2018-01-26", "2018-02-08"), "2020 crash": ("2020-02-19", "2020-03-23"), "2022": ("2022-01-03", "2022-10-12")}
CASES = [  # key, name, rule, kind, first usable day, function of (futures, vix table, vix) giving (start, end) -> curve, trades, info
    ("sp_2x", "S&P futures at 2x", "Hold twice the account in S&P 500 futures, reset monthly.", "modelled futures", "2000-01-03", lambda F, a, b, k: F.run(F.sp500(2), a, b, **k)),
    ("sp_2x_trend", "S&P futures at 2x above the 200-day", "The same, but only while the S&P 500 is above its 200-day average.", "modelled futures", "2000-01-03", lambda F, a, b, k: F.run(F.sp500(2, True), a, b, **k)),
    ("trend", "Trend following, 12 markets", "Each month go long what rose over 12 months and short what fell: stocks, bonds, gold, silver, copper, oil, gas, euro, yen.", "modelled futures", "2008-07-01", lambda F, a, b, k: F.run(F.trend(), a, b, **k)),
    ("turtle", "Turtle breakouts, 12 markets", "Go long at a 55-day high and short at a 55-day low, out at the opposite 20-day extreme.", "modelled futures", "2008-07-01", lambda F, a, b, k: F.run(F.turtle(), a, b, **k)),
]


def summarise(curve, rate, capital):
    from .report import metrics
    from types import SimpleNamespace
    blank = pd.DataFrame({"status": [], "profit": []})
    m = metrics(SimpleNamespace(equity=curve, trades=blank, orders=0, costs=0, exposure=0), rate, capital)
    return {k: m[k] for k in ("final", "profit", "return_pct", "cagr_pct", "max_drawdown_pct", "sharpe")}


def evaluate(base, capital=config.CAPITAL, cost=config.COST_BPS, end=None, refresh=False):
    from .report import edge_t, hold
    F, table, vix = Futures(base, refresh), vix_futures(refresh), base.close["^VIX"]
    money = {"capital": capital, "cost_bps": cost}
    jobs = []
    for key, (name, rule, rolls) in OPTION_INDEXES.items():
        level = option_index(key, refresh)
        first = max(level.index[0], pd.Timestamp("2000-01-03"))
        jobs.append((key.lower(), name, rule, "options index", first,
                     lambda a, b, level=level, rolls=rolls: (index_curve(level, a, b, capital, rolls, cost), None, {"rolls": rolls})))
    for key, name, rule, kind, first, f in CASES:
        jobs.append((key, name, rule, kind, pd.Timestamp(first), lambda a, b, f=f: f(F, a, b, money)))
    for both, key, name, rule in ((False, "vix_short", "Short VIX futures", "Short the next VIX future when it sits well above the VIX. Bet size 25% of the account."),
                                  (True, "vix_both", "Short or long VIX futures", "The same, and buy VIX futures when they sit well below the VIX.")):
        jobs.append((key, name, rule, "real futures prices", pd.Timestamp("2007-01-03"),
                     lambda a, b, both=both: vix_roll(table, vix, base.rate, a, b, capital, both)))
    for t, (name, rule) in (REAL_FUNDS | {t: v[1:] for t, v in OTHER_FUNDS.items()}).items():
        level = fetch(t, refresh)["adjclose"]
        jobs.append((t.lower(), name, rule, "real fund", level.index[0], lambda a, b, level=level: (index_curve(level, a, b, capital, 0, cost), None, {})))

    rows, logs, curves = [], {}, {}
    for key, name, rule, kind, first, run in jobs:
        row = {"key": key, "strategy": name, "rule": rule, "kind": kind, "capital": capital}
        for tag, (a, b) in WINDOWS.items():
            a = first if a is None else max(pd.Timestamp(a), first)
            b = b or end
            if b and a > pd.Timestamp(b) - pd.Timedelta(days=700):
                continue
            curve, trades, info = run(a, b)
            spy = hold(base, curve.index[0], curve.index[-1], capital, cost).equity
            s = summarise(curve, base.rate, capital)
            row |= {f"{tag}start": curve.index[0].date(), f"{tag}end": curve.index[-1].date(), **{tag + k: v for k, v in s.items()},
                    f"{tag}spy_profit": spy.iloc[-1] - capital, f"{tag}spy_max_drawdown_pct": 100 * (spy / spy.cummax() - 1).min()}
            for crash, (x, y) in CRASHES.items():
                c = curve.loc[x:y]
                if len(c) > 5 and (c.index[0] - pd.Timestamp(x)).days < 5 and (pd.Timestamp(y) - c.index[-1]).days < 5:
                    row[crash] = 100 * (c.iloc[-1] / c.iloc[0] - 1)
            if tag == "":
                row["spy_sharpe"] = summarise(spy, base.rate, capital)["sharpe"]
                row["edge_t"] = edge_t(curve, spy)
                row["trades"] = len(trades) if trades is not None else round(info["rolls"] * len(curve) / 252) if "rolls" in info else 1
                row |= {k: info.get(k, np.nan) for k in ("exposure", "margin_calls", "margin_peak_pct")}
                row["verdict"] = "Worked" if s["profit"] > row["spy_profit"] else "Made money, lost to buy and hold" if s["profit"] > 0 else "Lost money"
                curves[key] = curve
                if trades is not None:
                    logs[key] = trades
        rows.append(row)

    # What a real account could do with whole contracts
    sizes, trend = [], F.trend()
    for cash in (10_000, 25_000, 50_000, 100_000, 250_000, 1_000_000):
        curve, trades, info = F.run(trend, config.HOLDOUT_START, end, cash, cost, whole=True)
        s = summarise(curve, base.rate, cash)
        sizes.append({"account": cash, "return_pct": s["return_pct"], "max_drawdown_pct": s["max_drawdown_pct"],
                      "markets_traded": trades.ticker.nunique(), "margin_calls": info["margin_calls"], "margin_peak_pct": info["margin_peak_pct"]})
    one = []
    for name, filtered in (("Hold 1 Micro S&P contract", False), ("1 contract, only above the 200-day average", True)):
        curve, trades, info = F.run(F.sp500(1, filtered), "2019-05-06", end, capital, cost, contracts=True)
        spy = hold(base, "2019-05-06", end, capital, cost).equity
        one.append({"name": name, **summarise(curve, base.rate, capital), "trades": len(trades), "spy_profit": spy.iloc[-1] - capital,
                    "spy_drawdown": 100 * (spy / spy.cummax() - 1).min(), **info})
    now = F.value.ffill().iloc[-1]
    extra = {"sizes": pd.DataFrame(sizes), "one": pd.DataFrame(one), "contracts": now, "spy": base.close["SPY"].iloc[-1],
             "vix": table.iloc[-1].dropna().iloc[0], "spy_level_date": base.dates[-1].date()}
    for row in rows:
        k = row["key"]
        row["group"] = "fund" if k.upper() in OTHER_FUNDS else "options" if row["kind"] == "options index" or k in OPTION_FUNDS else "futures"
    return pd.DataFrame(rows).set_index("key"), logs, curves, extra


def section(d, x, capital):
    """The futures and options part of RESULTS.md."""
    from .report import money, table
    pct = lambda v: "n/a" if pd.isna(v) else f"{v:.0f}%"
    d = d[d.group != "fund"].sort_values("profit", ascending=False)
    opt, fut = d[d.group == "options"], d[d.group == "futures"]
    head = ["Strategy", "Data", "From", "Capital in", "Profit", "SPY profit", "Worst drop", "SPY worst drop", "Sharpe", "SPY Sharpe", "Trades"]

    def row(k, r):
        name = f"[{r.strategy}](results/trades_futures/{k}.csv)" if r.kind in ("modelled futures", "real futures prices") else r.strategy
        return [name, r.kind, str(r.start.year), money(r.capital), f"**{money(r.profit)}**", money(r.spy_profit), pct(r.max_drawdown_pct),
                pct(r.spy_max_drawdown_pct), f"{r.sharpe:.2f}", f"{r.spy_sharpe:.2f}", f"{r.trades:,}"]
    crash = lambda s: table(s, ["Strategy", *CRASHES], lambda k, r: [r.strategy, *[pct(r[c]) for c in CRASHES]])
    old = d.dropna(subset=["early_profit"]).sort_values("early_sharpe", ascending=False)
    won = lambda s: int((s.verdict == "Worked").sum())
    better = d[d.sharpe.round(2) > d.spy_sharpe.round(2)]
    c = x["contracts"]
    return ["## Futures and options", "",
            f"**Options: {won(opt)} of {len(opt)} beat holding SPY. Futures: {won(fut)} of {len(fut)}.** "
            f"The futures winners both hold S&P futures with borrowed exposure, so they win in a rising market and fall harder in a crash. "
            f"Better return per unit of risk (Sharpe) than SPY over the same dates: {', '.join(better.strategy) if len(better) else 'none'}.", "",
            "### Options", "", table(opt, head, row), "",
            "### Futures", "", table(fut, head, row), "",
            "For option indexes, trades counts how many times the option was replaced. A real fund is one purchase.", "",
            "### What happened in crashes", "", crash(d), "",
            f"### Is {money(capital)} enough?", "",
            f"- **Selling SPY puts or covered calls: no.** One contract covers 100 shares, about {money(100 * x['spy'])} at today's price. A fund such as XYLD is the small-account route.",
            f"- **One Micro S&P future: only just.** It controls about {money(c['SPY'])} of stock, {c['SPY'] / capital:.1f} times a {money(capital)} account, so a 10% market fall would lose about {money(c['SPY'] / 10)}.",
            "- **Trend following across 12 markets: no.** With whole contracts, small accounts can only hold a few of them:", "",
            table(x["sizes"].set_index("account"), ["Account", "Markets it could trade", "Return since 2017", "Worst drop", "Peak margin used"],
                  lambda k, r: [money(k), f"{r.markets_traded:.0f} of {len(FUTURES)}", pct(r.return_pct), pct(r.max_drawdown_pct), pct(r.margin_peak_pct)]), "",
            f"One Micro S&P contract in a {money(capital)} account, from its launch in May 2019:", "",
            table(x["one"].set_index("name"), ["Plan", "Profit", "SPY profit", "Worst drop", "SPY worst drop", "Trades"],
                  lambda k, r: [k, money(r.profit), money(r.spy_profit), pct(r.max_drawdown_pct), pct(r.spy_drawdown), f"{r.trades:.0f}"]), "",
            "The contract was about 1.5 times the account in 2019. Starting today it would be more than twice that leverage, so do not expect the same worst drop.", "",
            "### Before 2017", "",
            table(old, ["Strategy", "From", "Profit", "SPY profit", "Worst drop", "SPY worst drop", "Sharpe"],
                  lambda k, r: [r.strategy, str(r.early_start.year), money(r.early_profit), money(r.early_spy_profit), pct(r.early_max_drawdown_pct),
                                pct(r.early_spy_max_drawdown_pct), f"{r.early_sharpe:.2f}"]), "",
            "### How real is this data?", "",
            "- **Options index:** Cboe's own strategy indexes. They use real traded option prices and include dividends, but they are paper portfolios with no fees. We subtract the same trading cost as elsewhere each time the option is replaced. Values from before an index launched were back-filled by Cboe.",
            "- **Modelled futures:** fund returns minus the T-bill rate, which is close to what a futures contract earns. For the S&P 500 this matched real futures month by month (0.997 correlation). Oil and gas use funds that hold futures, so their rolling losses are included. We charge for every roll, and position sizes use each contract's real dollar value.",
            f"- **Real futures prices:** daily settlement prices of every VIX contract from Cboe, with one full tick ({VIX_TICK}) of cost per side. The one-tenth-size Mini VIX future only began in 2020, so a small account could not have traded this before then.",
            f"- Margin is assumed to be {MARGIN:.0%} of contract value. Brokers can raise it without notice, usually during a crash.", "",
            "**Not tested:** options on single stocks, same-day (0DTE) options, the wheel, spreads around earnings, and anything else that needs years of historical option quotes. "
            "The one free source we found, DoltHub, had no SPY quotes on the 2019 days we checked, and its public query service was too slow to run full tests on. Strategies based on the gap between futures months are also untested, except for VIX.", ""]


def other_section(d):
    """Convertibles, preferred stock, IPOs and inverse funds, for RESULTS.md."""
    from .report import money, table
    pct = lambda v: "n/a" if pd.isna(v) else f"{v:.0f}%"
    d = d[d.group == "fund"]
    of = d.index.map(lambda k: OTHER_FUNDS[k.upper()][0])
    won = d[d.verdict == "Worked"]
    out = ["## Convertibles, preferred stock, IPOs and inverse funds", "",
           f"**{len(won)} of {len(d)} beat holding SPY over the same dates{': ' + ', '.join(won.strategy) if len(won) else ''}.** "
           "These are real funds, so their fees are included. Each is bought once with $10,000 and held, with dividends reinvested.", ""]
    for group in dict.fromkeys(v[0] for v in OTHER_FUNDS.values()):
        out += [f"### {group}", "", table(d[of == group], ["Fund", "Bought", "Profit", "SPY profit", "Worst drop", "SPY worst drop", "Sharpe", "SPY Sharpe", "Result"],
                lambda k, r: [r.strategy, str(r.start), f"**{money(r.profit)}**", money(r.spy_profit), pct(r.max_drawdown_pct), pct(r.spy_max_drawdown_pct),
                              f"{r.sharpe:.2f}", f"{r.spy_sharpe:.2f}", r.verdict]), ""]
    old = d.dropna(subset=["early_profit"])
    return out + [
        "### In crashes", "", table(d, ["Fund", *CRASHES], lambda k, r: [r.strategy, *[pct(r[c]) for c in CRASHES]]), "",
        "### From each fund's launch to the end of 2016", "",
        table(old, ["Fund", "From", "Profit", "SPY profit", "Worst drop", "SPY worst drop"],
              lambda k, r: [r.strategy, str(r.early_start), money(r.early_profit), money(r.early_spy_profit), pct(r.early_max_drawdown_pct), pct(r.early_spy_max_drawdown_pct)]), "",
        "### What this does not show", "",
        "- **Buying an IPO at its offering price.** These funds buy after trading starts. Professor Jay Ritter's [study of 9,253 US IPOs from 1980 to 2024](https://site.warrington.ufl.edu/ritter/files/IPOs-long-run-returns-on-IPOs.pdf) "
        "found an average first-day gain of 18.9% over the offering price. Bought at the first day's close instead, they trailed the overall market by an average of 20.5 points over the next three years. "
        "Ordinary buyers often cannot get shares at the offering price, especially in the popular ones.",
        "- **Short-term bets against the market.** Inverse funds reset every day, so over months they drift away from the exact opposite of the market. We only test buying and holding them.",
        "- **Picking single convertibles or preferred shares.** We found no free price history for those.", ""]
