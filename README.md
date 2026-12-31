<p align="center">
  <a href="https://ovo-pwp.github.io/sales-forecasting/"><img width="100%" src="docs/brand/cover.jpg" alt="电商订单量预测 · 趋势分析与模型评估"></a>
</p>

<p align="center">
  <strong>电商订单量预测</strong>　·　Python · SQLite · 线性回归 · SVG
</p>
<p align="center">
  <a href="https://ovo-pwp.github.io/sales-forecasting/"><strong>打开交互看板 ↗</strong></a>　·　
  <a href="docs/mobile.png">手机预览</a>　·　
  <a href="docs/analysis.md">分析说明</a>　·　
  <a href="#本地运行">本地运行</a>
</p>

用 5 年合成订单做一次按时间留出的回测，看看简单的增长趋势能否预测年末的订单高峰。

| 样本规模 | 训练期 | 测试期 | 去年同月法 MAE |
| :---: | :---: | :---: | :---: |
| **10,000 单** | **54 个月** | **6 个月** | **12.50 单 / 月** |

[![电商订单量预测桌面看板，点击进入互动页面](docs/dashboard.png)](https://ovo-pwp.github.io/sales-forecasting/)

## 哪种方法更接近年末的样本订单量？

用 2016 年 1 月至 2020 年 6 月的数据拟合直线，再预测 2020 年下半年。对照方法直接取去年同月的订单数。两种方法都只使用测试期之前的数据。

| 方法 | 平均绝对误差 MAE | 均方根误差 RMSE | 平均绝对百分比误差 MAPE |
| --- | ---: | ---: | ---: |
| 去年同月 | **12.50 单** | **12.60 单** | **6.13%** |
| 线性回归 | 22.98 单 | 29.48 单 | 10.50% |

11 月样本有 247 单，线性趋势预测约 194 单，去年同月为 232 单。对这组数据，保留季节性比只拟合直线更有效。

## 数据与方法

生成器预设了月份权重，第四季度月均订单量比其余月份高 28.82%。该结论只描述这组模拟订单。目标是每月不同订单 ID 的数量，同一订单内的商品件数不单独计入。

[数据口径与回测结果](docs/analysis.md)　·　[SQL 探索](src/sql_queries.sql)　·　[模型实现](src/forecast.py)

## 本地运行

下载项目后直接打开 [index.html](index.html) 可以离线切换预测方法、查看每月误差、比较品类和地区。

在仓库根目录用 Python 3.9 或更高版本运行独立复算脚本，只使用标准库。

```bash
python scripts/benchmark.py
```

如果已有清洗后的 60 个月汇总表，可以运行 `python scripts/benchmark.py --monthly data/monthly_sales.csv` 交叉核验。

### 从订单明细重建

在独立副本中执行下列命令。流程会重新生成本地样本、清洗表、SQLite 数据库和看板数据，再核验七组 SQL 以及预测结果。网页内置的发布快照不会被覆盖。

```bash
python -m pip install -r requirements.txt
python scripts/run_all.py
python scripts/export_figures.py
```

需要同时生成中英文交互图表、执行两份 Notebook 时，可改用 `python scripts/run_all.py --plotly --notebooks`。打开 [SQL 探索](notebooks/01-sql-exploration.ipynb) 或 [趋势与预测](notebooks/02-trend-analysis-forecast.ipynb) 可以逐步查看计算过程。详见[复算说明](docs/analysis.md)。

[样本生成](scripts/download_data.py) · [数据清洗](scripts/prepare_data.py) · [回测入口](scripts/benchmark.py) · [交互页面](index.html)

---

**数据分析作品**　·　[共享单车](https://github.com/ovo-pwp/bike-share-analysis)　/　**销售预测**　/　[客户分层](https://github.com/ovo-pwp/ecommerce-analytics)　/　[校园看板](https://github.com/ovo-pwp/campus-dashboard)

[![自动测试](https://github.com/ovo-pwp/sales-forecasting/actions/workflows/verify.yml/badge.svg?branch=mian)](https://github.com/ovo-pwp/sales-forecasting/actions/workflows/verify.yml)

<sub>MIT · OVO-PWP</sub>
