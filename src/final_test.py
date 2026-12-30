"""The final test. Everything is fixed here before the test months are read.

python -m src.final_test rehearse   (month 4 plays the part of the test)
python -m src.final_test open       (the real test, only once)
"""

import argparse

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from src.data import FIRST_TEST_MONTH, load_transactions
from src.decide import learn_rule
from src.features import build_features, make_preprocessor
from src.models import CONFIGS, HistoricalRate, make_model
from src.validate import RESULTS_DIR, treat_imbalance

# Model: (configuration, treatment of the rare class), as chosen in step 3.
MODELS = {
    "reference": (3, "none"),
    "logistic": (1, "none"),
    "cart": (1, "moderate_weights"),
    "random_forest": (3, "none"),
    "boosting": (2, "none"),
}
# Rule: (model, kind of threshold), as chosen in step 4.
RULES = {
    "reference, single": ("reference", "single"),
    "reference, amount": ("reference", "amount"),
    "logistic, amount": ("logistic", "amount"),
    "random_forest, amount": ("random_forest", "amount"),
    "boosting, amount": ("boosting", "amount"),
}
FALSE_BLOCK_COSTS = [5, 20, 50]


def past_scores():
    """Validation scores of the chosen models, each month predicted from earlier ones."""
    table = pd.read_parquet(RESULTS_DIR / "reference.parquet")[["month", "card_id", "isFraud"]]
    for name, (config, treatment) in MODELS.items():
        if treatment == "none":
            column = pd.read_parquet(RESULTS_DIR / f"{name}.parquet")[f"config_{config}"]
        else:
            column = pd.read_parquet(RESULTS_DIR / f"imbalance_{name}.parquet")[treatment]
        table[name] = column
    return table


def score_new_months(train, new, n_jobs=-1):
    X_train, X_new = build_features(train), build_features(new)
    y = train["isFraud"].to_numpy()
    preprocessor = make_preprocessor().fit(X_train)
    Z_train = preprocessor.transform(X_train).astype(np.float32)
    Z_new = preprocessor.transform(X_new).astype(np.float32)

    result = new[["TransactionID", "TransactionDT", "month", "card_id", "isFraud"]].copy()
    result["amount"] = new["TransactionAmt"].astype(float)
    result["known_card"] = new["card_id"].isin(train["card_id"].unique())
    for name, (config, treatment) in MODELS.items():
        params = CONFIGS[name][config]
        if name == "reference":
            groups = params["groups"]
            model = HistoricalRate(**params).fit(X_train[groups].astype(str), train["isFraud"])
            result[name] = model.predict_score(X_new[groups].astype(str))
        else:
            rows, weights = treat_imbalance(treatment, y)
            model = make_model(name, params, n_jobs)
            weights = None if treatment == "none" else weights
            # The rounding of the logistic fit depends on the number of threads used in step 3.
            with threadpool_limits(2 if name == "logistic" else None):
                model.fit(Z_train[rows], y[rows], sample_weight=weights)
            result[name] = model.predict_proba(Z_new)[:, 1]
        print(name, "done", flush=True)
    return result


def add_decisions(result, past):
    """Probability and decision of each rule, learned from the past scores only."""
    result = result.copy()
    for cost in FALSE_BLOCK_COSTS:
        for label, (model, kind) in RULES.items():
            rule = learn_rule(kind, past["isFraud"], past["amount"], past[model],
                              false_block_cost=cost)
            probability, blocked = rule(result["amount"], result[model])
            result[f"p_{model}"] = probability
            result[f"blocked, {label}, {cost}"] = np.asarray(blocked)
    return result


def run(first_new_month, last_new_month, file):
    transactions = load_transactions()
    train = transactions[transactions["month"] < first_new_month]
    new = transactions[transactions["month"].between(first_new_month, last_new_month)]
    past = past_scores()
    past = past[past["month"] < first_new_month].copy()
    past["amount"] = transactions.loc[past.index, "TransactionAmt"].astype(float)
    add_decisions(score_new_months(train, new), past).to_parquet(file)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["rehearse", "open"])
    command = parser.parse_args().command
    if command == "rehearse":
        month = FIRST_TEST_MONTH - 1
        run(month, month, RESULTS_DIR / "rehearsal.parquet")
        return
    file = RESULTS_DIR.parent / "final_test.parquet"
    if file.exists():
        raise SystemExit("The test was already opened. Its predictions are in " + file.name)
    run(FIRST_TEST_MONTH, 99, file)


if __name__ == "__main__":
    main()
