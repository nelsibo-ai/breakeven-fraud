"""Calibration of the probabilities, cost of the errors and blocking rules.

A missed fraud costs the amount of the transaction. Blocking a legitimate transaction
costs a fixed amount, FALSE_BLOCK_COST, which is an assumption and not a value from the data.
"""

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

FALSE_BLOCK_COST = 20.0
RISK_LIMITS = (5.0, 20.0)
CALIBRATIONS = ["none", "logistic", "isotonic"]
EDGE = 1e-6


def _log_odds(score):
    score = np.clip(np.asarray(score, dtype=float), EDGE, 1 - EDGE)
    return np.log(score / (1 - score))


def fit_calibration(method, y, score):
    """Return a function that turns scores into probabilities, learned from past scores."""
    if method == "none":
        return lambda new: np.asarray(new, dtype=float)
    if method == "logistic":
        model = LogisticRegression(C=1e6).fit(_log_odds(score).reshape(-1, 1), y)
        return lambda new: model.predict_proba(_log_odds(new).reshape(-1, 1))[:, 1]
    if method == "isotonic":
        model = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip").fit(score, y)
        return lambda new: model.predict(np.asarray(new, dtype=float))
    raise ValueError(f"Unknown calibration: {method}")


def transaction_cost(y, amount, blocked, false_block_cost=FALSE_BLOCK_COST):
    """Cost of the decision taken on each transaction."""
    y, amount, blocked = np.asarray(y), np.asarray(amount, dtype=float), np.asarray(blocked)
    return np.where(y == 1, amount * ~blocked, false_block_cost * blocked)


def best_threshold(y, amount, probability, false_block_cost=FALSE_BLOCK_COST):
    """Single threshold with the lowest total cost on past transactions.

    Transactions with a probability equal to or above it are blocked. The result is
    infinite when blocking nothing is cheaper.
    """
    y, amount = np.asarray(y), np.asarray(amount, dtype=float)
    probability = np.asarray(probability)
    order = np.argsort(-probability, kind="stable")
    ranked = probability[order]
    change = np.where(y == 1, -amount, false_block_cost)[order]

    last_of_tie = np.r_[ranked[1:] != ranked[:-1], True]
    totals = np.cumsum(change)[last_of_tie]
    best = totals.argmin()
    return ranked[last_of_tie][best] if totals[best] < 0 else np.inf


def threshold_by_amount(amount, false_block_cost=FALSE_BLOCK_COST):
    """Probability above which blocking has the lower expected cost.

    Approving costs p * amount on average and blocking costs (1 - p) * false_block_cost.
    """
    return false_block_cost / (false_block_cost + np.asarray(amount, dtype=float))


def risk_level(amount, probability):
    """Low, medium or high, by the expected loss if the transaction is approved.

    The limits are 5 and 20 dollars. At 20 or more the rule with FALSE_BLOCK_COST always blocks.
    """
    loss = np.asarray(probability) * np.asarray(amount, dtype=float)
    return np.select([loss < RISK_LIMITS[0], loss < RISK_LIMITS[1]], ["low", "medium"], "high")


def learn_rule(kind, y, amount, score, method="logistic", false_block_cost=FALSE_BLOCK_COST):
    """Calibrate and set the threshold on past transactions only.

    `kind` is "single" for one threshold or "amount" for one that depends on the amount.
    Returns a function that gives the probability and the decision for new transactions.
    """
    calibrate = fit_calibration(method, y, score)
    single = best_threshold(y, amount, calibrate(score), false_block_cost)

    def rule(new_amount, new_score):
        probability = calibrate(new_score)
        by_amount = threshold_by_amount(new_amount, false_block_cost)
        return probability, probability >= (single if kind == "single" else by_amount)

    rule.threshold = single if kind == "single" else None
    return rule


def block_within_limit(amount, probability, share, false_block_cost=FALSE_BLOCK_COST):
    """Block at most a share of the transactions, those with the largest expected saving."""
    amount, probability = np.asarray(amount, dtype=float), np.asarray(probability)
    saving = probability * amount - (1 - probability) * false_block_cost
    chosen = np.argsort(-saving, kind="stable")[: int(share * len(saving))]
    blocked = np.zeros(len(saving), dtype=bool)
    blocked[chosen] = True
    return blocked & (saving >= 0)


def choose_with_review(amount, probability, review_cost, accuracy, false_block_cost=FALSE_BLOCK_COST):
    """Option with the lowest expected cost: 0 approves, 1 blocks and 2 sends to an analyst.

    A review costs `review_cost` and ends in the right decision with probability `accuracy`.
    """
    amount, probability = np.asarray(amount, dtype=float), np.asarray(probability)
    approve = probability * amount
    block = (1 - probability) * false_block_cost
    review = review_cost + (1 - accuracy) * (approve + block)
    return np.column_stack([approve, block, review]).argmin(axis=1)


def review_summary(y, amount, option, review_cost, accuracy, false_block_cost=FALSE_BLOCK_COST):
    """Cost and wrong blocks of the three options, on average over the errors of the analysts."""
    y, amount, option = np.asarray(y), np.asarray(amount, dtype=float), np.asarray(option)
    blocked, reviewed = option == 1, option == 2
    error = np.where(y == 1, amount, false_block_cost)
    cost = np.where(reviewed, review_cost + (1 - accuracy) * error,
                    transaction_cost(y, amount, blocked, false_block_cost))
    legitimate = y == 0
    return {
        "cost": cost.sum(),
        "blocked_%": 100 * blocked.mean(),
        "reviewed_%": 100 * reviewed.mean(),
        "wrong_blocks": (blocked & legitimate).sum() + (1 - accuracy) * (reviewed & legitimate).sum(),
    }


def decision_summary(y, amount, blocked, false_block_cost=FALSE_BLOCK_COST):
    y, amount, blocked = np.asarray(y), np.asarray(amount, dtype=float), np.asarray(blocked)
    caught = blocked & (y == 1)
    return {
        "cost": transaction_cost(y, amount, blocked, false_block_cost).sum(),
        "blocked_%": 100 * blocked.mean(),
        "precision": caught.sum() / blocked.sum() if blocked.any() else np.nan,
        "recall": caught.sum() / y.sum(),
        "amount_recall": amount[caught].sum() / amount[y == 1].sum(),
        "false_blocks": int((blocked & (y == 0)).sum()),
    }


def bootstrap_total_costs(card_id, costs, repetitions=1000, seed=42):
    """Total cost of each rule in samples of cards drawn with replacement.

    `costs` has one row per transaction and one column per rule.
    """
    rng = np.random.default_rng(seed)
    cards = np.unique(card_id, return_inverse=True)[1]
    costs = np.asarray(costs, dtype=float)
    by_card = np.column_stack([np.bincount(cards, weights=c) for c in costs.T])
    n = len(by_card)
    return np.array(
        [np.bincount(rng.integers(0, n, n), minlength=n) @ by_card for _ in range(repetitions)]
    )
