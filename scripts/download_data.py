"""
Generate synthetic Superstore Sales dataset.

This script generates ~10,000 orders that mirror the structure and
distribution of the Kaggle Superstore Sales dataset:
  - Date range: 2016-01-01 to 2020-12-31
  - Categories: Furniture, Office Supplies, Technology
  - Sub-categories: ARMS, BOOKS, CHAIRS, FURNISHINGS, LABELS,
                    MACHINE, PAPER, PHONES, ACCESSORIES, APPLIANCES,
                    BINDERS, COVERS, ENVELOPES, FASTENERS,
                    INSTRUMENTS, SCREWS, SUPPLIES, TABLES
  - Regions: Central, East, South, West
  - Segments: Consumer, Corporate, Home Office
  - Q4 seasonality: November-December show ~25-35% higher order volume

This is synthetic data generated for portfolio/demo purposes.
For production use, replace with the real Kaggle dataset:
  https://www.kaggle.com/datasets/stuckinaloop/superstore-sales

Usage:
    python scripts/download_data.py
"""

import os
import random
import datetime

import pandas as pd
import numpy as np

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
CSV_PATH = os.path.join(DATA_DIR, "superstore_orders.csv")

# --- Superstore-like schema ---
CATEGORIES = {
    "Furniture": ["Chairs", "Tables", "Bookcases", "Furnishings"],
    "Office Supplies": ["Binders", "Paper", "Envelopes", "Labels",
                         "Storage", "Appliances", "Art", "Supplies"],
    "Technology": ["Phones", "Copiers", "Accessories", "Machines"],
}

REGIONS = ["Central", "East", "South", "West"]
SEGMENTS = ["Consumer", "Corporate", "Home Office"]

# Ship modes
SHIP_MODES = ["Standard Class", "Second Class", "First Class", "Same Day"]

# Customer name prefixes/suffixes for realism
FIRST_NAMES = [
    "James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael",
    "Linda", "David", "Elizabeth", "William", "Barbara", "Richard", "Susan",
    "Joseph", "Jessica", "Thomas", "Sarah", "Charles", "Karen",
]
LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez",
    "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
]


def _random_customer_id():
    """Generate a fake customer ID like C-XXXXX."""
    return f"C-{random.randint(10000, 99999)}"


def _generate_names(count=200):
    """Pre-generate customer names using itertools product for guaranteed uniqueness."""
    import itertools
    pairs = list(itertools.product(FIRST_NAMES, LAST_NAMES))
    # Pad if not enough unique pairs
    while len(pairs) < count:
        pairs.extend((f"{fn}-{i}", ln) for fn, ln in pairs for i in range(1, 4))
    rng = random.Random(42)
    rng.shuffle(pairs)
    return [f"{fn} {ln}" for fn, ln in pairs[:count]]


def _generate_product_names():
    """Generate realistic product names per sub-category."""
    adj = ["Ergonomic", "Deluxe", "Premium", "Basic", "Compact",
           "Heavy-Duty", "Portable", "Professional", "Standard", "Ultra"]
    material = ["Wood", "Metal", "Plastic", "Leather", "Fabric",
                "Glass", "Steel", "Bamboo", "Cardboard", "Aluminum"]
    color = ["Black", "White", "Brown", "Blue", "Red", "Gray", "Natural"]
    size = ["Small", "Medium", "Large", "Extra Large", "Mini", "Full"]

    products = {}
    for cat, subs in CATEGORIES.items():
        products[cat] = {}
        for sub in subs:
            # Generate exactly 10 unique product names
            names_set = set()
            for a in adj[:5]:
                for m in material[:3]:
                    for c in color[:2]:
                        for s in size[:2]:
                            name = f"{a} {m} {c} {sub} {s}"
                            if len(names_set) >= 10:
                                break
                            names_set.add(name)
                        if len(names_set) >= 10:
                            break
                    if len(names_set) >= 10:
                        break
            products[cat][sub] = sorted(names_set)
    return products


def _generate_data(n_orders=10000):
    """Generate synthetic order data with realistic distributions."""
    rng = np.random.RandomState(42)
    random.seed(42)

    customer_names = _generate_names()
    product_names = _generate_product_names()

    # Date range: 2016-2020
    start_date = datetime.date(2016, 1, 1)
    end_date = datetime.date(2020, 12, 31)
    delta_days = (end_date - start_date).days

    # Q4 seasonality multiplier by month
    # Jan=1.0, ..., Nov=1.35, Dec=1.30, Oct=1.05
    month_multiplier = {
        1: 0.90, 2: 0.85, 3: 0.95, 4: 1.00,
        5: 1.05, 6: 1.00, 7: 0.95, 8: 0.95,
        9: 1.05, 10: 1.10, 11: 1.35, 12: 1.30,
    }

    # Year-over-year growth
    year_multiplier = {2016: 0.85, 2017: 0.95, 2018: 1.0, 2019: 1.08, 2020: 1.15}

    # Category weights (furniture sells most)
    cat_weights = {"Furniture": 0.30, "Office Supplies": 0.40, "Technology": 0.30}

    records = []
    customers_used = set()

    # Calculate target orders per month based on seasonality
    total_target = n_orders
    monthly_weights = []
    for year in range(2016, 2021):
        for month in range(1, 13):
            w = month_multiplier[month] * year_multiplier[year]
            monthly_weights.append(w)

    monthly_weights = np.array(monthly_weights)
    monthly_weights /= monthly_weights.sum()

    orders_per_month = (monthly_weights * total_target).astype(int)
    # Adjust to hit exact total
    diff = total_target - orders_per_month.sum()
    orders_per_month[0] += diff

    order_id = 1000
    customer_idx = 0

    for idx, n in enumerate(orders_per_month):
        # Determine date
        year = 2016 + idx // 12
        month = (idx % 12) + 1

        # Generate n orders for this month
        for _ in range(n):
            order_id += 1
            day = rng.randint(1, 29)
            order_date = datetime.date(year, month, day)
            # Ship time: 2-7 days
            ship_days = rng.randint(2, 8)
            ship_date = order_date + datetime.timedelta(days=ship_days)

            # Customer
            cid = _random_customer_id()
            cname = customer_names[customer_idx % len(customer_names)]
            customer_idx += 1

            # Category & sub-category
            cat = rng.choice(list(cat_weights.keys()), p=list(cat_weights.values()))
            sub_cats = CATEGORIES[cat]
            sub_cat = rng.choice(sub_cats)

            # Product
            prod_name = rng.choice(product_names[cat][sub_cat])

            # Price varies by category
            if cat == "Technology":
                price = round(rng.uniform(20, 1000), 2)
            elif cat == "Furniture":
                price = round(rng.uniform(15, 500), 2)
            else:
                price = round(rng.uniform(2, 100), 2)

            # Quantity
            quantity = rng.randint(1, 10)
            sales = round(price * quantity, 2)

            # Discount (higher for furniture)
            if cat == "Furniture":
                discount = round(rng.choice([0, 0, 0, 0.1, 0.2, 0.3, 0.4]), 2)
            else:
                discount = round(rng.choice([0, 0, 0, 0.05, 0.1, 0.2]), 2)

            discounted_sales = round(sales * (1 - discount), 2)
            profit = round(discounted_sales * rng.uniform(-0.1, 0.4), 2)

            region = rng.choice(REGIONS)
            segment = rng.choice(SEGMENTS, p=[0.5, 0.3, 0.2])
            ship_mode = rng.choice(SHIP_MODES)

            records.append({
                "Order ID": f"ORD-{order_id}",
                "Order Date": order_date.isoformat(),
                "Ship Date": ship_date.isoformat(),
                "Ship Mode": ship_mode,
                "Customer ID": cid,
                "Customer Name": cname,
                "Segment": segment,
                "Country": "United States",
                "Region": region,
                "Category": cat,
                "Sub-Category": sub_cat,
                "Product Name": prod_name,
                "Sales": discounted_sales,
                "Quantity": quantity,
                "Discount": discount,
                "Profit": profit,
            })

    return pd.DataFrame(records)


def main():
    os.makedirs(DATA_DIR, exist_ok=True)

    if os.path.exists(CSV_PATH):
        print(f"[OK] Data already exists: {CSV_PATH}")
        return

    print("[INFO] Generating synthetic Superstore Sales dataset...")
    print("  Source: Kaggle Superstore Sales (simulated for demo)")
    print("  https://www.kaggle.com/datasets/stuckinaloop/superstore-sales")

    df = _generate_data(n_orders=10000)
    df.to_csv(CSV_PATH, index=False)

    print(f"\n[SUMMARY]")
    print(f"  Total records:  {len(df):,}")
    print(f"  Date range:     {df['Order Date'].min()} ~ {df['Order Date'].max()}")
    print(f"  Categories:     {df['Category'].nunique()}")
    print(f"  Regions:        {df['Region'].nunique()}")

    # Group by year-month before averaging. ISO date suffixes are day numbers.
    monthly = df.groupby(df["Order Date"].str[:7])["Order ID"].nunique()
    fourth = monthly.index.str.endswith(("-10", "-11", "-12"))
    q4_avg, non_q4_avg = monthly[fourth].mean(), monthly[~fourth].mean()
    print(f"  Q4 avg monthly orders: {q4_avg:.2f}")
    print(f"  Non-Q4 avg monthly orders: {non_q4_avg:.2f}")
    print(f"  Q4 uplift: {(q4_avg/non_q4_avg - 1)*100:.2f}%")

    print(f"\n[OK] Saved to: {CSV_PATH}")


if __name__ == "__main__":
    main()
