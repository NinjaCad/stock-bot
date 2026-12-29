import unittest

import numpy as np
import pandas as pd

from stockbot import finalists as f, warning_signs, yearly_choice
from tests.test_warning_signs import full


class FinalistTests(unittest.TestCase):
    def setUp(self):
        self.sizes, warning_signs.SIZES = warning_signs.SIZES, (1, 2)
        self.looks, warning_signs.LOOKS = warning_signs.LOOKS, (6,)

    def tearDown(self):
        warning_signs.SIZES, warning_signs.LOOKS = self.sizes, self.looks

    def test_blend_is_whole_and_never_sees_the_future(self):
        (m, x), (n, y) = full(), full("2013-12-20")
        a, b = (f.blend(yearly_choice.Book(*p)) for p in ((m, x), (n, y)))
        done = a.dropna(how="all").loc["2012-06-01":]
        np.testing.assert_allclose(done.sum(axis=1), 1)
        cols = a.columns.union(b.columns)
        fix = lambda t: t.reindex(columns=cols).fillna(0).loc[:"2013-11-29"]
        pd.testing.assert_frame_equal(fix(a), fix(b))

    def test_judge(self):
        days = pd.bdate_range("2010-01-01", "2019-12-31")
        spy = pd.Series(np.linspace(10_000, 20_000, len(days)), days)
        e = spy.where(days < "2019-01-01", spy * 3)
        j = f.judge(e, spy)
        self.assertLess(j["stretches_beating_spy_pct"], 50)
        self.assertIn("2019", j["best_years"])
        self.assertAlmostEqual(j["without_best"], j["spy_without_best"])


if __name__ == "__main__":
    unittest.main()
