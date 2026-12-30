"""Checks on the time split and the preparation, with synthetic transactions."""

import unittest

import numpy as np
import pandas as pd

from src.data import (
    SECONDS_PER_DAY,
    TRANSACTION_COLUMNS,
    add_month,
    progressive_folds,
    split_by_time,
    wilson_interval,
)
from src.features import CATEGORICAL, NUMERIC, REFERENCE, build_features, make_preprocessor


def make_transactions(n=3_000, seed=0):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame(index=range(n))
    df["TransactionID"] = np.arange(n)
    df["TransactionDT"] = np.sort(rng.integers(0, 182 * SECONDS_PER_DAY, n)) + 86_400
    df["isFraud"] = rng.binomial(1, 0.05, n)

    for column in NUMERIC:
        values = rng.exponential(50, n)
        df[column] = np.where(rng.random(n) < 0.2, np.nan, values)

    for column in CATEGORICAL:
        if column == "hour_block":
            continue
        options = [REFERENCE[column], "other"]
        if column in ("card3", "card5", "addr2"):
            options = [float(REFERENCE[column]), 999.0]
        df[column] = rng.choice(np.array(options, dtype=object), n)
        if column in ("card3", "card5", "addr2"):
            df[column] = df[column].astype(float)
        df.loc[rng.random(n) < 0.2, column] = np.nan if column in (
            "card3", "card5", "addr2") else None

    return add_month(df)


class TimeSplit(unittest.TestCase):
    def setUp(self):
        self.df = make_transactions()
        self.development, self.test = split_by_time(self.df)

    def test_test_period_comes_after_development(self):
        self.assertLess(
            self.development["TransactionDT"].max(), self.test["TransactionDT"].min()
        )

    def test_split_keeps_every_transaction_once(self):
        ids = pd.concat([self.development, self.test])["TransactionID"]
        self.assertEqual(sorted(ids), sorted(self.df["TransactionID"]))

    def test_folds_train_on_the_past_and_never_reach_the_test(self):
        folds = list(progressive_folds(self.development))
        self.assertEqual([month for month, _, _ in folds], [2, 3, 4])
        for _, train, validation in folds:
            self.assertLess(
                train["TransactionDT"].max(), validation["TransactionDT"].min()
            )
            self.assertLess(
                validation["TransactionDT"].max(), self.test["TransactionDT"].min()
            )


class Preparation(unittest.TestCase):
    def setUp(self):
        development, _ = split_by_time(make_transactions())
        _, self.train, self.validation = next(progressive_folds(development))
        self.preprocessor = make_preprocessor().fit(build_features(self.train))

    def test_target_and_identifiers_are_not_inputs(self):
        columns = set(build_features(self.train).columns)
        forbidden = {"isFraud", "TransactionID", "TransactionDT", "month", "card_id"}
        self.assertFalse(columns & forbidden)

    def test_features_do_not_depend_on_the_target(self):
        flipped = self.train.assign(isFraud=1 - self.train["isFraud"])
        pd.testing.assert_frame_equal(build_features(self.train), build_features(flipped))

    def test_scaling_uses_training_values_only(self):
        scaler = self.preprocessor.named_steps["columns"].named_transformers_["num"][0]
        expected = build_features(self.train)["log_TransactionAmt"].mean()
        self.assertAlmostEqual(scaler.mean_[0], expected)

    def test_output_has_no_missing_values_and_named_columns(self):
        Z = self.preprocessor.transform(build_features(self.validation))
        self.assertTrue(np.isfinite(Z).all())
        self.assertEqual(Z.shape[1], len(self.preprocessor.get_feature_names_out()))

    def test_new_category_does_not_break_the_transformation(self):
        changed = self.validation.assign(ProductCD="never seen")
        Z = self.preprocessor.transform(build_features(changed))
        self.assertTrue(np.isfinite(Z).all())

    def test_rows_are_transformed_independently(self):
        X = build_features(self.validation)
        np.testing.assert_allclose(
            self.preprocessor.transform(X)[:5], self.preprocessor.transform(X.iloc[:5])
        )


class Wilson(unittest.TestCase):
    def test_known_value(self):
        low, high = wilson_interval(pd.Series([10, 0]), pd.Series([100, 15]))
        self.assertAlmostEqual(low[0], 0.0552, places=3)
        self.assertAlmostEqual(high[0], 0.1744, places=3)
        self.assertEqual(low[1], 0)

    def test_columns_requested_are_unique(self):
        self.assertEqual(len(TRANSACTION_COLUMNS), len(set(TRANSACTION_COLUMNS)))


if __name__ == "__main__":
    unittest.main()
