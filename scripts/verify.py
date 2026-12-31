"""Check the generated CSV files, SQLite queries, and held-out forecasts."""
import json
from math import isclose
from pathlib import Path
import sqlite3

import pandas as pd

from benchmark import metrics, read_counts, trend

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def check(ok, label):
    if not ok:
        raise ValueError(label)
    print(f"[OK] {label}")


def main():
    y = read_counts(DATA / "monthly_sales.csv")
    clean = pd.read_csv(DATA / "clean_orders.csv")
    check(len(clean) == len(pd.read_csv(DATA / "superstore_orders.csv")), "Raw and clean row counts")
    statements = (ROOT / "src/sql_queries.sql").read_text(encoding="utf-8").split(";")
    with sqlite3.connect((DATA / "sales.db").as_uri() + "?mode=ro", uri=True) as db:
        results = [db.execute(sql).fetchall() for sql in statements if sql.strip()]
    check(len(results) == 7 and all(results), "Seven SQLite queries")
    check([r[1] for r in results[0]] == y, "SQL and monthly CSV order counts")
    check(results[1][0][2] is None and len(results[1]) == 60, "First month has no prior month")
    check({r[0] for r in results[6]} <= set(clean["sub_category"]), "Subcategory names")
    check(isclose(sum(r[2] for r in results[0]), clean.sales.sum(), abs_tol=0.01), "Sales reconciliation")

    # Compare sklearn output against independent standard-library calculations.
    path = ROOT / "figures/dashboard_data.json"
    if not path.is_file():
        raise FileNotFoundError("Run python scripts/generate_dashboard.py first")
    dashboard = json.loads(path.read_text(encoding="utf-8"))
    fc = dashboard["forecast"]
    check(fc["actual"] == y and fc["train_end"] == 54, "54 months in training, six in holdout")
    for key, pred in [("test", trend(y[:-6], 6)), ("seasonal", y[-18:-12])]:
        expected = metrics(y[-6:], pred)
        reported = [fc[f"{key}_{metric}"] for metric in ("mae", "rmse", "mape")]
        check([round(v, 2) for v in expected] == reported,
              f"{key} MAE / RMSE / MAPE: {reported}")
    check(fc["future_values"] == [round(v) for v in trend(y, 3)], "Three-month refit")
    q4 = sum(v for i, v in enumerate(y) if i % 12 >= 9)
    uplift = 100 * ((q4 / 15) / ((sum(y) - q4) / 45) - 1)
    check(dashboard["q4"]["lift"] == round(uplift, 2), "Q4 average vs other months")


if __name__ == "__main__":
    main()
