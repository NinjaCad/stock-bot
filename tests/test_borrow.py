import unittest

import numpy as np
import pandas as pd

from stockbot import borrow


def lab(prices, rate=0.0):
    b = object.__new__(borrow.Lab)
    b.dates = pd.bdate_range("2010-01-01", periods=len(prices))
    b.tr = pd.Series(np.asarray(prices, float), b.dates)
    b.rate = pd.Series(rate, b.dates)
    b.gap = pd.Series(np.r_[0, np.diff(b.dates.to_numpy()).astype("timedelta64[D]").astype(int)] / 365, b.dates)
    return b


class BorrowTests(unittest.TestCase):
    def test_margin_doubles_gain_without_interest(self):
        b = lab([100, 105, 110])
        curve, info = b.margin(b.dates[0], b.dates[-1], 1000, 0.0)
        self.assertAlmostEqual(curve.iloc[-1], 1200)
        self.assertEqual(info["calls"], 0)

    def test_forced_sale_keeps_your_own_money_and_halves_the_position(self):
        b = lab([100, 70, 77])  # own 400 of 1400 at 70 is 28.6%, below 30%
        curve, info = b.margin(b.dates[0], b.dates[-1], 1000, 0.0)
        self.assertEqual(info["calls"], 1)
        self.assertAlmostEqual(curve.iloc[1], 400)
        self.assertAlmostEqual(curve.iloc[2], 480)

    def test_interest_is_charged(self):
        b = lab([100] * 262, rate=0.05)
        curve, info = b.margin(b.dates[0], b.dates[-1], 1000, 0.05)
        self.assertAlmostEqual(1000 - curve.iloc[-1], info["interest"], places=6)
        self.assertAlmostEqual(info["interest"], 105, delta=2)

    def test_call_price_known_value(self):
        self.assertAlmostEqual(float(borrow.call_price(np.array([100.0]), 100, 1.0, 0.05, 0.0, 0.2)[0]), 10.4506, places=3)

    def test_calls_lose_only_the_premium(self):
        b = object.__new__(borrow.Lab)
        b.roll = pd.DatetimeIndex(["2020-01-17", "2020-02-21", "2020-03-20"])
        b.raw = pd.Series([100.0, 90.0, 99.0], b.roll)
        b.rate = pd.Series(0.0, b.roll)
        b.cost, b.pay = {0.0: np.array([0.02, 0.02])}, {0.0: np.array([0.0, 0.1])}
        curve, info = b.calls("2020-01-17", "2020-03-20", 1000, 0.5, 0.0)
        each = 100 * 100 * 0.02 * (1 + borrow.SPREAD) + borrow.OPTION_FEE
        self.assertAlmostEqual(curve.iloc[1], 1000 - 2 * each)
        self.assertEqual((info["bought"], info["won"]), (2, 1))


if __name__ == "__main__":
    unittest.main()
