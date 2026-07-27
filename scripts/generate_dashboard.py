"""Generate an interactive dashboard HTML for the sales forecasting project."""
import os
import sys
import json
import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
FIGURES_DIR = os.path.join(BASE_DIR, "figures")
MONTHLY_CSV = os.path.join(DATA_DIR, "monthly_sales.csv")
CLEAN_CSV = os.path.join(DATA_DIR, "clean_orders.csv")
DB_PATH = os.path.join(DATA_DIR, "sales.db")

# ── Load data ──────────────────────────────────────────────────────────────
monthly = pd.read_csv(MONTHLY_CSV)
clean = pd.read_csv(CLEAN_CSV)

# ── Compute metrics ────────────────────────────────────────────────────────
total_orders = clean["order_id"].nunique()
total_sales = clean["sales"].sum()
total_profit = clean["profit"].sum()
clean["order_date"] = pd.to_datetime(clean["order_date"])
date_min = clean["order_date"].min().strftime("%Y-%m-%d")
date_max = clean["order_date"].max().strftime("%Y-%m-%d")
categories = clean["category"].nunique()
regions = clean["region"].nunique()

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
best_month = monthly.loc[monthly["mom_growth"].idxmax()]
worst_month = monthly.loc[monthly["mom_growth"].idxmin()]

# ── Forecast ───────────────────────────────────────────────────────────────
sys.path = [os.path.join(BASE_DIR, "src")] + sys.path
from forecast import build_forecast_model, predict_future, evaluate_model

model_result = build_forecast_model(monthly, "order_count")
test_pred = predict_future(model_result, monthly["period"].tail(6).tolist())
test_metrics = evaluate_model(monthly["order_count"].tail(6).values, test_pred)
future_preds = predict_future(model_result, [61, 62, 63])
last_month_dt = datetime.strptime(monthly["month"].iloc[-1], "%Y-%m")
future_labels = [(last_month_dt + relativedelta(months=i)).strftime("%Y-%m") for i in range(1, 4)]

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
        "q4_avg": round(q4_avg, 1),
        "non_q4_avg": round(non_q4_avg, 1),
        "lift": round(q4_lift, 1),
    },
    "mom_growth": {
        "months": monthly["month"].tolist(),
        "growth": [round(g, 1) if not np.isnan(g) else 0 for g in monthly["mom_growth"].tolist()],
    },
    "forecast": {
        "periods": monthly["period"].tolist(),
        "actual": monthly["order_count"].tolist(),
        "predicted": model_result["predictions"].tolist(),
        "mae": round(model_result["mae"], 1),
        "rmse": round(model_result["rmse"], 1),
        "mape": round(model_result["mape"], 1),
        "slope": round(model_result["slope"], 2),
        "intercept": round(model_result["intercept"], 0),
        "future_labels": future_labels,
        "future_values": [round(x) for x in future_preds],
        "test_mae": round(test_metrics["mae"], 1),
        "test_rmse": round(test_metrics["rmse"], 1),
        "test_mape": round(test_metrics["mape"], 1),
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
    json.dump(chart_data, f, ensure_ascii=False, indent=2)
print(f"[OK] Dashboard data saved: {json_path}")
print(f"     Orders: {total_orders:,} | Sales: ${total_sales:,.0f} | Profit: ${total_profit:,.0f}")
print(f"     Model: MAE={chart_data['forecast']['mae']}, Test MAE={chart_data['forecast']['test_mae']}")
print(f"     Figures embedded: {len(figures_base64)}")
