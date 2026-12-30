"""Checks on the metrics and on the simple reference."""

import unittest

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from src.evaluate import RankedScores, average_precision, bootstrap_pr_auc, top_alerts
from src.models import CONFIGS, HistoricalRate, make_model
from src.validate import before_gap, treat_imbalance


class Metrics(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(1)
        self.y = rng.binomial(1, 0.1, 2_000)
        self.score = np.round(rng.random(2_000) + 0.3 * self.y, 1)
        self.weights = rng.integers(0, 4, 2_000).astype(float)

    def test_average_precision_matches_sklearn_with_ties(self):
        expected = average_precision_score(self.y, self.score)
        self.assertAlmostEqual(average_precision(self.y, self.score), expected)

    def test_weighted_average_precision_matches_sklearn(self):
        expected = average_precision_score(self.y, self.score, sample_weight=self.weights)
        found = RankedScores(self.y, self.score).average_precision(self.weights)
        self.assertAlmostEqual(found, expected)

    def test_top_alerts(self):
        y = np.array([1, 0, 1, 0, 0, 0, 0, 0, 0, 0])
        score = np.arange(10, 0, -1)
        self.assertEqual(top_alerts(y, score, share=0.2), (0.5, 0.5))

    def test_top_alerts_without_information_gives_the_prevalence(self):
        precision, _ = top_alerts(self.y, np.zeros(len(self.y)), share=0.1)
        self.assertAlmostEqual(precision, self.y.mean())

    def test_bootstrap_is_paired(self):
        table = pd.DataFrame(
            {
                "month": np.repeat([2, 3], 1_000),
                "card_id": np.arange(2_000) // 4,
                "isFraud": self.y,
                "a": self.score,
                "b": self.score,
            }
        )
        values = bootstrap_pr_auc(table, ["a", "b"], repetitions=20)
        np.testing.assert_array_equal(values[:, 0], values[:, 1])
        self.assertGreater(values[:, 0].std(), 0)


class Reference(unittest.TestCase):
    def test_rate_is_pulled_to_the_overall_rate_and_new_groups_get_it(self):
        X = pd.DataFrame({"g": ["a"] * 100 + ["b"] * 100})
        y = np.r_[np.ones(20), np.zeros(180)]
        model = HistoricalRate(["g"], prior_size=100).fit(X, y)
        scores = model.predict_score(pd.DataFrame({"g": ["a", "b", "new"]}))
        np.testing.assert_allclose(scores, [0.15, 0.05, 0.10])


class Imbalance(unittest.TestCase):
    def setUp(self):
        self.y = np.r_[np.ones(10), np.zeros(90)]

    def test_balanced_weights_give_both_classes_the_same_total(self):
        rows, weights = treat_imbalance("balanced_weights", self.y)
        self.assertEqual(len(rows), 100)
        self.assertAlmostEqual(weights[self.y == 1].sum(), weights[self.y == 0].sum())

    def test_undersampling_keeps_all_frauds_and_as_many_legitimate(self):
        rows, _ = treat_imbalance("undersampling", self.y)
        self.assertEqual(self.y[rows].sum(), 10)
        self.assertEqual(len(np.unique(rows)), 20)


class Gap(unittest.TestCase):
    def test_only_rows_older_than_the_gap_are_used(self):
        day = 86_400
        known = before_gap([0, 2 * day, 3 * day, 9 * day], [10 * day, 12 * day], days=7)
        self.assertEqual(known.tolist(), [True, True, False, False])


class Models(unittest.TestCase):
    def test_every_configuration_can_be_created(self):
        for name, configs in CONFIGS.items():
            self.assertEqual(len(configs), 4)
            for params in configs:
                if name != "reference":
                    make_model(name, params)


if __name__ == "__main__":
    unittest.main()
