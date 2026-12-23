import ast
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from stockbot import single_stocks as ss


class SingleStockTests(unittest.TestCase):
    def test_same_stocks_as_the_dashboard(self):
        tree = ast.parse((Path(__file__).parents[1] / "dashboard" / "history.py").read_text())
        found = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "STOCKS")
        self.assertEqual(sorted(found), sorted(ss.STOCKS))

    def test_rules_trade_the_stock_and_not_spy(self):
        rng = np.random.default_rng(2)
        days = pd.bdate_range("2014-01-01", periods=1500)

        def frame(seed_drift):
            c = pd.Series(100 * np.exp(np.cumsum(rng.normal(seed_drift, 0.01, 1500))), days)
            return pd.DataFrame({"open": c, "high": c * 1.01, "low": c * 0.99, "close": c, "volume": 1, "adjclose": c, "dividend": 0.0})
        stock, spy = frame(-0.001), frame(0.001)
        tbill = pd.DataFrame({"close": 0.0}, days)
        base = ss.Market({"SPY": spy}, tbill, days)
        rows, gaps = ss.test_stock("X", stock, tbill, base, 10_000, 0)
        self.assertEqual((len(rows), len(gaps)), (len(ss.RULES), len(ss.RULES)))
        a, b = pd.Timestamp(rows[0]["start"]), days[-1]
        self.assertAlmostEqual(rows[0]["hold_profit"], 10_000 * (stock.close[b] / stock.open[a] - 1), places=4)
        self.assertAlmostEqual(rows[0]["spy_profit"], 10_000 * (spy.close[b] / spy.open[a] - 1), places=4)


if __name__ == "__main__":
    unittest.main()
