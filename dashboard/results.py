"""Reads what the backtester already wrote (RESULTS.md and results/). Never writes there."""
from pathlib import Path
import hashlib
import re

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results"
WORKED, PROFIT, LOST = "worked", "less", "lost"


def clean(v):
    """Make a value safe for JSON: blanks become None."""
    if pd.isna(v):
        return None
    return v.item() if hasattr(v, "item") else v


def rows(df):
    return [{k: clean(v) for k, v in r.items()} for r in df.to_dict("records")]


def outcome(profit, *benchmarks):
    if profit > max(benchmarks):
        return WORKED
    return PROFIT if profit > 0 else LOST


def rules():
    """The rule, tickers and source of each strategy, from the "The rules" table in RESULTS.md."""
    out, inside = {}, False
    for line in (ROOT / "RESULTS.md").read_text().splitlines():
        if line.startswith("## "):
            inside = line.strip() == "## The rules"
        elif inside and line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) == 4 and cells[0] != "Strategy" and not cells[0].startswith("--"):
                link = re.fullmatch(r"\[link\]\((https?://\S+)\)", cells[3])
                out[cells[0]] = {"rule": cells[1], "universe": cells[2], "source": link[1] if link else cells[3]}
    return out


def risk(values, capital):
    """Worst fall from a high, and how much a typical year swings, both in percent."""
    v = pd.concat([pd.Series([capital]), values], ignore_index=True)
    return {"drop": 100 * float((v / v.cummax() - 1).min()), "swing": 100 * float(v.pct_change().std() * 252 ** 0.5)}


def _single(name, known, daily=None):
    """summary.csv or earlier_period.csv, one row per strategy."""
    out = []
    for r in rows(pd.read_csv(OUT / name)):
        benches = [r["spy_profit"]] + [r[k] for k in ("same_stocks_profit",) if r.get(k) is not None]
        about = known.get(r["strategy"], {})
        out.append({
            "swing": risk(daily[r["key"]].dropna(), r["capital"])["swing"] if daily is not None and r["key"] in daily else None,
            "leverage": r["avg_invested_pct"] > 100.5 or bool(re.search(r"\b[23]x\b", f"{r['strategy']} {about.get('universe')}")), "spySharpe": r["spy_sharpe"],
            "key": r["key"], "kind": "news" if r["news"] else "price", "name": r["strategy"],
            "from": r["start"], "to": r["end"], "capital": r["capital"], "profit": r["profit"], "final": r["final"],
            "spy": r["spy_profit"], "sameStocks": r.get("same_stocks_profit"), "trades": r["trades"], "win": r["win_rate_pct"],
            "yearly": r["cagr_pct"], "drop": r["max_drawdown_pct"], "sharpe": r["sharpe"], "t": r["edge_t"],
            "early": r.get("early_verdict"), "outcome": outcome(r["profit"], *benches), **about,
        })
    return out


def _mixes(base):
    """with_news.csv: a strategy that only acts while the news agrees."""
    path = OUT / "with_news.csv"
    if not path.exists():
        return []
    first = base[0]
    out = []
    for r in rows(pd.read_csv(path)):
        parent = next((b for b in base if b["key"] == r["base"]), first)
        out.append({
            "key": r["key"], "kind": "mix", "name": r["strategy"], "newsRule": r["news_rule"], "base": r["base"],
            "from": parent["from"], "to": parent["to"], "capital": r["capital"], "profit": r["full_profit"],
            "final": r["capital"] + r["full_profit"], "spy": r["full_spy_profit"], "noNews": r["full_no_news_profit"],
            "trades": r["trades"], "win": None, "yearly": None, "drop": r["max_drawdown_pct"], "sharpe": r["sharpe"],
            "t": r["full_edge_t"], "swing": None, "leverage": parent["leverage"], "outcome": outcome(r["full_profit"], r["full_spy_profit"]),
            "rule": parent.get("rule"), "universe": parent.get("universe"), "source": parent.get("source"),
            "chosen": bool(r["chosen"]),
            "periods": [{"label": label, "profit": r[f"{w}_profit"], "noNews": r[f"{w}_no_news_profit"], "spy": r[f"{w}_spy_profit"]}
                        for w, label in (("before_2017", "Before 2017"), ("choose", "2017 to 2021"), ("check", "2022 onwards"))
                        if r.get(f"{w}_profit") is not None],
        })
    return out


FUTURES = ("Futures and options", "futures", "options")   # group names that are not plain funds


def _futures(early=False):
    """futures_options.csv: tests of options and futures. `data` says how real the prices behind each one are."""
    path, daily = OUT / "futures_options.csv", OUT / "futures_options_daily.csv"
    if not path.exists():
        return []
    values, out, p = pd.read_csv(daily, index_col="date") if daily.exists() else {}, [], "early_" if early else ""
    for r in rows(pd.read_csv(path)):
        if r[f"{p}profit"] is None:
            continue
        done = trades(r["key"], None)["rows"]
        done = [t["profit"] > 0 for t in done if t["status"] == "closed"]
        out.append({
            "key": r["key"], "kind": "deriv" if r.get("group", FUTURES[0]) in FUTURES else "fund", "group": r.get("group"), "name": r["strategy"], "rule": r["rule"], "data": r["kind"], "capital": r["capital"],
            "from": r[f"{p}start"], "to": r[f"{p}end"], "profit": r[f"{p}profit"], "final": r[f"{p}final"], "spy": r[f"{p}spy_profit"], "sameStocks": None,
            "drop": r[f"{p}max_drawdown_pct"], "sharpe": r[f"{p}sharpe"], "yearly": r[f"{p}cagr_pct"], "t": None if early else r["edge_t"],
            "trades": None if early else r["trades"], "win": 100 * sum(done) / len(done) if done and not early else None,
            "swing": risk(values[r["key"]].dropna(), r["capital"])["swing"] if not early and r["key"] in values else None,
            "leverage": (r["exposure"] or 0) > 1.005 or bool(re.search(r"\b[23]x\b", r["strategy"])), "outcome": outcome(r[f"{p}profit"], r[f"{p}spy_profit"]),
        })
    return out


def load():
    known = rules()
    now = _single("summary.csv", known, pd.read_csv(OUT / "daily_account_values.csv", index_col="date"))
    # A mix trades a different number of times to its parent, so work its win rate out from its own trade list.
    mixes = _mixes(now)
    for m in mixes:
        path = OUT / "trades_with_news" / f"{m['key']}.csv"
        if path.exists():
            t = pd.read_csv(path, usecols=["profit", "status"])
            done = t[t.status == "closed"]
            m["win"] = 100 * float((done.profit > 0).mean()) if len(done) else None
    early = OUT / "earlier_period.csv"
    broad, borrow = OUT / "all_us_stocks.csv", OUT / "borrowing_every_start.csv"
    return {
        "version": version(), "now": now + mixes + _futures(),
        "early": (_single(early.name, known) if early.exists() else []) + _futures(True),
        "borrow": rows(pd.read_csv(borrow)) if borrow.exists() else [],
        "broad": rows(pd.read_csv(broad)) if broad.exists() else [],
        "single": single_stocks(),
    }


def single_stocks():
    """Each timing rule tried on one stock at a time: totals, one row per rule, and every rule for each stock."""
    d, by_rule = _table("single_stocks.csv"), _table("single_stocks_by_rule.csv")
    if d is None or by_rule is None:
        return None
    by_rule = by_rule.sort_values("beat_hold", ascending=False, kind="stable")
    order = {k: i for i, k in enumerate(by_rule.rule)}
    stocks = {}
    for t, g in d.groupby("ticker"):
        g = g.sort_values("rule", key=lambda s: s.map(order))
        one = g.iloc[0]
        stocks[t] = {"from": one.start, "hold": float(one.hold_profit), "holdDrop": float(one.hold_max_drawdown_pct),
                     "rules": [[order[r.rule], round(r.profit), round(r.max_drawdown_pct, 1), int(r.trades), bool(r.beat_hold)] for r in g.itertuples()]}
    again = re.search(r"S&P futures at 2x, to (\d+)%", (ROOT / "RESULTS.md").read_text())   # only written down there
    return {"tests": len(d), "beat": int(d.beat_hold.sum()), "beatTax": int((d.after_tax_profit > d.hold_after_tax_profit).sum()),
            "capital": float(d.capital.iloc[0]), "to": d.end.max(), "allTests": int(d.tests_counted.max()),
            "bestLuck": float(d.luck_all_tests_pct.min()), "mainLuck": int(again[1]) if again else None,
            "wonBoth": [int(by_rule.winners_that_also_won_early.sum()), int(by_rule.winners_with_early.sum())],
            "rules": rows(by_rule[["strategy", "stocks", "beat_hold", "beat_hold_after_tax", "smaller_drop", "median_profit", "median_hold_profit", "early_beat_hold", "early_stocks"]]),
            "by": stocks}


def version():
    """Changes whenever the backtester rewrites its output."""
    files = [ROOT / "RESULTS.md", *sorted(OUT.glob("*.csv"))]
    return hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()[:16]


def trades(key, limit=200):
    """Newest trades first. `key` must already have been checked against load()."""
    path = next((p for d in ("trades_with_news", "trades", "trades_futures") if (p := OUT / d / f"{key}.csv").exists()), None)
    if not path:
        return {"total": 0, "rows": []}
    t = pd.read_csv(path)
    return {"total": len(t), "rows": rows(t.iloc[::-1][:limit])}


def still_open(key):
    """Tickers a strategy held on the last day of the backtest."""
    path = OUT / "trades" / f"{key}.csv"
    if not path.exists():
        return []
    t = pd.read_csv(path)
    return sorted(t[t.status == "still open"].ticker.unique())


def daily():
    """Account value after every close for each strategy that has one, starting from its capital."""
    files = [OUT / n for n in ("daily_account_values.csv", "with_news_daily.csv", "futures_options_daily.csv")]
    return {k: d[k].dropna() for f in files if f.exists() for d in [pd.read_csv(f, index_col="date")] for k in d}


def _table(name):
    path = OUT / name
    return pd.read_csv(path) if path.exists() else None


def taxes():
    """key: (what $1 put in once and $1 a month end as after tax, here and in SPY on the same dates, smallest account)."""
    d = _table("after_tax.csv")
    if d is None:
        return {}
    d["once"], d["month"] = d.after_tax_final_start / d.capital, d.after_tax_final_monthly / d.monthly
    spy = {(r.start, r.end): r for r in d[d.key == "SPY"].itertuples()}
    out = {}
    for r in d[d.key != "SPY"].itertuples():
        other = spy.get((r.start, r.end))
        known = other is not None and pd.notna(r.once) and pd.notna(r.month)
        out[r.key] = ({"start": r.once, "month": r.month, "spyStart": other.once, "spyMonth": other.month} if known else None,
                      None if pd.isna(r.min_amount) else float(r.min_amount))
    return out


def luck():
    """key: chance in percent that a strategy with no real edge would look this good, alone and allowing for every test."""
    d = _table("luck.csv")
    return {} if d is None else {r.key: {"alone": float(r.luck_pct), "all": float(r.luck_all_tests_pct), "tests": int(r.tests_counted),
                                         "beta": float(r.beta)} for r in d.itertuples()}


def weekly(s):
    """About one value a week, plus the last day."""
    return s.iloc[sorted({*range(0, len(s), 5), len(s) - 1})]


def deposits(s):
    """What $1 added every month is worth on each day. It goes in at the close of each month's first trading day,
    from the month after the start. Buying costs on each deposit (about 0.05%) are left out. Also returns how many there were."""
    month = s.index.str[:7]
    first = (month != month.to_series().shift().to_numpy()) & (month != month[0])
    bought = (first / s).cumsum()   # units of the account each $1 buys
    return bought * s, int(first.sum())
