import unittest

import numpy as np
import pandas as pd

from stockbot import split_test as t


class SplitTests(unittest.TestCase):
    def test_choice_ignores_everything_after_the_cut(self):
        days = pd.bdate_range("2000-01-03", "2020-12-31")
        rng = np.random.default_rng(1)
        make = lambda: pd.Series(10_000 * np.exp(np.cumsum(rng.normal(3e-4, 0.01, len(days)))), days)
        spy, curves = make(), {f"c{i}@{k}": make() for i in range(6) for k in range(2)}
        rate = pd.Series(0.0, days)
        changed = {k: e.where(e.index <= "2014-12-31", e * rng.uniform(0.1, 9)) for k, e in curves.items()}
        a, b = (t.score_past(c, spy, rate, "2014-12-31") for c in (curves, changed))
        pd.testing.assert_frame_equal(a, b)
        for rule in t.RULES:
            self.assertEqual(t.choose(a, rule), t.choose(b, rule))

    def test_rule_order(self):
        past = pd.DataFrame({"behind5": [5, 5, 9], "behind10": [0, 1, 2], "money": [1, 2, 9], "sharpe": [3, 2, 1]}, list("abc"))
        self.assertEqual([t.choose(past, r) for r in ("behind5", "money", "sharpe")], ["b", "c", "a"])


if __name__ == "__main__":
    unittest.main()
