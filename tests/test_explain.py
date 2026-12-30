"""Checks on the importance, the odds ratios and the choice of cases."""

import unittest

import numpy as np
import pandas as pd

from src.explain import FAMILIES, odds_ratios, permutation_importance, typical_cases, variable_of
from src.features import CATEGORICAL, NUMERIC


class Names(unittest.TestCase):
    def test_prepared_columns_go_back_to_their_variable(self):
        expected = {"log_C1": "C1", "log_C11": "C11", "missingindicator_log_D11": "D11",
                    "M8_missing": "M8", "ProductCD_C": "ProductCD", "hour_block_00-03": "hour_block",
                    "card3_infrequent_sklearn": "card3", "P_emaildomain_yahoo.com": "P_emaildomain"}
        for column, variable in expected.items():
            self.assertEqual(variable_of(column), variable)

    def test_each_variable_is_in_one_family(self):
        in_families = [v for family in FAMILIES.values() for v in family]
        self.assertEqual(sorted(in_families), sorted(NUMERIC + CATEGORICAL))


class Importance(unittest.TestCase):
    def test_only_the_used_column_matters(self):
        rng = np.random.default_rng(1)
        Z = rng.random((3_000, 2))
        y = rng.binomial(1, Z[:, 0] ** 4)
        found = permutation_importance(lambda M: M[:, 0], Z, y, {"used": [0], "not used": [1]})
        self.assertGreater(found.loc["used", "fall"], 0.1)
        self.assertEqual(found.loc["not used", "fall"], 0)


class OddsRatios(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(2)
        self.X = pd.DataFrame({"a": rng.binomial(1, 0.5, 20_000), "b": rng.normal(size=20_000)})
        logit = -2 + np.log(3) * self.X["a"] + 0 * self.X["b"]
        self.y = rng.binomial(1, 1 / (1 + np.exp(-logit)))

    def test_known_values_are_inside_the_intervals(self):
        found = odds_ratios(self.X, self.y, np.arange(20_000))
        self.assertTrue(found.loc["a", "low"] < 3 < found.loc["a", "high"])
        self.assertTrue(found.loc["b", "low"] < 1 < found.loc["b", "high"])

    def test_repeated_rows_of_a_card_do_not_narrow_the_interval(self):
        once = odds_ratios(self.X, self.y, np.arange(20_000))
        twice = odds_ratios(pd.concat([self.X, self.X], ignore_index=True),
                            np.r_[self.y, self.y], np.r_[np.arange(20_000), np.arange(20_000)])
        np.testing.assert_allclose(once.to_numpy(), twice.to_numpy(), rtol=1e-3)


class Cases(unittest.TestCase):
    def test_median_of_each_kind(self):
        table = pd.DataFrame({"blocked": [True] * 3 + [False] * 3 + [True, False],
                              "isFraud": [1, 1, 1, 0, 0, 0, 0, 1],
                              "probability": [0.5, 0.7, 0.9, 0.01, 0.02, 0.2, 0.4, 0.1]})
        self.assertEqual(typical_cases(table), {"fraud blocked": 1, "legitimate blocked": 6,
                                                "fraud approved": 7, "legitimate approved": 4})


if __name__ == "__main__":
    unittest.main()
