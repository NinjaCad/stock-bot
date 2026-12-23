"""The pass or fail rule for paper trading, fixed on Dec 22, 2026, before the first pretend trade.

Do not change RULE or judge(). Moving the goalposts after results come in would make the test worthless.
If the rule turns out to be a poor one, add a new test beside it and leave this one to finish.
"""
RULE = {
    "set": "2026-12-22",
    "check": "2027-12-22",
    "text": "On the check date, a strategy passes if its account is worth more than the SPY account and its worst drop was no bigger than SPY's. "
            "Anything else is a fail. The SPY account is not judged.",
    "how": "Uses the saved closing values after costs, from the Dec 22, 2026 close. The worst drop is the largest fall from an earlier high. "
           "If the check date has no saved close, the next saved one is used. Each strategy is judged once, and later results do not change it.",
    # Estimate made on Dec 22, 2026: each strategy's daily gap to SPY since 2017, with its average edge removed, reshuffled in 21-day blocks 20,000 times.
    "luck": {"any": 62, "each": {"stock_momentum": 35, "vol_managed": 21, "leverage_rotation": 12, "sector_momentum": 39}},
}


def drop(values):
    """Worst fall from an earlier high, as a fraction (0 or below)."""
    high, worst = values[0], 0.0
    for v in values:
        high = max(high, v)
        worst = min(worst, v / high - 1)
    return worst


def judge(lines):
    """How each strategy stands against the rule. `final` is True once the check date has a saved close."""
    due = next((i for i, x in enumerate(lines) if x["session"] >= RULE["check"]), None)
    used = lines if due is None else lines[:due + 1]
    if len(used) < 2:
        return {"final": False, "asOf": None, "accounts": {}}
    values = {k: [x["accounts"][k]["value"] for x in used] for k in used[0]["accounts"]}
    spy, spy_drop = values["SPY"][-1], drop(values["SPY"])
    out = {}
    for k, v in values.items():
        if k != "SPY":
            ahead, calm = v[-1] > spy, drop(v) >= spy_drop
            out[k] = {"gap": v[-1] - spy, "ahead": ahead, "drop": 100 * drop(v), "calm": calm, "pass": ahead and calm}
    return {"final": due is not None, "asOf": used[-1]["session"], "spyDrop": 100 * spy_drop, "accounts": out}
