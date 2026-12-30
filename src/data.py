"""Load the IEEE-CIS transactions and split them by time."""

from pathlib import Path

import pandas as pd
from pyarrow import csv

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

SECONDS_PER_DAY = 86_400
DAYS_PER_MONTH = 30
FIRST_TEST_MONTH = 5
FIRST_VALIDATION_MONTH = 2

CARD_KEY = ["card1", "card2", "card3", "card5", "addr1"]

TRANSACTION_COLUMNS = (
    ["TransactionID", "TransactionDT", "isFraud", "TransactionAmt", "ProductCD"]
    + [f"card{i}" for i in range(1, 7)]
    + ["addr1", "addr2", "dist1", "dist2", "P_emaildomain", "R_emaildomain"]
    + [f"C{i}" for i in range(1, 15)]
    + [f"D{i}" for i in range(1, 16)]
    + [f"M{i}" for i in range(1, 10)]
)
IDENTITY_COLUMNS = ["TransactionID", "DeviceType"]


def _read_csv(path, columns):
    options = csv.ConvertOptions(include_columns=columns, strings_can_be_null=True)
    return csv.read_csv(path, convert_options=options).to_pandas()


def add_month(df):
    """Number the 30-day blocks since the first transaction, starting at 0."""
    elapsed = df["TransactionDT"] - df["TransactionDT"].min()
    return df.assign(month=elapsed // (DAYS_PER_MONTH * SECONDS_PER_DAY))


def load_transactions(raw_dir=RAW_DIR):
    """Join transactions with the device type and sort them by time."""
    raw_dir = Path(raw_dir)
    transactions = _read_csv(raw_dir / "train_transaction.csv", TRANSACTION_COLUMNS)
    identity = _read_csv(raw_dir / "train_identity.csv", IDENTITY_COLUMNS)

    df = transactions.merge(identity, on="TransactionID", how="left", validate="1:1")
    df["has_identity"] = df["TransactionID"].isin(identity["TransactionID"])
    df["card_id"] = df[CARD_KEY].fillna(-1).groupby(CARD_KEY, sort=False).ngroup()

    df = df.sort_values(["TransactionDT", "TransactionID"], ignore_index=True)
    return add_month(df)


def split_by_time(df):
    """Return the development months and the final test months."""
    is_test = df["month"] >= FIRST_TEST_MONTH
    return df[~is_test].copy(), df[is_test].copy()


def progressive_folds(development):
    """Yield (validation month, train, validation), always training on the past."""
    last_month = int(development["month"].max())
    for month in range(FIRST_VALIDATION_MONTH, last_month + 1):
        train = development[development["month"] < month]
        validation = development[development["month"] == month]
        yield month, train, validation


def wilson_interval(successes, total, z=1.96):
    """95% Wilson interval for a proportion."""
    p = successes / total
    centre = (p + z**2 / (2 * total)) / (1 + z**2 / total)
    half = z * (p * (1 - p) / total + z**2 / (4 * total**2)) ** 0.5
    half = half / (1 + z**2 / total)
    return (centre - half).clip(0), (centre + half).clip(None, 1)


def fraud_rate_by(df, column):
    """Count transactions and frauds per group, with the rate and its interval."""
    groups = df[column].astype(object).where(df[column].notna(), "missing")
    table = df.groupby(groups)["isFraud"].agg(transactions="size", frauds="sum")
    table["rate_%"] = 100 * table["frauds"] / table["transactions"]
    low, high = wilson_interval(table["frauds"], table["transactions"])
    table["low_%"], table["high_%"] = 100 * low, 100 * high
    return table


def missing_rate_by_month(df, columns):
    """Percentage of missing values per column (rows) and month (columns)."""
    return (100 * df[columns].isna().groupby(df["month"]).mean()).T
