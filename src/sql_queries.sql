-- ============================================================================
-- 电商销售数据 SQL 探索分析
-- ============================================================================
-- 数据库: sales.db (SQLite)
-- 表结构: orders (order_id, order_date, customer_id, region, category, sales, quantity, profit)
-- ============================================================================


-- 1. 月度销售额与订单量统计
-- 使用 strftime() 按月份聚合，COUNT DISTINCT 去重统计订单量
-- ============================================================================
SELECT
    strftime('%Y-%m', order_date) AS year_month,
    COUNT(DISTINCT order_id)      AS order_count,
    ROUND(SUM(sales), 2)          AS total_sales,
    ROUND(AVG(sales), 2)          AS avg_order_value,
    SUM(quantity)                 AS total_quantity
FROM orders
GROUP BY year_month
ORDER BY year_month;


-- 2. 月度环比增长率（使用 LAG() 窗口函数）
-- 计算每月订单量相对于上月的增长率
-- ============================================================================
WITH monthly_stats AS (
    SELECT
        strftime('%Y-%m', order_date) AS month,
        COUNT(DISTINCT order_id)      AS order_count
    FROM orders
    GROUP BY month
)
SELECT
    month,
    order_count,
    ROUND(
        (order_count - LAG(order_count) OVER (ORDER BY month)) * 100.0
        / NULLIF(LAG(order_count) OVER (ORDER BY month), 0),
        1
    ) AS mom_growth_pct
FROM monthly_stats
ORDER BY month;


-- 3. 各品类销售额占比（子查询计算百分比）
-- ============================================================================
WITH category_sales AS (
    SELECT
        category,
        ROUND(SUM(sales), 2) AS total_sales
    FROM orders
    GROUP BY category
),
total AS (
    SELECT SUM(total_sales) AS grand_total FROM category_sales
)
SELECT
    c.category,
    c.total_sales,
    ROUND(c.total_sales / t.grand_total * 100, 1) AS sales_pct
FROM category_sales c, total t
ORDER BY c.total_sales DESC;


-- 4. 各地区销售额与利润率对比
-- ============================================================================
SELECT
    region,
    COUNT(DISTINCT order_id)      AS order_count,
    ROUND(SUM(sales), 2)          AS total_sales,
    ROUND(SUM(profit), 2)         AS total_profit,
    ROUND(AVG(profit / NULLIF(sales, 0)) * 100, 1) AS profit_margin_pct
FROM orders
GROUP BY region
ORDER BY total_sales DESC;


-- 5. Q4 旺季分析（Q4 vs 非Q4 月度对比）
-- ============================================================================
WITH q4_flag AS (
    SELECT
        *,
        CASE
            WHEN CAST(strftime('%m', order_date) AS INTEGER) IN (10, 11, 12)
            THEN 'Q4'
            ELSE 'Non-Q4'
        END AS quarter_type
    FROM orders
)
SELECT
    quarter_type,
    COUNT(DISTINCT order_id)                 AS total_orders,
    COUNT(DISTINCT strftime('%Y-%m', order_date)) AS months_count,
    ROUND(COUNT(DISTINCT order_id) * 1.0 /
          COUNT(DISTINCT strftime('%Y-%m', order_date)), 1) AS avg_orders_per_month
FROM q4_flag
GROUP BY quarter_type;


-- 6. 年度增长趋势（CTE 分组）
-- ============================================================================
SELECT
    strftime('%Y', order_date) AS year,
    COUNT(DISTINCT order_id)   AS order_count,
    ROUND(SUM(sales), 2)       AS total_sales,
    ROUND(SUM(profit), 2)      AS total_profit
FROM orders
GROUP BY year
ORDER BY year;


-- 7. Top 10 子品类销售额排名
-- ============================================================================
SELECT
    "Sub-Category" AS sub_category,
    category,
    COUNT(DISTINCT order_id) AS order_count,
    ROUND(SUM(sales), 2)     AS total_sales
FROM orders
GROUP BY sub_category, category
ORDER BY total_sales DESC
LIMIT 10;
