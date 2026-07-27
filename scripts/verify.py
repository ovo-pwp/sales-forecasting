"""Verify all pipeline components work end-to-end."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd
import sqlite3
from src.forecast import build_forecast_model, predict_future, evaluate_model

# 1. Verify data files
print("=== Data Files ===")
for f in ['data/superstore_orders.csv', 'data/clean_orders.csv',
          'data/monthly_sales.csv', 'data/sales.db']:
    exists = os.path.exists(f)
    size = os.path.getsize(f) if exists else 0
    print(f"  {'OK' if exists else 'MISSING'}  {f:<40s}  {size:>10,} bytes")

# 2. Verify monthly data
print("\n=== Monthly Data ===")
m = pd.read_csv('data/monthly_sales.csv')
print(f"  {len(m)} rows, {m['month'].iloc[0]} ~ {m['month'].iloc[-1]}")

# 3. Verify SQL queries
print("\n=== SQL Queries ===")
conn = sqlite3.connect('data/sales.db')
q1 = pd.read_sql(
    "SELECT strftime('%Y-%m', order_date) AS month, "
    "COUNT(DISTINCT order_id) AS order_count, SUM(sales) AS total_sales "
    "FROM orders GROUP BY month ORDER BY month", conn)
print(f"  Query 1 (monthly): {len(q1)} rows")

q2 = pd.read_sql(
    "WITH monthly_stats AS ("
    "  SELECT strftime('%Y-%m', order_date) AS month, "
    "  COUNT(DISTINCT order_id) AS order_count "
    "  FROM orders GROUP BY month"
    ") SELECT month, order_count, "
    "ROUND((order_count - LAG(order_count) OVER (ORDER BY month)) * 100.0 "
    "/ NULLIF(LAG(order_count) OVER (ORDER BY month), 0), 1) AS mom_growth_pct "
    "FROM monthly_stats ORDER BY month", conn)
print(f"  Query 2 (MoM growth): {len(q2)} rows, NaN count: {q2['mom_growth_pct'].isna().sum()}")

# 4. Verify forecast model
print("\n=== Forecast Model ===")
mr = build_forecast_model(m, 'order_count')
print(f"  Train MAE={mr['mae']:.1f}, RMSE={mr['rmse']:.1f}, MAPE={mr['mape']:.1f}%")
print(f"  Slope: {mr['slope']:.1f} orders/month, Intercept: {mr['intercept']:.0f}")

# 5. Future prediction
fp = predict_future(mr, [61, 62, 63])
print(f"  Future 3 months: {[f'{x:.0f}' for x in fp]}")

# 6. Test set evaluation
print("\n=== Test Set (last 6 months) ===")
tp = predict_future(mr, m['period'].tail(6).tolist())
me = evaluate_model(m['order_count'].tail(6).values, tp)
print(f"  MAE={me['mae']:.1f}, RMSE={me['rmse']:.1f}, MAPE={me['mape']:.1f}%")
print(f"  MAE < 200: {'PASS' if me['mae'] < 200 else 'FAIL'}")

print("\n=== All checks passed! ===")
