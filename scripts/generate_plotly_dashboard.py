"""Generate an interactive HTML dashboard with Plotly charts."""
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
m["month_short"] = m["month"].str[5:]  # "MM"

# ── Color palette ──────────────────────────────────────────────────────────
PRIMARY = "#2563EB"
ACCENT = "#F59E0B"
DANGER = "#EF4444"
SUCCESS = "#10B981"
BG = "#F8FAFC"
CARD_BG = "#FFFFFF"
TEXT = "#1E293B"
TEXT_LIGHT = "#64748B"
GRID = "#E2E8F0"

# ═══════════════════════════════════════════════════════════════════════════
# KPI ROW
# ═══════════════════════════════════════════════════════════════════════════
kpi_cards = []
kpi_items = [
    ("Total Orders", f"{D['kpi']['total_orders']:,}", "📦", PRIMARY),
    ("Total Sales", f"${D['kpi']['total_sales']:,.0f}", "💰", SUCCESS),
    ("Total Profit", f"${D['kpi']['total_profit']:,.0f}", "📈", ACCENT),
    ("Date Range", D["kpi"]["date_range"], "📅", TEXT_LIGHT),
    ("Categories", str(D["kpi"]["categories"]), "🏷️", TEXT_LIGHT),
    ("Regions", str(D["kpi"]["regions"]), "🌍", TEXT_LIGHT),
]
for title, value, icon, color in kpi_items:
    kpi_cards.append(f"""
    <div class="kpi-card">
        <div class="kpi-icon">{icon}</div>
        <div class="kpi-title">{title}</div>
        <div class="kpi-value" style="color:{color}">{value}</div>
    </div>""")

# ═══════════════════════════════════════════════════════════════════════════
# CHART 1: Monthly Orders + Sales (dual-axis)
# ═══════════════════════════════════════════════════════════════════════════
fig1 = go.Figure()
fig1.add_trace(go.Scatter(
    x=m["month"], y=m["order_count"], name="Orders",
    line=dict(color=PRIMARY, width=2.5), mode="lines+markers",
    marker=dict(size=5), hovertemplate="Month: %{x}<br>Orders: %{y}<extra></extra>",
))
fig1.add_trace(go.Bar(
    x=m["month"], y=m["total_sales"]/1000, name="Sales ($K)",
    marker_color=ACCENT, opacity=0.6, hovertemplate="Month: %{x}<br>Sales: $%{y:.0f}K<extra></extra>",
))
fig1.update_layout(
    title="<b>Monthly Orders & Sales</b>",
    height=420, paper_bgcolor=CARD_BG, plot_bgcolor=CARD_BG,
    font=dict(family="Inter, sans-serif", size=12),
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
    margin=dict(l=50, r=30, t=60, b=50),
    xaxis=dict(title="", gridcolor=GRID, tickangle=-45),
    yaxis=dict(title="Orders", gridcolor=GRID),
    yaxis2=dict(title="Sales ($K)", overlaying="y", side="right", gridcolor=GRID),
)

# ═══════════════════════════════════════════════════════════════════════════
# CHART 2: Category Pie + Region Bar
# ═══════════════════════════════════════════════════════════════════════════
fig2 = make_subplots(
    rows=1, cols=2,
    specs=[[{"type": "domain"}, {"type": "xy"}]],
    subplot_titles=("Sales Share by Category", "Sales by Region"),
)

cat_colors = {"Office Supplies": "#3B82F6", "Technology": "#8B5CF6", "Furniture": "#F59E0B"}
fig2.add_trace(go.Pie(
    labels=[c["name"] for c in D["category_pie"]],
    values=[c["sales"] for c in D["category_pie"]],
    hole=0.4,
    marker_colors=[cat_colors.get(c["name"], PRIMARY) for c in D["category_pie"]],
    textinfo="percent+label",
    hoverinfo="label+value+percent",
), row=1, col=1)

reg = D["region_bar"]
fig2.add_trace(go.Bar(
    x=[r["name"] for r in reg],
    y=[r["sales"] for r in reg],
    marker_color=[PRIMARY, ACCENT, SUCCESS, DANGER],
    text=[f"${r['sales']:,.0f}" for r in reg],
    textposition="outside",
    hovertemplate="Region: %{x}<br>Sales: $%{y:,.0f}<extra></extra>",
), row=1, col=2)

fig2.update_layout(
    title="<b>Category Breakdown & Regional Sales</b>",
    height=400, paper_bgcolor=CARD_BG, plot_bgcolor=CARD_BG,
    font=dict(size=12),
    showlegend=False,
    margin=dict(l=30, r=30, t=60, b=40),
    xaxis=dict(gridcolor=GRID),
    yaxis=dict(title="Sales ($)", gridcolor=GRID),
)

# ═══════════════════════════════════════════════════════════════════════════
# CHART 3: MoM Growth
# ═══════════════════════════════════════════════════════════════════════════
mom = D["mom_growth"]
colors_mom = [SUCCESS if v >= 0 else DANGER for v in mom["growth"]]
fig3 = go.Figure()
fig3.add_trace(go.Bar(
    x=mom["months"], y=mom["growth"],
    marker_color=colors_mom, opacity=0.8,
    hovertemplate="Month: %{x}<br>Growth: %{y:+.1f}%<extra></extra>",
))
fig3.add_hline(y=0, line_dash="dash", line_color=TEXT_LIGHT)
fig3.update_layout(
    title="<b>Month-over-Month Growth Rate</b>",
    height=320, paper_bgcolor=CARD_BG, plot_bgcolor=CARD_BG,
    font=dict(size=12),
    margin=dict(l=50, r=30, t=60, b=80),
    xaxis=dict(title="", gridcolor=GRID, tickangle=-45),
    yaxis=dict(title="Growth (%)", gridcolor=GRID),
)

# ═══════════════════════════════════════════════════════════════════════════
# CHART 4: Forecast
# ═══════════════════════════════════════════════════════════════════════════
fc = D["forecast"]
periods = fc["periods"]
actual = fc["actual"]
predicted = fc["predicted"]
train_end = periods[17]  # period 18 = index 17

fig4 = go.Figure()
# Train area
fig4.add_trace(go.Scatter(
    x=[p for p in periods if p <= train_end],
    y=[predicted[i] for i in range(len(periods)) if periods[i] <= train_end],
    name="Model Fit (Train)", line=dict(color=PRIMARY, width=2.5),
    mode="lines+markers", marker=dict(size=4),
    hovertemplate="Period %{x}: Predicted %{y:.0f}<extra></extra>",
))
fig4.add_trace(go.Scatter(
    x=[p for p in periods if p <= train_end],
    y=[actual[i] for i in range(len(periods)) if periods[i] <= train_end],
    name="Actual (Train)", mode="markers", marker=dict(color=PRIMARY, size=5, symbol="circle"),
    hovertemplate="Period %{x}: Actual %{y}<extra></extra>",
))
# Test area
fig4.add_trace(go.Scatter(
    x=[p for p in periods if p > train_end],
    y=[predicted[i] for i in range(len(periods)) if periods[i] > train_end],
    name="Extrapolation", line=dict(color=ACCENT, width=2, dash="dash"),
    hovertemplate="Period %{x}: Predicted %{y:.0f}<extra></extra>",
))
fig4.add_trace(go.Scatter(
    x=[p for p in periods if p > train_end],
    y=[actual[i] for i in range(len(periods)) if periods[i] > train_end],
    name="Actual (Test)", mode="markers", marker=dict(color=DANGER, size=7, symbol="diamond"),
    hovertemplate="Period %{x}: Actual %{y}<extra></extra>",
))
# Future
fig4.add_trace(go.Scatter(
    x=fc["future_labels"], y=fc["future_values"],
    name="Future Prediction", line=dict(color=SUCCESS, width=2.5, dash="dot"),
    mode="lines+markers", marker=dict(size=8, symbol="triangle-right"),
    hovertemplate="Month: %{x}<br>Predicted: %{y:.0f}<extra></extra>",
))

# Shaded regions
first_period = periods[0]
fig4.add_vrect(x0=first_period, x1=train_end+0.5, fillcolor="rgba(16,185,129,0.08)", opacity=1)

fig4.update_layout(
    title="<b>Sales Volume Forecast — Linear Regression Model</b>" +
          f"<br><sup style='color:{TEXT_LIGHT};font-size:13px'>Train MAE: {fc['mae']} | Test MAE: {fc['test_mae']} | MAPE: {fc['test_mape']}%</sup>",
    height=440, paper_bgcolor=CARD_BG, plot_bgcolor=CARD_BG,
    font=dict(size=12),
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
    margin=dict(l=50, r=30, t=80, b=50),
    xaxis=dict(title="Period", gridcolor=GRID, tickmode="array", tickvals=periods, ticktext=[p if p <= train_end else f"+{p-train_end}" for p in periods]),
    yaxis=dict(title="Order Count", gridcolor=GRID),
)

# ═══════════════════════════════════════════════════════════════════════════
# CHART 5: Embedded figures
# ═══════════════════════════════════════════════════════════════════════════
fig_sections = ""
for fname, b64 in D.get("figures", {}).items():
    fig_sections += f"""
    <div class="figure-section">
        <h3>{fname.replace('_', ' ').replace('.png', '').title()}</h3>
        <img src="data:image/png;base64,{b64}" alt="{fname}" style="max-width:100%;border-radius:12px;box-shadow:0 2px 12px rgba(0,0,0,0.08)">
    </div>"""

# ═══════════════════════════════════════════════════════════════════════════
# BUSINESS INSIGHTS
# ═══════════════════════════════════════════════════════════════════════════
q4_info = D["q4"]
insights_html = f"""
<div class="insight-card" style="border-left-color:{ACCENT}">
    <h4>🎯 Q4 Seasonal Spike</h4>
    <p>Q4 months average <b>{q4_info['q4_avg']:.0f} orders</b> vs <b>{q4_info['non_q4_avg']:.0f}</b> in other months — a <b style="color:{DANGER}">+{q4_info['lift']:.1f}% lift</b>. Recommend increasing inventory 25-30% starting in August.</p>
</div>
<div class="insight-card" style="border-left-color:{SUCCESS}">
    <h4>📊 Forecast Accuracy</h4>
    <p>Linear regression model achieves <b>MAE = {fc['test_mae']} orders</b> on test set (MAPE = {fc['test_mape']}%). Slope of <b>+{fc['slope']:.1f} orders/month</b> indicates steady growth trend. Baseline sufficient for operational planning.</p>
</div>
<div class="insight-card" style="border-left-color:{PRIMARY}">
    <h4>📈 Category Strategy</h4>
    <p>Office Supplies leads in volume ({D['category_pie'][0]['share']}% of sales), while Furniture commands highest average order value. Consider differentiated promotional strategies per category.</p>
</div>
<div class="insight-card" style="border-left-color:#8B5CF6">
    <h4>🔮 Next Quarter Outlook</h4>
    <p>Predicted orders for next 3 months: <b>{', '.join(f'{l}~{v}' for l,v in zip(fc['future_labels'], fc['future_values']))}</b>. Trend suggests continued upward trajectory.</p>
</div>"""

# ═══════════════════════════════════════════════════════════════════════════
# MODEL METRICS TABLE
# ═══════════════════════════════════════════════════════════════════════════
model_table = f"""
<table class="metric-table">
    <thead><tr><th>Metric</th><th>Train Set</th><th>Test Set (Last 6 Months)</th></tr></thead>
    <tbody>
        <tr><td>MAE (Mean Absolute Error)</td><td>{fc['mae']:.1f} orders</td><td>{fc['test_mae']:.1f} orders ✅</td></tr>
        <tr><td>RMSE (Root Mean Square Error)</td><td>{fc['rmse']:.1f} orders</td><td>{fc['test_rmse']:.1f} orders</td></tr>
        <tr><td>MAPE (Accuracy %)</td><td>{fc['mape']:.1f}%</td><td>{fc['test_mape']:.1f}%</td></tr>
        <tr><td>Trend (Slope)</td><td colspan="2">{fc['slope']:.2f} orders/month (intercept: {fc['intercept']:.0f})</td></tr>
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
<title>Sales Forecasting Dashboard</title>
<script src="https://cdn.plot.ly/plotly-2.35.0.min.js"></script>
<style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Roboto, sans-serif;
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
    .kpi-title {{ font-size: 12px; color: {TEXT_LIGHT}; text-transform: uppercase; letter-spacing: 0.5px; }}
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
        margin-bottom: 24px;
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
        <h1>📊 E-commerce Sales Analytics & Forecasting Dashboard</h1>
        <p>End-to-end analysis of 10,000+ orders using SQL exploration, statistical modeling, and predictive analytics. Built with Python, SQLite, scikit-learn, and Plotly.</p>
        <span class="badge">Data: 2016–2020 &nbsp;•&nbsp; 10,000+ Orders &nbsp;•&nbsp; 3 Categories &nbsp;•&nbsp; 4 Regions</span>
    </div>

    <!-- KPI Row -->
    <div class="kpi-row">
        {''.join(kpi_cards)}
    </div>

    <!-- Chart 1: Monthly Trends -->
    <div class="chart-section">
        <h2>Monthly Sales & Order Trends</h2>
        {fig1.to_html(full_html=False, config={'displayModeBar': False}, div_id='chart1')}
    </div>

    <!-- Chart 2: Category + Region -->
    <div class="chart-section">
        <h2>Category Breakdown & Regional Performance</h2>
        {fig2.to_html(full_html=False, config={'displayModeBar': False}, div_id='chart2')}
    </div>

    <!-- Chart 3: MoM Growth -->
    <div class="chart-section">
        <h2>Month-over-Month Growth Rate</h2>
        {fig3.to_html(full_html=False, config={'displayModeBar': False}, div_id='chart3')}
    </div>

    <!-- Chart 4: Forecast -->
    <div class="chart-section">
        <h2>Predictive Model — Linear Regression Forecast</h2>
        {fig4.to_html(full_html=False, config={'displayModeBar': False}, div_id='chart4')}
    </div>

    <!-- Business Insights -->
    <div class="chart-section">
        <h2>Business Insights & Recommendations</h2>
        <div class="insight-grid">
            {insights_html}
        </div>
    </div>

    <!-- Model Metrics -->
    <div class="chart-section">
        <h2>Model Performance</h2>
        {model_table}
    </div>

    <!-- Embedded Static Figures -->
    <div class="figure-section">
        <h2>📁 Original Analysis Figures</h2>
        {fig_sections}
    </div>

    <!-- Footer -->
    <div class="footer">
        <p>Sales Forecasting Portfolio Project &bull; Python &middot; SQL &middot; scikit-learn &middot; Plotly</p>
        <p style="margin-top:8px"><a href="https://github.com/santifer/cv-santiago">View more projects →</a></p>
    </div>

</div>
</body>
</html>"""

out_path = os.path.join(FIGURES_DIR, "dashboard.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)
print(f"[OK] Dashboard saved: {out_path}")
