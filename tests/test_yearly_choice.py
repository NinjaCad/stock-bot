import unittest

import numpy as np
import pandas as pd

from stockbot import warning_signs, yearly_choice as y


def curves(seed=1):
    days = pd.bdate_range("2000-01-03", "2020-12-31")
    rng = np.random.default_rng(seed)
    make = lambda: pd.Series(10_000 * np.exp(np.cumsum(rng.normal(3e-4, 0.01, len(days)))), days)
    return {f"{layer}_top{n}_look6_every21d@{k}": make() for layer in ("none", "sales", "old_peak") for n in (3, 5) for k in range(2)}, make()


class YearlyChoiceTests(unittest.TestCase):
    def test_choice_ignores_the_year_it_trades(self):
        c, spy = curves()
        rng = np.random.default_rng(2)
        later = {k: e.where(e.index < "2016-01-01", e * rng.uniform(0.1, 9)) for k, e in c.items()}
        a, b = y.monthly(c, spy), y.monthly(later, spy)
        for rule in y.RULES:
            for window in ("2011", "2000", 5, 10):
                for pool in y.POOLS:
                    self.assertEqual(y.choose(a, 2016, rule, window, pool), y.choose(b, 2016, rule, window, pool))

    def test_same_choice_as_the_earlier_test(self):
        c, spy = curves(3)
        earlier = warning_signs._pick(warning_signs._judge(c, spy, "2011-01-01", "2018-12-31"))
        self.assertEqual(y.choose(y.monthly(c, spy), 2019, "behind3", "2011", "all"), earlier)

    def test_old_growth_before_the_window_does_not_matter(self):
        c, spy = curves(4)
        big = {k: e.where(e.index < "2010-06-01", e * 50) if i % 2 else e for i, (k, e) in enumerate(c.items())}
        a, b = (warning_signs._judge(x, spy, "2011-01-01", "2018-12-31") for x in (c, big))
        pd.testing.assert_frame_equal(a, b)

    def test_names(self):
        self.assertEqual(y.parse("old_peak_top10_look9_every63d"), ("old_peak", 10, 9, 63))


if __name__ == "__main__":
    unittest.main()
