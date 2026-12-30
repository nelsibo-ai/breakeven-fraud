"""What the model uses. It reads the development months only and changes no decision.

python -m src.explain

The model of the last validation fold (trained on months 0 to 3) is explained on month 4.
"""

import json

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from src.data import load_transactions, split_by_time
from src.decide import learn_rule
from src.evaluate import average_precision
from src.features import CATEGORICAL, NUMERIC, hour_block
from src.models import CONFIGS, SEED, make_model
from src.validate import FOLDS_DIR, RESULTS_DIR

EXPLAIN_DIR = RESULTS_DIR.parent / "explain"
MONTH = 4
CONFIG = 2
SAMPLE = 10_000
REPETITIONS = 3

FAMILIES = {
    "C (counts)": [v for v in NUMERIC if v[0] == "C"],
    "D (time gaps)": [v for v in NUMERIC if v[0] == "D"],
    "M (matches)": [v for v in CATEGORICAL if v[0] == "M"],
    "card3 to card6": ["card3", "card4", "card5", "card6"],
    "e-mail domains": ["P_emaildomain", "R_emaildomain"],
    "addr2 and dist1": ["addr2", "dist1"],
    "amount": ["TransactionAmt"],
    "product": ["ProductCD"],
    "device": ["DeviceType"],
    "hour": ["hour_block"],
}


def variable_of(column):
    """Original variable of a prepared column, such as C1 for log_C1."""
    name = column.removeprefix("missingindicator_").removeprefix("log_")
    for variable in NUMERIC + CATEGORICAL:
        if name == variable or name.startswith(variable + "_"):
            return variable
    raise ValueError(f"Unknown column: {column}")


def permutation_importance(predict, Z, y, groups, repetitions=REPETITIONS, seed=SEED):
    """Fall of the PR-AUC when the columns of each group are shuffled together."""
    rng = np.random.default_rng(seed)
    start = average_precision(y, predict(Z))
    rows = []
    for name, columns in groups.items():
        falls = []
        for _ in range(repetitions):
            shuffled = Z.copy()
            shuffled[:, columns] = Z[rng.permutation(len(Z))][:, columns]
            falls.append(start - average_precision(y, predict(shuffled)))
        rows.append({"name": name, "fall": np.mean(falls), "low": min(falls), "high": max(falls)})
    return pd.DataFrame(rows).set_index("name")


def odds_ratios(X, y, cluster):
    """Logistic regression without penalty, with standard errors grouped by cluster."""
    model = LogisticRegression(C=np.inf, max_iter=2000, tol=1e-8).fit(X, y)
    design = np.column_stack([np.ones(len(X)), X.to_numpy(dtype=float)])
    beta = np.r_[model.intercept_, model.coef_[0]]
    p = 1 / (1 + np.exp(-design @ beta))

    # Sandwich estimator: the errors of the same card are added before being squared.
    bread = np.linalg.inv((design * (p * (1 - p))[:, None]).T @ design)
    codes = np.unique(cluster, return_inverse=True)[1]
    scores = design * (np.asarray(y) - p)[:, None]
    by_cluster = np.column_stack([np.bincount(codes, weights=s) for s in scores.T])
    error = np.sqrt(np.diag(bread @ (by_cluster.T @ by_cluster) @ bread))[1:]

    beta = beta[1:]
    return pd.DataFrame(
        {"odds_ratio": np.exp(beta), "low": np.exp(beta - 1.96 * error),
         "high": np.exp(beta + 1.96 * error)}, index=X.columns)


def known_characteristics(df):
    """Dummies of the variables with a public meaning, for the odds ratios."""
    card = df["card6"].where(df["card6"].isin(["debit", "credit"]), "other")
    X = pd.DataFrame({"amount, when it doubles": np.log2(df["TransactionAmt"].astype(float))})
    sources = {
        "product": (df["ProductCD"], "W"),
        "card": (card, "debit"),
        "device": (df["DeviceType"].fillna("missing"), "missing"),
        "hour": (hour_block(df["TransactionDT"]), "16-19"),
        "month": (df["month"].astype(str), "1"),
    }
    for name, (values, reference) in sources.items():
        dummies = pd.get_dummies(values.astype(str), dtype=float).drop(columns=reference)
        X = X.join(dummies.add_prefix(f"{name} "))
    return X


def typical_cases(table):
    """One transaction of each kind: the one with the median probability of its kind."""
    kinds = {(True, 1): "fraud blocked", (True, 0): "legitimate blocked",
             (False, 1): "fraud approved", (False, 0): "legitimate approved"}
    found = {}
    for (blocked, fraud), name in kinds.items():
        part = table[(table["blocked"] == blocked) & (table["isFraud"] == fraud)]
        found[name] = (part["probability"] - part["probability"].median()).abs().idxmin()
    return found


def main():
    EXPLAIN_DIR.mkdir(parents=True, exist_ok=True)
    development, _ = split_by_time(load_transactions())

    # The same model as in step 3.
    rows = pd.read_parquet(FOLDS_DIR / "rows.parquet")
    names = json.loads((FOLDS_DIR / f"names_{MONTH}.json").read_text())
    Z = np.load(FOLDS_DIR / f"validation_{MONTH}.npy")
    train_y = rows.loc[rows["month"] < MONTH, "isFraud"].to_numpy()
    month = rows[rows["month"] == MONTH]
    y = month["isFraud"].to_numpy()

    model = make_model("boosting", CONFIGS["boosting"][CONFIG])
    model.fit(np.load(FOLDS_DIR / f"train_{MONTH}.npy"), train_y)
    saved = pd.read_parquet(RESULTS_DIR / "boosting.parquet")
    score = model.predict_proba(Z)[:, 1]
    difference = np.abs(score - saved.loc[month.index, f"config_{CONFIG}"]).max()
    print("largest difference to the scores of step 3:", difference, flush=True)

    # Importance of each variable and of each family.
    source = np.array([variable_of(name) for name in names])
    variables = {v: np.flatnonzero(source == v) for v in dict.fromkeys(source)}
    families = {f: np.flatnonzero(np.isin(source, v)) for f, v in FAMILIES.items()}
    for file, groups in [("variables", variables), ("families", families)]:
        table = permutation_importance(lambda M: model.predict_proba(M)[:, 1], Z, y, groups)
        table.to_parquet(EXPLAIN_DIR / f"importance_{file}.parquet")
        print(file, "done", flush=True)

    # Decision of the rule in month 4, learned from months 2 and 3.
    past = saved[saved["month"] < MONTH]
    past_amount = development.loc[past.index, "TransactionAmt"].astype(float)
    rule = learn_rule("amount", past["isFraud"], past_amount, past[f"config_{CONFIG}"])
    table = development.loc[month.index].copy()
    table["score"] = score
    table["probability"], table["blocked"] = rule(table["TransactionAmt"], score)
    cases = typical_cases(table)

    # SHAP contributions of a random sample and of the four cases, added by variable.
    rng = np.random.default_rng(SEED)
    sample = np.sort(rng.choice(month.index, SAMPLE, replace=False))
    for file, index in [("sample", pd.Index(sample)), ("cases", pd.Index(cases.values()))]:
        contributions = model.booster_.predict(Z[month.index.get_indexer(index)], pred_contrib=True)
        by_variable = {v: contributions[:, c].sum(axis=1) for v, c in variables.items()}
        shap = pd.DataFrame(by_variable, index=index).assign(base=contributions[:, -1])
        shap.to_parquet(EXPLAIN_DIR / f"shap_{file}.parquet")

        kept = ["TransactionID", "isFraud", "score", "probability", "blocked"]
        values = table.loc[index].assign(hour_block=hour_block(table["TransactionDT"]))
        values[kept + list(variables)].to_parquet(EXPLAIN_DIR / f"values_{file}.parquet")
    pd.Series(cases, name="row").to_frame().to_parquet(EXPLAIN_DIR / "cases.parquet")
    print("contributions done", flush=True)

    # Odds ratios of the variables with a public meaning.
    X = known_characteristics(development)
    result = odds_ratios(X, development["isFraud"], development["card_id"])
    result["vif"] = np.diag(np.linalg.inv(np.corrcoef(X.to_numpy(dtype=float).T)))
    result.to_parquet(EXPLAIN_DIR / "odds_ratios.parquet")


if __name__ == "__main__":
    main()
