"""Metrics that do not need a decision threshold, and their uncertainty."""

import numpy as np
from sklearn.metrics import roc_auc_score

ALERT_SHARE = 0.02


class RankedScores:
    """Average precision for many sets of weights, sorting the scores only once."""

    def __init__(self, y, score):
        self.order = np.argsort(-score, kind="stable")
        self.y = np.asarray(y)[self.order]
        ranked = np.asarray(score)[self.order]
        self.last_of_tie = np.r_[ranked[1:] != ranked[:-1], True]

    def average_precision(self, weights=None):
        weights = np.ones(len(self.y)) if weights is None else weights[self.order]
        flagged = np.cumsum(weights)[self.last_of_tie]
        caught = np.cumsum(weights * self.y)[self.last_of_tie]
        precision = np.divide(caught, flagged, out=np.zeros_like(caught), where=flagged > 0)
        return np.sum(np.diff(caught, prepend=0) * precision) / caught[-1]


def average_precision(y, score):
    return RankedScores(y, score).average_precision()


def top_alerts(y, score, share=ALERT_SHARE):
    """Precision and recall when only the highest scores are flagged.

    Transactions tied at the cut are counted in proportion.
    """
    y, score = np.asarray(y), np.asarray(score)
    alerts = int(round(share * len(y)))
    cut = np.sort(score)[-alerts]
    above, tied = score > cut, score == cut
    caught = y[above].sum() + y[tied].mean() * (alerts - above.sum())
    return caught / alerts, caught / y.sum()


def metrics(y, score):
    precision, recall = top_alerts(y, score)
    return {
        "prevalence": np.mean(y),
        "pr_auc": average_precision(y, score),
        "roc_auc": roc_auc_score(y, score),
        "precision_top2%": precision,
        "recall_top2%": recall,
    }


def bootstrap_pr_auc(predictions, models, repetitions=1000, seed=42):
    """Mean PR-AUC of the validation months in samples of cards drawn with replacement.

    `predictions` has the columns month, card_id, isFraud and one per model. The same
    cards are drawn for every model, so differences between columns are paired.
    """
    rng = np.random.default_rng(seed)
    cards = np.unique(predictions["card_id"], return_inverse=True)[1]
    n_cards = cards.max() + 1

    months = [np.flatnonzero(predictions["month"] == m) for m in predictions["month"].unique()]
    ranked = [
        [RankedScores(predictions["isFraud"].to_numpy()[rows], predictions[m].to_numpy()[rows])
         for m in models]
        for rows in months
    ]

    result = np.empty((repetitions, len(models)))
    for r in range(repetitions):
        drawn = np.bincount(rng.integers(0, n_cards, n_cards), minlength=n_cards)
        weights = drawn[cards].astype(float)
        values = [
            [scores.average_precision(weights[rows]) for scores in by_model]
            for rows, by_model in zip(months, ranked)
        ]
        result[r] = np.mean(values, axis=0)
    return result
