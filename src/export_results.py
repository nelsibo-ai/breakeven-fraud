"""Writes the aggregated results of the final test for the web interface.

python -m src.export_results

Only totals and metrics leave this file, never individual transactions.
"""

import json

import numpy as np
import pandas as pd

from src.data import RAW_DIR
from src.decide import decision_summary
from src.evaluate import average_precision, bootstrap_pr_auc

ROWS = [
    ("Approve everything", None),
    ("Simple reference", "reference"),
    ("Logistic regression", "logistic"),
    ("Random Forest", "random_forest"),
    ("Gradient Boosting", "boosting"),
]


def main():
    test = pd.read_parquet(RAW_DIR.parent / "processed" / "final_test.parquet")
    y, amount = test["isFraud"].to_numpy(), test["amount"].to_numpy()
    models = [model for _, model in ROWS if model]
    samples = pd.DataFrame(bootstrap_pr_auc(test.assign(month=0), models), columns=models)

    rows = []
    for position, (name, model) in enumerate(ROWS, start=1):
        row = {"name": name, "position": position}
        if model:
            row["pr_auc"] = round(float(average_precision(y, test[model])), 3)
            row["pr_auc_low"] = round(float(samples[model].quantile(0.025)), 3)
            row["pr_auc_high"] = round(float(samples[model].quantile(0.975)), 3)
        for cost in [5, 20, 50]:
            blocked = np.zeros(len(test), dtype=bool)
            if model:
                blocked = test[f"blocked, {model}, amount, {cost}"].to_numpy()
            found = decision_summary(y, amount, blocked, cost)
            row[f"cost_{cost}"] = int(round(found["cost"]))
            if cost == 20:
                row["blocked_percent"] = round(float(found["blocked_%"]), 1)
                row["amount_stopped_percent"] = round(100 * float(found["amount_recall"]), 1)
        rows.append(row)

    file = RAW_DIR.parents[1] / "web" / "backend" / "results.json"
    file.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
