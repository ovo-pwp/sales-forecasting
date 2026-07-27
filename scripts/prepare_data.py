"""
Clean and prepare the Superstore Sales dataset.

Steps:
1. Load raw CSV from data/
2. Normalize column names to snake_case
3. Parse dates, add derived columns (year, quarter, month, period)
4. Aggregate to monthly level (order_count, total_sales)
5. Save cleaned CSV and create SQLite DB

Usage:
    python scripts/prepare_data.py
"""

import os
import sqlite3

import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
CSV_PATH = os.path.join(DATA_DIR, "superstore_orders.csv")
CLEAN_CSV_PATH = os.path.join(DATA_DIR, "clean_orders.csv")
MONTHLY_CSV_PATH = os.path.join(DATA_DIR, "monthly_sales.csv")
DB_PATH = os.path.join(DATA_DIR, "sales.db")

# Mapping from Superstore column names to our expected schema
COLUMN_MAP = {
    "Order ID": "order_id",
    "Order Date": "order_date",
    "Ship Date": "ship_date",
    "Ship Mode": "ship_mode",
    "Customer ID": "customer_id",
    "Customer Name": "customer_name",
    "Segment": "segment",
    "Country": "country",
    "Region": "region",
    "Category": "category",
    "Sub-Category": "sub_category",
    "Product Name": "product_name",
    "Sales": "sales",
    "Quantity": "quantity",
    "Discount": "discount",
    "Profit": "profit",
}


def clean_raw_data(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize columns, parse dates, add derived fields."""
    # Rename columns
    df = df.rename(columns=COLUMN_MAP)

    # Drop unnamed / duplicate columns if present
    keep_cols = [c for c in COLUMN_MAP.values() if c in df.columns]
    df = df[keep_cols]

    # Parse dates
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    df.dropna(subset=["order_date"], inplace=True)

    # Derived columns
    df["year"] = df["order_date"].dt.year
    df["quarter"] = "Q" + df["order_date"].dt.quarter.astype(str)
    df["month"] = df["order_date"].dt.strftime("%Y-%m")
    df["month_num"] = (
        (df["year"] - df["year"].min()) * 12 + df["order_date"].dt.month
    ).astype(int)

    return df


def aggregate_monthly(df: pd.DataFrame) -> pd.DataFrame:
    """Group orders by month, compute order_count and total_sales."""
    monthly = (
        df.groupby("month")
        .agg(
            order_count=("order_id", "nunique"),
            total_sales=("sales", "sum"),
            total_quantity=("quantity", "sum"),
            avg_profit=("profit", "mean"),
            total_profit=("profit", "sum"),
        )
        .reset_index()
    )
    monthly["period"] = range(1, len(monthly) + 1)
    return monthly


def save_clean_csv(df: pd.DataFrame) -> None:
    """Save cleaned daily-level orders."""
    df.to_csv(CLEAN_CSV_PATH, index=False)
    print(f"[OK] Cleaned orders: {CLEAN_CSV_PATH}  ({len(df)} rows)")


def save_monthly_csv(monthly: pd.DataFrame) -> None:
    """Save aggregated monthly sales."""
    monthly.to_csv(MONTHLY_CSV_PATH, index=False)
    print(f"[OK] Monthly sales: {MONTHLY_CSV_PATH}  ({len(monthly)} rows)")


def create_sqlite_db(df: pd.DataFrame) -> None:
    """Create SQLite database with orders table using strftime-compatible dates."""
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE orders (
            order_id TEXT PRIMARY KEY,
            order_date TEXT,
            ship_date TEXT,
            ship_mode TEXT,
            customer_id TEXT,
            customer_name TEXT,
            segment TEXT,
            country TEXT,
            region TEXT,
            category TEXT,
            sub_category TEXT,
            product_name TEXT,
            sales REAL,
            quantity INTEGER,
            discount REAL,
            profit REAL,
            year INTEGER,
            quarter TEXT,
            month TEXT,
            month_num INTEGER
        )
    """)

    # Insert data with strftime-compatible date format
    df_to_insert = df[
        [
            "order_id", "order_date", "ship_date", "ship_mode",
            "customer_id", "customer_name", "segment",
            "country", "region",
            "category", "sub_category", "product_name",
            "sales", "quantity", "discount", "profit",
            "year", "quarter", "month", "month_num",
        ]
    ].copy()
    # Format date columns safely
    for col in ["order_date", "ship_date"]:
        if col in df_to_insert.columns:
            df_to_insert[col] = pd.to_datetime(df_to_insert[col], errors="coerce").dt.strftime("%Y-%m-%d")

    df_to_insert.to_sql("orders", conn, if_exists="replace", index=False)
    conn.commit()
    conn.close()
    print(f"[OK] SQLite database: {DB_PATH}")


def main() -> None:
    if not os.path.exists(CSV_PATH):
        print(f"[ERROR] Raw data not found: {CSV_PATH}")
        print("Run: python scripts/download_data.py")
        return

    print("[INFO] Loading raw data...")
    # Try CSV first, fall back to Excel
    if CSV_PATH.endswith(".xlsx") or CSV_PATH.endswith(".xls"):
        df = pd.read_excel(CSV_PATH)
    else:
        df = pd.read_csv(CSV_PATH)

    print(f"[INFO] Loaded {len(df)} rows, {len(df.columns)} columns")
    print(f"Columns: {list(df.columns)}")

    print("\n[INFO] Cleaning data...")
    df_clean = clean_raw_data(df)

    print("\n[INFO] Aggregating to monthly level...")
    monthly = aggregate_monthly(df_clean)

    print(f"\n[SUMMARY]")
    print(f"  Total orders:      {len(df_clean):,}")
    print(f"  Date range:        {df_clean['order_date'].min()} ~ {df_clean['order_date'].max()}")
    print(f"  Months covered:    {len(monthly)}")
    print(f"  Categories:        {df_clean['category'].nunique()}")
    print(f"  Regions:           {df_clean['region'].nunique()}")

    # Print Q4 analysis
    q4_months = monthly[monthly["month"].str.contains("-1[0-2]$")]
    oct_baseline = monthly[monthly["month"] == "2019-10"]["order_count"].values
    if len(oct_baseline) > 0:
        for _, row in q4_months.iterrows():
            oct_val = oct_baseline[0]
            growth = (row["order_count"] - oct_val) / oct_val * 100
            print(f"  {row['month']} orders: {row['order_count']} ({growth:+.1f}% vs Oct)")

    save_clean_csv(df_clean)
    save_monthly_csv(monthly)
    create_sqlite_db(df_clean)
    print("\n[OK] Data preparation complete!")


if __name__ == "__main__":
    main()
