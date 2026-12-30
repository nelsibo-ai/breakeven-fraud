"""Turn transactions into model inputs. Everything learned comes from the training data."""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# Skewed amounts, counts, distances and time gaps, used on a log scale.
NUMERIC = (
    ["TransactionAmt", "dist1"]
    + ["C1", "C2", "C4", "C5", "C6", "C7", "C8", "C9", "C11", "C12", "C13", "C14"]
    + ["D1", "D3", "D4", "D5", "D10", "D11", "D15"]
)

# Category used as the reference of each variable (left out of the dummies).
REFERENCE = {
    "ProductCD": "W",
    "card3": "150",
    "card4": "visa",
    "card5": "226",
    "card6": "debit",
    "addr2": "87",
    "DeviceType": "missing",
    "P_emaildomain": "gmail.com",
    "R_emaildomain": "missing",
    "M2": "T",
    "M3": "T",
    "M4": "M0",
    "M5": "F",
    "M6": "F",
    "M7": "F",
    "M8": "F",
    "M9": "T",
    "hour_block": "16-19",
}
CATEGORICAL = list(REFERENCE)
NUMERIC_CODES = ["card3", "card5", "addr2"]
MIN_CATEGORY_SHARE = 0.01


def hour_block(seconds):
    """Four-hour block of the day. The origin of the clock is not disclosed."""
    labels = {i: f"{4 * i:02d}-{4 * i + 3:02d}" for i in range(6)}
    return (seconds // 3600 % 24 // 4).map(labels)


def build_features(df):
    """Row-by-row transformations, which need nothing learned from other rows."""
    X = pd.DataFrame(index=df.index)

    for column in NUMERIC:
        X[f"log_{column}"] = np.log1p(df[column].astype(float).clip(lower=0))

    source = df.assign(hour_block=hour_block(df["TransactionDT"]))
    for column in CATEGORICAL:
        values = source[column]
        if column in NUMERIC_CODES:
            values = values.astype("Int64").astype("string")
        X[column] = values.astype(object).where(values.notna(), "missing")

    return X


class DropRepeatedColumns(TransformerMixin, BaseEstimator):
    """Remove columns that are constant or identical to an earlier one in training."""

    def fit(self, X, y=None):
        seen, keep = set(), []
        for j in range(X.shape[1]):
            column = np.ascontiguousarray(X[:, j])
            key = column.tobytes()
            if column.min() != column.max() and key not in seen:
                seen.add(key)
                keep.append(j)
        self.keep_ = np.array(keep)
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X):
        return X[:, self.keep_]

    def get_feature_names_out(self, input_features=None):
        return np.asarray(input_features, dtype=object)[self.keep_]


def make_preprocessor():
    """Scaling, imputation and dummies, to be fitted on training data only."""
    numeric = Pipeline(
        [
            ("scale", StandardScaler()),
            ("impute", SimpleImputer(strategy="median", add_indicator=True)),
        ]
    )
    categorical = OneHotEncoder(
        drop=[REFERENCE[column] for column in CATEGORICAL],
        min_frequency=MIN_CATEGORY_SHARE,
        handle_unknown="infrequent_if_exist",
        sparse_output=False,
        dtype=np.float32,
    )
    columns = ColumnTransformer(
        [
            ("num", numeric, [f"log_{column}" for column in NUMERIC]),
            ("cat", categorical, CATEGORICAL),
        ],
        verbose_feature_names_out=False,
    )
    return Pipeline([("columns", columns), ("unique", DropRepeatedColumns())])
