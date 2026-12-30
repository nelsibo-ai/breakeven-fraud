"""Progressive validation. The test period is never loaded into a model here.

python -m src.validate prepare
python -m src.validate model logistic
python -m src.validate imbalance logistic --config 1
python -m src.validate check no_month_0 --model boosting --config 2
"""

import argparse
import json
import time

import numpy as np
import pandas as pd

from src.data import (
    RAW_DIR,
    SECONDS_PER_DAY,
    _read_csv,
    load_transactions,
    progressive_folds,
    split_by_time,
)
from src.features import build_features, make_preprocessor
from src.models import CONFIGS, SEED, HistoricalRate, make_model

FOLDS_DIR = RAW_DIR.parent / "processed" / "folds"
RESULTS_DIR = RAW_DIR.parent / "processed" / "validation"

# Days before each validation month whose labels would not be known yet.
GAPS = {"gap_7": 7, "gap_30": 30}
CHECKS = ["no_month_0", "no_C", "no_M", "with_V", *GAPS]
IMBALANCE = ["none", "moderate_weights", "balanced_weights", "undersampling"]


def prepare():
    FOLDS_DIR.mkdir(parents=True, exist_ok=True)
    development, _ = split_by_time(load_transactions())
    development[["TransactionID", "month", "card_id", "isFraud"]].to_parquet(
        FOLDS_DIR / "rows.parquet"
    )
    X = build_features(development)
    X[CONFIGS["reference"][-1]["groups"]].astype(str).to_parquet(FOLDS_DIR / "groups.parquet")

    for month, train, validation in progressive_folds(development):
        preprocessor = make_preprocessor().fit(X.loc[train.index])
        for part, rows in [("train", train), ("validation", validation)]:
            Z = preprocessor.transform(X.loc[rows.index]).astype(np.float32)
            np.save(FOLDS_DIR / f"{part}_{month}.npy", Z)
        names = list(preprocessor.get_feature_names_out())
        (FOLDS_DIR / f"names_{month}.json").write_text(json.dumps(names))


def folds():
    """Yield the row tables and the prepared matrices of each validation month."""
    rows = pd.read_parquet(FOLDS_DIR / "rows.parquet")
    for month, train, validation in progressive_folds(rows):
        Z_train = np.load(FOLDS_DIR / f"train_{month}.npy")
        Z_validation = np.load(FOLDS_DIR / f"validation_{month}.npy")
        names = json.loads((FOLDS_DIR / f"names_{month}.json").read_text())
        yield month, train, validation, Z_train, Z_validation, names


def save(name, parts, log):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    pd.concat(parts).to_parquet(RESULTS_DIR / f"{name}.parquet")
    if log:
        pd.DataFrame(log).to_csv(RESULTS_DIR / f"{name}_log.csv", index=False)


def run_reference():
    rows = pd.read_parquet(FOLDS_DIR / "rows.parquet")
    groups = pd.read_parquet(FOLDS_DIR / "groups.parquet")
    parts = []
    for _, train, validation in progressive_folds(rows):
        part = validation.copy()
        for i, params in enumerate(CONFIGS["reference"]):
            model = HistoricalRate(**params).fit(groups.loc[train.index], train["isFraud"])
            part[f"config_{i}"] = model.predict_score(groups.loc[validation.index])
        parts.append(part)
    save("reference", parts, [])


def run_model(name, n_jobs):
    parts, log = [], []
    for month, train, validation, Z_train, Z_validation, _ in folds():
        part = validation.copy()
        for i, params in enumerate(CONFIGS[name]):
            start = time.time()
            model = make_model(name, params, n_jobs).fit(Z_train, train["isFraud"])
            part[f"config_{i}"] = model.predict_proba(Z_validation)[:, 1]
            log.append(
                {
                    "month": month,
                    "config": i,
                    "seconds": round(time.time() - start, 1),
                    "iterations": int(np.max(getattr(model, "n_iter_", 0) or 0)),
                }
            )
            print(name, log[-1], flush=True)
        parts.append(part)
    save(name, parts, log)


def treat_imbalance(option, y):
    """Rows to train on and the weight of each one. Only training data comes in here."""
    rows, weights = np.arange(len(y)), np.ones(len(y))
    legitimate_per_fraud = (y == 0).sum() / (y == 1).sum()
    if option == "moderate_weights":
        weights[y == 1] = np.sqrt(legitimate_per_fraud)
    elif option == "balanced_weights":
        weights[y == 1] = legitimate_per_fraud
    elif option == "undersampling":
        rng = np.random.default_rng(SEED)
        legitimate = rng.choice(np.flatnonzero(y == 0), (y == 1).sum(), replace=False)
        rows = np.sort(np.r_[np.flatnonzero(y == 1), legitimate])
        weights = weights[rows]
    return rows, weights


def run_imbalance(name, config, n_jobs):
    """Repeat one configuration with each way of treating the rare class."""
    untreated = pd.read_parquet(RESULTS_DIR / f"{name}.parquet")[f"config_{config}"]
    parts = []
    for month, train, validation, Z_train, Z_validation, _ in folds():
        y = train["isFraud"].to_numpy()
        part = validation.copy()
        part["none"] = untreated.loc[validation.index]
        for option in IMBALANCE[1:]:
            rows, weights = treat_imbalance(option, y)
            model = make_model(name, CONFIGS[name][config], n_jobs)
            model.fit(Z_train[rows], y[rows], sample_weight=weights)
            part[option] = model.predict_proba(Z_validation)[:, 1]
            print(name, month, option, flush=True)
        parts.append(part)
    save(f"imbalance_{name}", parts, [])


def load_v_columns(transaction_ids):
    columns = [f"V{i}" for i in range(1, 340)]
    table = _read_csv(RAW_DIR / "train_transaction.csv", ["TransactionID"] + columns)
    return table.set_index("TransactionID")[columns].loc[transaction_ids].to_numpy(np.float32)


def before_gap(train_seconds, validation_seconds, days):
    """Training rows at least `days` older than the first validation transaction."""
    limit = np.min(validation_seconds) - days * SECONDS_PER_DAY
    return np.asarray(train_seconds) < limit


def run_check(check, name, config, n_jobs):
    """Repeat one configuration with a single change."""
    params = CONFIGS[name][config]
    parts, log = [], []
    if check == "with_V":
        rows = pd.read_parquet(FOLDS_DIR / "rows.parquet")
        V = load_v_columns(rows["TransactionID"])
    elif check in GAPS:
        seconds = split_by_time(load_transactions())[0]["TransactionDT"]

    for month, train, validation, Z_train, Z_validation, names in folds():
        y = train["isFraud"].to_numpy()
        model = make_model(name, params, n_jobs)
        prefixes = {"no_C": ("log_C",), "no_M": tuple(f"M{i}_" for i in range(1, 10))}

        if check == "no_month_0":
            recent = train["month"].to_numpy() > 0
            Z_train, y = Z_train[recent], y[recent]
        elif check in GAPS:
            known = before_gap(seconds[train.index], seconds[validation.index], GAPS[check])
            Z_train, y = Z_train[known], y[known]
        elif check in prefixes:
            keep = [not n.startswith(prefixes[check]) for n in names]
            Z_train, Z_validation = Z_train[:, keep], Z_validation[:, keep]
        elif check == "with_V":
            Z_train = np.hstack([Z_train, V[train.index]])
            Z_validation = np.hstack([Z_validation, V[validation.index]])

        start = time.time()
        model.fit(Z_train, y)
        part = validation.copy()
        part["score"] = model.predict_proba(Z_validation)[:, 1]
        parts.append(part)
        log.append({"month": month, "columns": Z_train.shape[1], "train_rows": len(y),
                    "seconds": round(time.time() - start, 1)})
        print(check, log[-1], flush=True)
    save(f"check_{check}", parts, log)


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("prepare")

    model = commands.add_parser("model")
    model.add_argument("name", choices=list(CONFIGS))
    model.add_argument("--jobs", type=int, default=-1)

    imbalance = commands.add_parser("imbalance")
    imbalance.add_argument("name", choices=list(CONFIGS)[1:])
    imbalance.add_argument("--config", type=int, required=True)
    imbalance.add_argument("--jobs", type=int, default=-1)

    check = commands.add_parser("check")
    check.add_argument("name", choices=CHECKS)
    check.add_argument("--model", default="boosting", choices=list(CONFIGS)[1:])
    check.add_argument("--config", type=int, required=True)
    check.add_argument("--jobs", type=int, default=-1)

    args = parser.parse_args()
    if args.command == "prepare":
        prepare()
    elif args.command == "model" and args.name == "reference":
        run_reference()
    elif args.command == "model":
        run_model(args.name, args.jobs)
    elif args.command == "imbalance":
        run_imbalance(args.name, args.config, args.jobs)
    else:
        run_check(args.name, args.model, args.config, args.jobs)


if __name__ == "__main__":
    main()
