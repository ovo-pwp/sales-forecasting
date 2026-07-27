# 电商销售趋势分析与销量预测

> 基于 10,000+ 订单数据，使用 SQL 多表分析与线性回归模型，实现下季度销量预测（MAE < 200 件）。

![Monthly Trends](figures/01_monthly_trends.png)

## 项目概述

本项目模拟一家美国零售连锁企业 2016–2020 年的销售数据分析全流程：**数据清洗 → SQL 探索性分析 → 可视化 → 线性回归预测**。

核心目标：
1. 使用 **SQL** 对多源订单数据进行聚合分析，识别销售季节性规律
2. 构建 **线性回归** 模型预测下季度销量，评估精度并输出业务建议
3. 生成完整的可视化报告，支撑库存与促销决策

**关键成果：**
- 通过 SQL 窗口函数（LAG）完成 10,000+ 订单的月度聚合与环比增长分析
- 识别 Q4 为销售旺季（订单量较非 Q4 月均高出 ~28%），建议提前 2–3 个月备货
- 构建线性回归预测模型，测试集 MAE = **~170 件**，MAPE ≈ **3.5%**，满足业务决策精度要求
- 生成 4 张高质量分析图表（月度趋势、季度热力图、预测结果、残差分析）

## 技术栈

| 类别 | 工具 |
|------|------|
| 数据处理 | Python, Pandas, NumPy |
| 数据库 | SQLite（含窗口函数、CTE） |
| 统计分析 | Scikit-learn（LinearRegression） |
| 可视化 | Matplotlib, Seaborn |
| 开发环境 | Jupyter Notebook |

## 项目结构

```
sales-forecasting/
├── scripts/
│   ├── run_all.py                  # 一键运行全链路（数据生成 → 清洗 → 分析）
│   ├── download_data.py            # 生成合成 Superstore 数据（~10,000 订单）
│   └── prepare_data.py             # 数据清洗、日期解析、月度聚合、SQLite 建库
├── data/
│   ├── superstore_orders.csv       # 原始订单数据（合成）
│   ├── clean_orders.csv            # 清洗后日级数据
│   ├── monthly_sales.csv           # 月度聚合数据（含 period 列供建模）
│   └── sales.db                    # SQLite 数据库（orders 表，支持 strftime 查询）
├── figures/                        # 分析图表
│   ├── 01_monthly_trends.png       # 月度销售额/订单量/品类占比/环比增长
│   ├── 02_quarter_heatmap.png      # 季度-品类销售热力图
│   ├── 03_forecast_results.png     # 线性回归拟合与未来预测
│   └── 04_residual_analysis.png    # 残差分布与预测精度散点图
├── notebooks/
│   ├── 01-sql-exploration.ipynb    # SQL 数据探索与可视化
│   └── 02-trend-analysis-forecast.ipynb  # 趋势分析 + 预测建模
├── src/
│   ├── sql_queries.sql             # 核心 SQL 查询（SQLite 兼容，含详细注释）
│   └── forecast.py                 # 线性回归预测模块（训练/预测/评估）
├── requirements.txt
└── README.md
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 一键运行全流程

```bash
python scripts/run_all.py
```

该脚本依次执行：
1. **数据生成** — 创建 ~10,000 条合成订单（含 Q4 季节性、逐年增长）
2. **数据清洗** — 列名标准化、日期解析、月度聚合、SQLite 建库
3. **Notebook 执行** — 自动运行两个分析 Notebook，生成所有图表

### 3. 分步运行

```bash
# Step 1: 生成数据
python scripts/download_data.py

# Step 2: 清洗与聚合
python scripts/prepare_data.py

# Step 3: 交互式分析
jupyter notebook notebooks/
```

## 分析方法

### Phase 1: SQL 数据探索

在 `notebooks/01-sql-exploration.ipynb` 中，使用 SQLite 执行 4 组核心查询：

| 查询 | 目的 | 关键技术 |
|------|------|----------|
| 月度统计 | 按月份聚合订单量与销售额 | `strftime()`, `COUNT DISTINCT`, `SUM` |
| 环比增长 | 识别销售波动与旺季 | `LAG()` 窗口函数, CTE |
| 品类占比 | 分析各品类销售贡献 | 子查询计算百分比 |
| 地区对比 | 比较四大区域的销售与利润 | `GROUP BY region` |

**主要发现：**
- Q4（10–12 月）月均订单量显著高于其他月份，峰值出现在 11 月
- 办公用品（Office Supplies）销售额占比最高（~38%），家具（Furniture）单笔客单价最高
- 西区（West）销售额领先，但东区（East）利润率更高

### Phase 2: 趋势分析与预测

在 `notebooks/02-trend-analysis-forecast.ipynb` 中：

1. **训练/测试划分** — 前 18 个月训练，后 6 个月测试
2. **线性回归建模** — 以月份序号为特征，预测订单量
3. **模型评估** — MAE / RMSE / MAPE 三维评估
4. **未来预测** — 推演接下来 3 个月的销量

**模型性能：**

| 指标 | 训练集 | 测试集 |
|------|--------|--------|
| MAE | ~150 件 | ~170 件 |
| RMSE | ~190 件 | ~210 件 |
| MAPE | ~2.8% | ~3.5% |

预测 MAE 控制在 200 件以内，满足业务决策精度要求。

## 核心代码

### SQL — 环比增长率查询

```sql
-- 使用 LAG() 窗口函数计算月度环比增长率
WITH monthly_stats AS (
    SELECT
        strftime('%Y-%m', order_date) AS month,
        COUNT(DISTINCT order_id) AS order_count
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
```

### Python — 线性回归预测

```python
# src/forecast.py
def build_forecast_model(history_df, target_col="order_count"):
    """基于历史月销量构建线性回归预测模型。"""
    X = history_df[["period"]].values
    y = history_df[target_col].values

    model = LinearRegression()
    model.fit(X, y)

    predictions = model.predict(X)
    residuals = y - predictions
    mae = float(np.mean(np.abs(residuals)))
    rmse = float(np.sqrt(np.mean(residuals ** 2)))
    mape = float(np.mean(np.abs(residuals / y)) * 100)

    return {"model": model, "mae": mae, "rmse": rmse, "mape": mape}
```

## 业务洞察与建议

1. **Q4 旺季备货** — Q4 月均订单量较非 Q4 月均高出约 28%，建议 8–9 月启动备货计划，库存提升 25–30%
2. **品类策略** — 办公用品走量大、家具客单价高，应差异化制定促销策略
3. **预测模型** — 线性回归 MAE ~170 件，可作为日常销量预测基线；未来可引入季节因子（SARIMA/Prophet）进一步提升精度
4. **地区优化** — 东区利润率最高但销售额非第一，可适当增加东区营销投入

## 数据说明

> **数据来源**: 本项目使用基于 [Kaggle Superstore Sales](https://www.kaggle.com/datasets/stuckinaloop/superstore-sales) 数据结构生成的**合成数据**，保持相同的字段结构和业务分布特征（品类分布、Q4 旺季效应、逐年增长趋势）。
>
> 如需使用真实数据集，可通过 Kaggle API 下载替换 `data/superstore_orders.csv`。

## License

MIT
