"""Produce figures/dashboard_data.json for the optional interactive dashboards."""
import os
from pathlib import Path
import sys
import json
from benchmark import metrics, read_counts
import pandas as pd
import numpy as np


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
FIGURES_DIR = os.path.join(BASE_DIR, "figures")
MONTHLY_CSV = os.path.join(DATA_DIR, "monthly_sales.csv")
CLEAN_CSV = os.path.join(DATA_DIR, "clean_orders.csv")
os.makedirs(FIGURES_DIR, exist_ok=True)

# ── Load data ──────────────────────────────────────────────────────────────
read_counts(Path(MONTHLY_CSV))  # Require consecutive 2016-01 through 2020-12.
monthly = pd.read_csv(MONTHLY_CSV).sort_values("month").reset_index(drop=True)
if monthly["period"].tolist() != list(range(1, 61)):
    raise ValueError("Expected period 1 through 60 in chronological order")
clean = pd.read_csv(CLEAN_CSV)

# ── Compute metrics ────────────────────────────────────────────────────────
total_orders = int(clean["order_id"].nunique())
total_sales = clean["sales"].sum()
total_profit = clean["profit"].sum()
clean["order_date"] = pd.to_datetime(clean["order_date"])
date_min = clean["order_date"].min().strftime("%Y-%m-%d")
date_max = clean["order_date"].max().strftime("%Y-%m-%d")
categories = int(clean["category"].nunique())
regions = int(clean["region"].nunique())

# Category breakdown
cat_sales = clean.groupby("category").agg(
    orders=("order_id", "nunique"),
    sales=("sales", "sum"),
    profit=("profit", "sum"),
).reset_index()
cat_sales["share"] = cat_sales["sales"] / cat_sales["sales"].sum() * 100

# Region breakdown
reg_sales = clean.groupby("region").agg(
    orders=("order_id", "nunique"),
    sales=("sales", "sum"),
    profit=("profit", "sum"),
).reset_index()

# Segment breakdown
seg_sales = clean.groupby("segment").agg(
    orders=("order_id", "nunique"),
    sales=("sales", "sum"),
).reset_index()

# Q4 analysis
monthly["is_q4"] = monthly["month"].str.endswith(("-10", "-11", "-12"))
q4_months = monthly[monthly["is_q4"]]
non_q4_months = monthly[~monthly["is_q4"]]
q4_avg = q4_months["order_count"].mean() if len(q4_months) else 0
non_q4_avg = non_q4_months["order_count"].mean() if len(non_q4_months) else 0
q4_lift = (q4_avg / non_q4_avg - 1) * 100 if non_q4_avg else 0

# MoM growth
monthly["mom_growth"] = monthly["order_count"].pct_change() * 100
sys.path.insert(0, os.path.join(BASE_DIR, "src"))
from forecast import build_forecast_model, predict_future, evaluate_split

train, test = monthly.iloc[:-6], monthly.iloc[-6:]
model_result = build_forecast_model(train)
model = model_result["model"]
test_metrics = evaluate_split(
    model, train[["period"]].values, train.order_count.values,
    test[["period"]].values, test.order_count.values,
)
seasonal = train.order_count.iloc[-12:-6].tolist()
base_metrics = metrics(test.order_count.tolist(), seasonal)
# Only the separate, future-facing fit sees the final six months.
refit = build_forecast_model(monthly)["model"]
future_preds = predict_future(refit, int(monthly.period.iloc[-1]), 3)
last_month = pd.Period(monthly.month.iloc[-1], freq="M")
future_labels = [str(last_month + i) for i in range(1, 4)]

# ── Chart data ─────────────────────────────────────────────────────────────
chart_data = {
    "kpi": {
        "total_orders": total_orders,
        "total_sales": total_sales,
        "total_profit": total_profit,
        "date_range": f"{date_min} ~ {date_max}",
        "categories": categories,
        "regions": regions,
    },
    "monthly": {
        "months": monthly["month"].tolist(),
        "orders": monthly["order_count"].tolist(),
        "sales": monthly["total_sales"].tolist(),
        "profits": monthly["total_profit"].tolist(),
    },
    "category_pie": [
        {"name": r["category"], "orders": int(r["orders"]), "sales": round(r["sales"], 2), "share": round(r["share"], 1)}
        for _, r in cat_sales.iterrows()
    ],
    "region_bar": [
        {"name": r["region"], "orders": int(r["orders"]), "sales": round(r["sales"], 2), "profit": round(r["profit"], 2)}
        for _, r in reg_sales.iterrows()
    ],
    "segment_bar": [
        {"name": r["segment"], "orders": int(r["orders"]), "sales": round(r["sales"], 2)}
        for _, r in seg_sales.iterrows()
    ],
    "q4": {
        "q4_avg": round(q4_avg, 2),
        "non_q4_avg": round(non_q4_avg, 2),
        "lift": round(q4_lift, 2),
    },
    "mom_growth": {
        "months": monthly["month"].tolist(),
        "growth": [round(g, 1) if not np.isnan(g) else None for g in monthly["mom_growth"].tolist()],
    },
    "forecast": {
        "periods": monthly["period"].tolist(),
        "actual": monthly["order_count"].tolist(),
        "train_end": len(train),
        "predicted": model.predict(monthly[["period"]].values).tolist(),
        "seasonal": seasonal,
        "seasonal_mae": round(base_metrics[0], 2),
        "seasonal_rmse": round(base_metrics[1], 2),
        "seasonal_mape": round(base_metrics[2], 2),
        "mae": model_result["mae"],
        "rmse": model_result["rmse"],
        "mape": model_result["mape"],
        "slope": round(float(model.coef_[0]), 4),
        "intercept": round(float(model.intercept_), 4),
        "future_labels": future_labels,
        "future_values": [round(x) for x in future_preds],
        "test_mae": test_metrics["test_mae"],
        "test_rmse": test_metrics["test_rmse"],
        "test_mape": test_metrics["test_mape"],
    },
}

# ── Embed figure images ────────────────────────────────────────────────────
figures_base64 = {}
for fname in ["01_monthly_trends.png", "02_quarter_heatmap.png", "03_forecast_results.png", "04_residual_analysis.png"]:
    fpath = os.path.join(FIGURES_DIR, fname)
    if os.path.exists(fpath):
        import base64
        with open(fpath, "rb") as f:
            figures_base64[fname] = base64.b64encode(f.read()).decode()

chart_data["figures"] = figures_base64

# Save JSON
json_path = os.path.join(FIGURES_DIR, "dashboard_data.json")
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(chart_data, f, ensure_ascii=False, indent=2, allow_nan=False)
print(f"[OK] Dashboard data saved: {json_path}")
print(f"     Orders: {total_orders:,} | Sales: ${total_sales:,.0f} | Profit: ${total_profit:,.0f}")
print(f"     Model: MAE={chart_data['forecast']['mae']}, Test MAE={chart_data['forecast']['test_mae']}")
print(f"     Figures embedded: {len(figures_base64)}")
