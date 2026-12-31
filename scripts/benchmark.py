"""A chronological holdout for the synthetic monthly order series (Python 3.9+)."""

import argparse
import ast
import csv
import math
from pathlib import Path
from statistics import mean


def generated_counts():
    # Read only the two literal dictionaries. Do not import or run the generator.
    path = Path(__file__).with_name("download_data.py")
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = {"year_multiplier", "month_multiplier"}
    tables = {
        node.targets[0].id: ast.literal_eval(node.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id in names
    }
    weights = [
        tables["year_multiplier"][year] * tables["month_multiplier"][month]
        for year in range(2016, 2021) for month in range(1, 13)
    ]
    total = math.fsum(weights)
    orders = [int(w / total * 10000) for w in weights]
    orders[0] += 10000 - sum(orders)
    return orders


def read_counts(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = sorted(csv.DictReader(source), key=lambda row: row["month"])
    expected = [f"{2016 + i // 12}-{i % 12 + 1:02d}" for i in range(60)]
    if [row["month"] for row in rows] != expected:
        raise ValueError("Expected one row per month from 2016-01 through 2020-12")
    values = [int(row["order_count"]) for row in rows]
    if min(values) <= 0:
        raise ValueError("Positive order counts required for MAPE")
    return values


def trend(values, horizon):
    # OLS with an intercept and one equally spaced period index, as in src/forecast.py.
    n = len(values)
    center = (n + 1) / 2
    avg = mean(values)
    offsets = [i - center for i in range(1, n + 1)]
    slope = sum(x * (v - avg) for x, v in zip(offsets, values)) / sum(x*x for x in offsets)
    return [avg + slope * (n + i - center) for i in range(1, horizon + 1)]


def metrics(actual, predicted):
    errors = [a - p for a, p in zip(actual, predicted)]
    mae = mean(map(abs, errors))
    rmse = math.sqrt(mean(x*x for x in errors))
    mape = 100 * mean(abs(x) / a for a, x in zip(actual, errors))
    return mae, rmse, mape


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--monthly", type=Path, help="CSV with month and order_count")
    args = parser.parse_args()
    y = read_counts(args.monthly) if args.monthly else generated_counts()
    q4 = mean(v for i, v in enumerate(y) if i % 12 >= 9)
    other = mean(v for i, v in enumerate(y) if i % 12 < 9)
    print(f"{len(y)} months, {sum(y)} orders. Q4 vs other months: {q4:.2f} / {other:.2f} ({(q4/other-1):+.2%})")
    train, test = y[:-6], y[-6:]
    linear, seasonal = trend(train, 6), train[-12:-6]
    print("Month    Actual  Linear  Year-ago")
    for m, (a, b, c) in enumerate(zip(test, linear, seasonal), 7):
        print(f"2020-{m:02d}  {a:6d}  {b:6.2f}  {c:8d}")
    for label, model in [("Year-ago", seasonal), ("Linear", linear)]:
        mae, rmse, mape = metrics(test, model)
        print(f"{label:8} MAE={mae:.2f}  RMSE={rmse:.2f}  MAPE={mape:.2f}%")
    print("Linear refit, Jan-Mar 2021:", [round(v) for v in trend(y, 3)])


if __name__ == "__main__":
    main()
