"""The simple reference, the four models and the configurations compared."""

import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier

SEED = 42

# Four configurations for each one, so that all have the same search effort.
CONFIGS = {
    "reference": [
        {"groups": ["ProductCD"]},
        {"groups": ["ProductCD", "DeviceType"]},
        {"groups": ["ProductCD", "DeviceType", "card6"]},
        {"groups": ["ProductCD", "DeviceType", "card6", "hour_block"]},
    ],
    "logistic": [{"C": 0.001}, {"C": 0.01}, {"C": 0.1}, {"C": 1.0}],
    "cart": [
        {"max_depth": 6, "min_samples_leaf": 100},
        {"max_depth": 10, "min_samples_leaf": 100},
        {"max_depth": None, "min_samples_leaf": 100},
        {"max_depth": None, "min_samples_leaf": 500},
    ],
    "random_forest": [
        {"min_samples_leaf": 1, "max_features": "sqrt"},
        {"min_samples_leaf": 5, "max_features": "sqrt"},
        {"min_samples_leaf": 20, "max_features": "sqrt"},
        {"min_samples_leaf": 5, "max_features": 0.3},
    ],
    "boosting": [
        {"num_leaves": 31, "n_estimators": 300},
        {"num_leaves": 31, "n_estimators": 1000},
        {"num_leaves": 127, "n_estimators": 300},
        {"num_leaves": 127, "n_estimators": 1000},
    ],
}


class HistoricalRate:
    """Past fraud rate of the transaction's group, pulled to the overall rate if small."""

    def __init__(self, groups, prior_size=100):
        self.groups = groups
        self.prior_size = prior_size

    def fit(self, X, y):
        y = pd.Series(y, index=X.index)
        self.overall_ = y.mean()
        table = y.groupby([X[column] for column in self.groups]).agg(["sum", "size"])
        rate = (table["sum"] + self.prior_size * self.overall_) / (
            table["size"] + self.prior_size
        )
        self.rates_ = rate.rename("rate").reset_index()
        return self

    def predict_score(self, X):
        scores = X[self.groups].merge(self.rates_, on=self.groups, how="left")["rate"]
        return scores.fillna(self.overall_).to_numpy()


def make_model(name, params, n_jobs=-1):
    if name == "logistic":
        return LogisticRegression(max_iter=1000, **params)
    if name == "cart":
        return DecisionTreeClassifier(random_state=SEED, **params)
    if name == "random_forest":
        return RandomForestClassifier(
            n_estimators=200, n_jobs=n_jobs, random_state=SEED, **params
        )
    if name == "boosting":
        return LGBMClassifier(
            learning_rate=0.05, n_jobs=n_jobs, random_state=SEED, verbose=-1, **params
        )
    raise ValueError(f"Unknown model: {name}")
