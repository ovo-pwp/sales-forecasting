"""Generate an interactive Chinese dashboard with Plotly charts."""
import os
import json
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
FIGURES_DIR = os.path.join(BASE_DIR, "figures")
JSON_PATH = os.path.join(FIGURES_DIR, "dashboard_data.json")

with open(JSON_PATH, "r", encoding="utf-8") as f:
    D = json.load(f)

m = pd.read_csv(os.path.join(DATA_DIR, "monthly_sales.csv"))

# ── Color palette ──────────────────────────────────────────────────────────
PRIMARY = "#2563EB"
ACCENT = "#F59E0B"
DANGER = "#EF4444"
SUCCESS = "#10B981"
PURPLE = "#8B5CF6"
BG = "#F8FAFC"
CARD_BG = "#FFFFFF"
TEXT = "#1E293B"
TEXT_LIGHT = "#64748B"
GRID = "#E2E8F0"

# ═══════════════════════════════════════════════════════════════════════════
# KPI CARDS
# ═══════════════════════════════════════════════════════════════════════════
kpi_cards = [
    ("总订单量", f"{D['kpi']['total_orders']:,}", "📦"),
    ("总销售额", f"${D['kpi']['total_sales']:,.0f}", "💰"),
    ("总利润", f"${D['kpi']['total_profit']:,.0f}", "📈"),
    ("时间跨度", D["kpi"]["date_range"], "📅"),
    ("商品品类", str(D["kpi"]["categories"]), "🏷️"),
    ("销售地区", str(D["kpi"]["regions"]), "🌍"),
]
kpi_html = ""
for title, value, icon in kpi_cards:
    kpi_html += f"""
    <div class="kpi-card">
        <div class="kpi-icon">{icon}</div>
        <div class="kpi-title">{title}</div>
        <div class="kpi-value">{value}</div>
    </div>"""

# ═══════════════════════════════════════════════════════════════════════════
# CHART 1: Monthly Orders + Sales
# ═══════════════════════════════════════════════════════════════════════════
fig1 = go.Figure()
fig1.add_trace(go.Scatter(
    x=m["month"], y=m["order_count"], name="订单量",
    line=dict(color=PRIMARY, width=2.5), mode="lines+markers",
    marker=dict(size=5),
    hovertemplate="月份: %{x}<br>订单量: %{y}<extra></extra>",
))
fig1.add_trace(go.Bar(
    x=m["month"], y=m["total_sales"]/1000, yaxis="y2", name="销售额（千）",
    marker_color=ACCENT, opacity=0.6,
    hovertemplate="月份: %{x}<br>销售额: $%{y:.0f}K<extra></extra>",
))
fig1.update_layout(
    title="<b>月度订单量与销售额趋势</b>",
    height=420, paper_bgcolor=CARD_BG, plot_bgcolor=CARD_BG,
    font=dict(family="Microsoft YaHei, SimHei, sans-serif", size=12),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, font=dict(size=12)),
    margin=dict(l=50, r=30, t=60, b=50),
    xaxis=dict(title="", gridcolor=GRID, tickangle=-45, tickfont=dict(size=10)),
    yaxis=dict(title="订单量", gridcolor=GRID),
    yaxis2=dict(title="销售额 ($K)", overlaying="y", side="right", gridcolor=GRID),
)

# ═══════════════════════════════════════════════════════════════════════════
# CHART 2: Category Pie + Region Bar
# ═══════════════════════════════════════════════════════════════════════════
fig2 = make_subplots(
    rows=1, cols=2,
    specs=[[{"type": "domain"}, {"type": "xy"}]],
    subplot_titles=("品类销售占比", "各地区销售额对比"),
)

# 品类中文名映射
cat_cn = {"Office Supplies": "办公用品", "Technology": "科技产品", "Furniture": "家具"}
cat_colors_map = {"办公用品": "#3B82F6", "科技产品": "#8B5CF6", "家具": "#F59E0B"}
cat_labels = [cat_cn.get(c["name"], c["name"]) for c in D["category_pie"]]
cat_vals = [c["sales"] for c in D["category_pie"]]
cat_markers = [cat_colors_map.get(l, PRIMARY) for l in cat_labels]

fig2.add_trace(go.Pie(
    labels=cat_labels,
    values=cat_vals,
    hole=0.4,
    marker_colors=cat_markers,
    textinfo="percent+label",
    hoverinfo="label+value+percent",
), row=1, col=1)

reg = D["region_bar"]
region_cn = {"Central": "中部", "East": "东部", "South": "南部", "West": "西部"}
region_labels = [region_cn.get(r["name"], r["name"]) for r in reg]
region_colors_map = {"中部": PRIMARY, "西部": ACCENT, "东部": SUCCESS, "南部": PURPLE}
region_bar_colors = [region_colors_map.get(r, PRIMARY) for r in region_labels]

fig2.add_trace(go.Bar(
    x=region_labels,
    y=[r["sales"] for r in reg],
    marker_color=region_bar_colors,
    text=[f"${r['sales']:,.0f}" for r in reg],
    textposition="outside",
    hovertemplate="地区: %{x}<br>销售额: $%{y:,.0f}<extra></extra>",
), row=1, col=2)

fig2.update_layout(
    title="<b>品类分布与地区销售</b>",
    height=400, paper_bgcolor=CARD_BG, plot_bgcolor=CARD_BG,
    font=dict(family="Microsoft YaHei, SimHei, sans-serif", size=12),
    showlegend=False,
    margin=dict(l=30, r=30, t=60, b=40),
    xaxis=dict(gridcolor=GRID, tickfont=dict(size=11)),
    yaxis=dict(title="销售额 ($)", gridcolor=GRID),
)

# ═══════════════════════════════════════════════════════════════════════════
# CHART 3: MoM Growth
# ═══════════════════════════════════════════════════════════════════════════
mom = D["mom_growth"]
colors_mom = [SUCCESS if v is None or v >= 0 else DANGER for v in mom["growth"]]
fig3 = go.Figure()
fig3.add_trace(go.Bar(
    x=mom["months"], y=mom["growth"],
    marker_color=colors_mom, opacity=0.8,
    hovertemplate="月份: %{x}<br>环比增长: %{y:+.1f}%<extra></extra>",
))
fig3.add_hline(y=0, line_dash="dash", line_color=TEXT_LIGHT)
fig3.update_layout(
    title="<b>月度环比增长率</b>",
    height=320, paper_bgcolor=CARD_BG, plot_bgcolor=CARD_BG,
    font=dict(family="Microsoft YaHei, SimHei, sans-serif", size=12),
    margin=dict(l=50, r=30, t=60, b=80),
    xaxis=dict(title="", gridcolor=GRID, tickangle=-45, tickfont=dict(size=10)),
    yaxis=dict(title="增长率 (%)", gridcolor=GRID),
)

# ═══════════════════════════════════════════════════════════════════════════
# CHART 4: Forecast
# ═══════════════════════════════════════════════════════════════════════════
fc = D["forecast"]
periods = fc["periods"]
actual = fc["actual"]
predicted = fc["predicted"]
train_end = fc["train_end"]

fig4 = go.Figure()
# Train
fig4.add_trace(go.Scatter(
    x=[p for p in periods if p <= train_end],
    y=[predicted[i] for i in range(len(periods)) if periods[i] <= train_end],
    name="模型拟合（训练集）", line=dict(color=PRIMARY, width=2.5),
    mode="lines+markers", marker=dict(size=4),
    hovertemplate="期号 %{x}: 预测 %{y:.0f}<extra></extra>",
))
fig4.add_trace(go.Scatter(
    x=[p for p in periods if p <= train_end],
    y=[actual[i] for i in range(len(periods)) if periods[i] <= train_end],
    name="实际值（训练集）", mode="markers", marker=dict(color=PRIMARY, size=5, symbol="circle"),
    hovertemplate="期号 %{x}: 实际 %{y}<extra></extra>",
))
# Test
fig4.add_trace(go.Scatter(
    x=[p for p in periods if p > train_end],
    y=[predicted[i] for i in range(len(periods)) if periods[i] > train_end],
    name="模型外推（测试集）", line=dict(color=ACCENT, width=2, dash="dash"),
    hovertemplate="期号 %{x}: 预测 %{y:.0f}<extra></extra>",
))
fig4.add_trace(go.Scatter(
    x=[p for p in periods if p > train_end],
    y=[actual[i] for i in range(len(periods)) if periods[i] > train_end],
    name="实际值（测试集）", mode="markers", marker=dict(color=DANGER, size=7, symbol="diamond"),
    hovertemplate="期号 %{x}: 实际 %{y}<extra></extra>",
))
# Future
fig4.add_trace(go.Scatter(
    x=[61, 62, 63], y=fc["future_values"],
    name="未来预测", line=dict(color=SUCCESS, width=2.5, dash="dot"),
    mode="lines+markers", marker=dict(size=8, symbol="triangle-right"),
    hovertemplate="月份: %{x}<br>预测: %{y:.0f}<extra></extra>",
))

# 训练集区域高亮
fig4.add_trace(go.Scatter(x=periods[-6:], y=fc["seasonal"], mode="lines+markers",
                          name="去年同月（测试期）", line=dict(color="#168474", dash="dot")))
first_period = periods[0]
fig4.add_vrect(x0=first_period, x1=train_end+0.5, fillcolor="rgba(37,99,235,0.06)", opacity=1)

fig4.update_layout(
    title="<b>订单量预测 — 线性回归模型</b>" +
          f"<br><sup style='color:{TEXT_LIGHT};font-size:13px'>训练集 MAE: {fc['mae']} | 测试集 MAE: {fc['test_mae']} | MAPE: {fc['test_mape']}%</sup>",
    height=440, paper_bgcolor=CARD_BG, plot_bgcolor=CARD_BG,
    font=dict(family="Microsoft YaHei, SimHei, sans-serif", size=12),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, font=dict(size=11)),
    margin=dict(l=50, r=30, t=80, b=50),
    xaxis=dict(title="期号", gridcolor=GRID, tickmode="array", tickvals=periods[::6] + [61], ticktext=m["month"].tolist()[::6] + fc["future_labels"][:1]),
    yaxis=dict(title="订单量", gridcolor=GRID),
)

# ═══════════════════════════════════════════════════════════════════════════
# CHART 5: Embedded figures
# ═══════════════════════════════════════════════════════════════════════════
fig_sections = ""
for fname, b64 in D.get("figures", {}).items():
    title_cn = fname.replace("01_", "").replace("02_", "").replace("03_", "").replace("04_", "")
    title_cn = title_cn.replace("_", " ").replace(".png", "")
    title_cn = title_cn.title()
    fig_sections += f"""
    <div class="figure-section">
        <h3>{title_cn}</h3>
        <img src="data:image/png;base64,{b64}" alt="{fname}" style="max-width:100%;border-radius:12px;box-shadow:0 2px 12px rgba(0,0,0,0.08)">
    </div>"""

# ═══════════════════════════════════════════════════════════════════════════
# BUSINESS INSIGHTS
# ═══════════════════════════════════════════════════════════════════════════
q4_info = D["q4"]
insights_html = f"""
<div class="insight-card" style="border-left-color:{ACCENT}">
    <h4>🎯 Q4 旺季特征</h4>
    <p>第四季度月均订单量比其余月份高 {q4_info['lift']:.2f}%。季度差异来自生成权重。</p>
</div>
<div class="insight-card" style="border-left-color:{SUCCESS}">
    <h4>📊 预测模型精度</h4>
    <p>留出 2020 年下半年，线性回归 MAE 为 {fc['test_mae']:.2f} 单，去年同月法为 {fc['seasonal_mae']:.2f} 单。</p>
</div>
<div class="insight-card" style="border-left-color:{PRIMARY}">
    <h4>📈 品类策略建议</h4>
    <p>按订单数查看需求，按折后销售额比较收入贡献。各品类的销售额占比见上方图表。</p>
</div>
<div class="insight-card" style="border-left-color:{PURPLE}">
    <h4>🔮 下季度展望</h4>
    <p>未来 3 个月预测订单量：<b>{', '.join(f'{l}~{v}单' for l,v in zip(fc['future_labels'], fc['future_values']))}</b>，使用全部 60 个月重新拟合，暂无实际值可供验证。</p>
</div>"""

# ═══════════════════════════════════════════════════════════════════════════
# MODEL METRICS TABLE
# ═══════════════════════════════════════════════════════════════════════════
model_table = f"""
<table class="metric-table">
    <thead><tr><th>指标</th><th>训练集</th><th>测试集（近 6 个月）</th></tr></thead>
    <tbody>
        <tr><td>MAE（平均绝对误差）</td><td>{fc['mae']:.2f} 单</td><td>{fc['test_mae']:.2f} 单</td></tr>
        <tr><td>RMSE（均方根误差）</td><td>{fc['rmse']:.2f} 单</td><td>{fc['test_rmse']:.2f} 单</td></tr>
        <tr><td>MAPE（平均绝对百分比误差）</td><td>{fc['mape']:.2f}%</td><td>{fc['test_mape']:.2f}%</td></tr>
        <tr><td>趋势（斜率）</td><td colspan="2">+{fc['slope']:.2f} 单/月（截距: {fc['intercept']:.0f}）</td></tr>
    </tbody>
</table>"""

# ═══════════════════════════════════════════════════════════════════════════
# HTML TEMPLATE
# ═══════════════════════════════════════════════════════════════════════════
html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>电商销售趋势分析与订单量预测 — 数据看板</title>
<style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Microsoft YaHei', 'PingFang SC', sans-serif;
        background: {BG};
        color: {TEXT};
        line-height: 1.6;
    }}
    .container {{ max-width: 1400px; margin: 0 auto; padding: 24px; }}

    /* Header */
    .header {{
        background: linear-gradient(135deg, #1E3A5F 0%, #2563EB 100%);
        color: white;
        padding: 40px 48px;
        border-radius: 16px;
        margin-bottom: 28px;
        box-shadow: 0 4px 24px rgba(37,99,235,0.25);
    }}
    .header h1 {{ font-size: 28px; font-weight: 700; margin-bottom: 8px; }}
    .header p {{ font-size: 15px; opacity: 0.85; max-width: 700px; }}
    .header .badge {{
        display: inline-block;
        background: rgba(255,255,255,0.15);
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 13px;
        margin-top: 12px;
    }}

    /* KPI Cards */
    .kpi-row {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 16px;
        margin-bottom: 28px;
    }}
    .kpi-card {{
        background: {CARD_BG};
        border-radius: 12px;
        padding: 20px 24px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
        border: 1px solid {GRID};
        transition: transform 0.15s, box-shadow 0.15s;
    }}
    .kpi-card:hover {{ transform: translateY(-2px); box-shadow: 0 4px 16px rgba(0,0,0,0.1); }}
    .kpi-icon {{ font-size: 24px; margin-bottom: 6px; }}
    .kpi-title {{ font-size: 12px; color: {TEXT_LIGHT}; letter-spacing: 0.5px; }}
    .kpi-value {{ font-size: 22px; font-weight: 700; margin-top: 4px; }}

    /* Chart containers */
    .chart-section {{
        background: {CARD_BG};
        border-radius: 12px;
        padding: 24px;
        margin-bottom: 24px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
        border: 1px solid {GRID};
    }}
    .chart-section h2 {{
        font-size: 16px;
        font-weight: 600;
        margin-bottom: 16px;
        color: {TEXT};
        padding-left: 4px;
    }}

    /* Insights */
    .insight-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
        gap: 16px;
        margin-bottom: 0;
    }}
    .insight-card {{
        background: {CARD_BG};
        border-radius: 12px;
        padding: 20px 24px;
        border-left: 4px solid {PRIMARY};
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    }}
    .insight-card h4 {{ font-size: 15px; margin-bottom: 8px; }}
    .insight-card p {{ font-size: 14px; color: {TEXT_LIGHT}; }}

    /* Metric table */
    .metric-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 14px;
    }}
    .metric-table th {{
        background: {BG};
        padding: 12px 16px;
        text-align: left;
        font-weight: 600;
        border-bottom: 2px solid {GRID};
    }}
    .metric-table td {{
        padding: 12px 16px;
        border-bottom: 1px solid {GRID};
    }}
    .metric-table tr:hover td {{ background: #F1F5F9; }}

    /* Embedded figures */
    .figure-section {{
        background: {CARD_BG};
        border-radius: 12px;
        padding: 24px;
        margin-bottom: 24px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
        border: 1px solid {GRID};
    }}
    .figure-section h3 {{
        font-size: 15px;
        margin-bottom: 16px;
        color: {TEXT};
    }}

    /* Footer */
    .footer {{
        text-align: center;
        padding: 24px;
        color: {TEXT_LIGHT};
        font-size: 13px;
    }}
    .footer a {{ color: {PRIMARY}; text-decoration: none; }}
</style>
</head>
<body>
<div class="container">

    <!-- Header -->
    <div class="header">
        <h1>📊 电商销售趋势分析与订单量预测</h1>
        <p>基于 10,000 笔合成订单，使用 SQL 探索性分析、统计建模和线性回归预测，识别销售季节性规律并输出下季度订单量预测。</p>
        <span class="badge">数据跨度: 2016–2020 &nbsp;•&nbsp; 10,000 订单 &nbsp;•&nbsp; 3 大品类 &nbsp;•&nbsp; 4 大区域</span>
    </div>

    <!-- KPI Row -->
    <div class="kpi-row">
        {kpi_html}
    </div>

    <!-- Chart 1: Monthly Trends -->
    <div class="chart-section">
        <h2>📈 月度订单量与销售额</h2>
        {fig1.to_html(full_html=False, include_plotlyjs=True, config={'displayModeBar': False}, div_id='chart1')}
    </div>

    <!-- Chart 2: Category + Region -->
    <div class="chart-section">
        <h2>🏷️ 品类分布与地区销售</h2>
        {fig2.to_html(full_html=False, include_plotlyjs=False, config={'displayModeBar': False}, div_id='chart2')}
    </div>

    <!-- Chart 3: MoM Growth -->
    <div class="chart-section">
        <h2>📉 月度环比增长率</h2>
        {fig3.to_html(full_html=False, include_plotlyjs=False, config={'displayModeBar': False}, div_id='chart3')}
    </div>

    <!-- Chart 4: Forecast -->
    <div class="chart-section">
        <h2>🔮 订单量预测 — 线性回归模型</h2>
        {fig4.to_html(full_html=False, include_plotlyjs=False, config={'displayModeBar': False}, div_id='chart4')}
    </div>

    <!-- Business Insights -->
    <div class="chart-section">
        <h2>💡 业务洞察与建议</h2>
        <div class="insight-grid">
            {insights_html}
        </div>
    </div>

    <!-- Model Metrics -->
    <div class="chart-section">
        <h2>⚙️ 模型性能评估</h2>
        {model_table}
    </div>

    <!-- Footer -->
    <div class="footer">
        <p>电商销售预测项目 &bull; Python &middot; SQL &middot; scikit-learn &middot; Plotly</p>
        <p style="margin-top:8px">数据源: Kaggle Superstore Sales（合成数据）</p>
    </div>

</div>
</body>
</html>"""

out_path = os.path.join(FIGURES_DIR, "dashboard-cn.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)
print(f"[OK] 看板已生成: {out_path}")
