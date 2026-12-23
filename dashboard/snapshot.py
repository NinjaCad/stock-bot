"""Puts together what each page of the dashboard shows. build_site.py saves the answers as files."""
import json
import time

import numpy as np
import pandas as pd

import feeds
import paper
import paper_rules
import results
import signals

INDEXES = [("SPY", "S&P 500 fund"), ("QQQ", "Nasdaq 100 fund"), ("DIA", "Dow 30 fund"), ("^VIX", "Fear index (VIX)"), ("^TNX", "10-year Treasury yield")]
LIVE = ("price", "news")   # kinds with rules that can be worked out live


def read_signals():
    try:
        return json.loads(signals.OUT.read_text())
    except (OSError, ValueError):
        return None


def position(key, sig, now):
    """What a strategy holds at this moment, and the next change already decided."""
    steps = (sig or {}).get("strategies", {}).get(key)
    if not steps:
        return None
    past, ahead = [s for s in steps if s["at"] <= now], [s for s in steps if s["at"] > now]
    if not past:
        return None
    return {"weights": past[-1]["weights"], "since": past[-1]["at"], "next": ahead[0] if ahead else None}


def day_line(weights, quotes, clock):
    """A strategy's approximate move today at each time: its target weights times each holding's move."""
    if any(t not in quotes for t in weights):
        return None
    total = [0.0] * len(clock)
    for t, w in weights.items():
        q, i, last = quotes[t], 0, quotes[t]["before"]
        for n, when in enumerate(clock):
            while i < len(q["points"]) and q["points"][i][0] <= when:
                last, i = q["points"][i][1], i + 1
            total[n] += w * 100 * (last / q["before"] - 1)
    return [[a, round(b, 4)] for a, b in zip(clock, total)]


def live(found, error=None):
    now, sig = time.time(), read_signals()
    leaders = sorted((s for s in found["now"] if s["kind"] in LIVE and s["outcome"] == results.WORKED), key=lambda s: -s["profit"])
    held = {s["key"]: position(s["key"], sig, now) for s in leaders}
    tickers = sorted({t for p in held.values() if p for t in p["weights"]})
    symbols = tuple(dict.fromkeys([t for t, _ in INDEXES] + tickers))
    q = feeds.quotes(symbols)
    quotes = q["data"] or {}
    spy = quotes.get("SPY")
    clock = [p[0] for p in spy["points"]] if spy else []
    if clock and clock[-1] < spy["at"]:
        clock.append(spy["at"])
    out = []
    for s in leaders:
        p = held[s["key"]]
        item = {k: s.get(k) for k in ("key", "name", "rule", "profit", "spy", "capital", "t", "early", "from", "to", "drop", "swing", "leverage")}
        if p:
            line = day_line(p["weights"], quotes, clock)
            known = all(t in quotes for t in p["weights"])
            item |= p | {"line": line, "today": sum(w * quotes[t]["change"] for t, w in p["weights"].items()) if known and quotes else None}
        else:
            item["lastHeld"] = results.still_open(s["key"])
        out.append(item)
    return {
        "now": now, "quotes": {"at": q["at"], "error": q["error"]},
        "session": {"open": spy["open"], "close": spy["close"], "last": spy["at"]} if spy else None,
        "indexes": [{"symbol": t, "label": label, **quotes[t]} for t, label in INDEXES if t in quotes],
        "holdings": {t: {k: quotes[t][k] for k in ("name", "price", "change", "at")} for t in tickers if t in quotes},
        "spyLine": day_line({"SPY": 1.0}, quotes, clock) if spy else None,
        "leaders": out, "tested": len(found["now"]),
        "signals": {"asOf": sig and sig["asOf"], "expected": str(signals.last_final_session().date()), "error": error},
    }


def news(found):
    sig, now, tickers = read_signals(), time.time(), {}
    for s in found["now"]:
        if s["kind"] in LIVE and s["outcome"] == results.WORKED:
            for t, w in ((position(s["key"], sig, now) or {}).get("weights") or {}).items():
                tickers[t] = tickers.get(t, 0) + w
    ordered = sorted(tickers, key=lambda t: (-tickers[t], t))
    return feeds.headlines(tuple(dict.fromkeys(["SPY", *ordered]))[:16])


def strategies():
    """Every result, plus the same risk numbers for simply holding SPY."""
    found = results.load()
    first = min((s for s in found["now"] if s["kind"] in LIVE), key=lambda s: s["from"])
    held = ((read_signals() or {}).get("spyHold") or {}).get(first["from"])
    risk = results.risk(pd.Series(held), first["capital"]) if held else {"drop": None, "swing": None}
    return found | {"spyRisk": risk | {"sharpe": first["spySharpe"]}}


def detail(s):
    key, sig = s["key"], read_signals()
    curve = results.curve(key)
    hold = ((sig or {}).get("spyHold") or {}).get(s["from"]) or {}
    return {"trades": results.trades(key), "position": position(key, sig, time.time()),
            "lastHeld": results.still_open(key) if s["kind"] in LIVE else [],
            "curve": [[day, v, hold.get(day)] for day, v in curve.items()]}


def paper_page(found):
    lines = paper.read(signals.CACHE / "paper.jsonl")
    names = {s["key"]: s["name"] for s in found["now"]} | {"SPY": "Holding SPY"}
    out = {"expected": str(signals.last_final_session().date()), "capital": paper.CAPITAL, "days": [], "accounts": [], "trades": [],
           "rule": paper_rules.RULE, "judged": paper_rules.judge(lines)}
    if not lines:
        return out
    out["days"] = [{"session": x["session"], "values": {k: a["value"] for k, a in x["accounts"].items()}} for x in lines]
    out["started"] = lines[0]["session"]
    for k, a in lines[-1]["accounts"].items():
        fills = [f for x in lines for f in x["accounts"][k]["filled"]]
        values = np.array([x["accounts"][k]["value"] for x in lines])
        out["accounts"].append({"key": k, "name": names.get(k, k), "value": a["value"], "cash": a["cash"], "hold": a["hold"], "order": a["order"],
                                "drop": 100 * float((values / np.maximum.accumulate(values) - 1).min()), "trades": len(fills), "costs": sum(f["fee"] for f in fills)})
    out["trades"] = [{"account": names.get(k, k), "session": f["session"], **f} for x in reversed(lines) for k, a in x["accounts"].items() for f in a["filled"]][:200]
    return out
