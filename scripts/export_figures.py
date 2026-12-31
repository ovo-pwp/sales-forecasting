"""Render the four documented PNG files after running scripts/run_all.py."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures"
BLUE, INDIGO, GREEN = "#2858cb", "#7750c5", "#007d70"
INK, DIM, GRID, PAPER = "#132a56", "#536589", "#dce4f2", "#fbfbf9"


def fonts():
    installed = {f.name for f in font_manager.fontManager.ttflist}
    # The regular face of Microsoft's bundled TTC may be missing from old caches.
    for font in ("Microsoft YaHei", "Noto Sans CJK SC", "Source Han Sans SC",
                 "PingFang SC", "SimHei", "WenQuanYi Zen Hei"):
        if font in installed:
            plt.rcParams.update({"font.family": font, "axes.unicode_minus": False,
                                 "font.size": 11, "text.color": INK, "axes.labelcolor": DIM})
            return
    raise RuntimeError("A Chinese font is required, e.g. Microsoft YaHei or Noto Sans CJK SC")


def chart(tag, title, subtitle):
    fig = plt.figure(figsize=(12, 6.4), facecolor=PAPER)
    fig.text(.063, .90, tag, fontsize=12, weight="bold", color=BLUE)
    fig.text(.063, .798, title, fontsize=23, weight="bold")
    fig.text(.063, .73, subtitle, color=DIM, fontsize=12)
    return fig


def axes(fig, rect):
    ax = fig.add_axes(rect, facecolor=PAPER)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=9, colors=DIM)
    ax.grid(axis="y", color=GRID, lw=.8)
    ax.set_axisbelow(True)
    return ax


def save(fig, name):
    fig.savefig(OUT / name, dpi=145)
    plt.close(fig)
    print("[OK]", name)


def monthly(d):
    months = d["monthly"]
    fig = chart("01   /   月度趋势", "五年间的订单与销售额",
                f"2016–2020 年合成数据    ·    浅蓝色区域表示每年的第四季度，订单量较其余月份月均高 {d['q4']['lift']:.2f}%")
    x = np.arange(60)
    for top, values, color, title in [
        (.43, months["orders"], BLUE, "订单量（单）"),
        (.105, np.array(months["sales"]) / 1e4, GREEN, "销售额（万）"),
    ]:
        ax = axes(fig, [.097, top, .852, .202])
        ax.set_title(title, loc="left", size=11, pad=6, weight="bold", color=color)
        ax.set_xlim(-.5, 59.5)
        ax.set_ylim(min(values)*.86, max(values)*1.12)
        for start in range(9, 60, 12):
            ax.axvspan(start-.5, start+2.5, color="#e5ecfc", zorder=0)
        ax.plot(x, values, color=color, lw=2.2, marker="o", ms=3.5)
        ax.set_xticks(np.arange(5)*12+5.5, [f"{yr} 年" for yr in range(2016,2021)])
    save(fig, "01_monthly_trends.png")


def quarter(clean):
    heat = clean.groupby(["category", "quarter"])["sales"].sum().unstack()
    heat = heat.loc[["Technology", "Furniture", "Office Supplies"], ["Q1","Q2","Q3","Q4"]] / 1e4
    share = heat.iloc[0].sum() / heat.sum().sum()
    fig = chart("02   /   品类结构", "各季度的折后销售额",
                f"2016–2020 年按季度合计    ·    科技类占全部销售额的 {share:.2%}    ·    单位为万")
    ax = axes(fig, [.166,.153,.774,.49])
    ax.grid(False)
    ax.imshow(heat, aspect="auto", vmin=0,
              cmap=LinearSegmentedColormap.from_list("sales", ["#f0f3ff","#9bb8fa","#3454c8","#36278e"]))
    ax.set_xticks(range(4), ["第一季度","第二季度","第三季度","第四季度"])
    ax.set_yticks(range(3), ["科技","家具","办公用品"])
    for i in range(3):
        for j in range(4):
            value = heat.iloc[i,j]
            ax.text(j,i,f"{value:.2f}",ha="center",va="center",fontsize=16,weight="bold",
                    color="white" if value >= heat.to_numpy().max()*.52 else INK)
    for x in [.5,1.5,2.5]:
        ax.axvline(x,color=PAPER,lw=4)
    for y in [.5,1.5]:
        ax.axhline(y,color=PAPER,lw=4)
    save(fig,"02_quarter_heatmap.png")


def comparison(fc):
    actual = np.array(fc["actual"][-6:])
    fitted = np.array(fc["predicted"][-6:])
    year_ago = np.array(fc["seasonal"])
    x = np.arange(7,13)
    fig = chart("03   /   预测对照", "2020 年下半年的实际订单与预测",
                f"前 54 个月训练，后 6 个月留出    ·    平均绝对误差    去年同月 {fc['seasonal_mae']:.2f} 单    线性回归 {fc['test_mae']:.2f} 单")
    ax = axes(fig, [.1,.137,.846,.46])
    for vals, color, style, label in [
        (actual, INK, "o-", "实际订单"), (year_ago, GREEN, "s--", "去年同月"),
        (fitted, INDIGO, "D:", "线性回归"),
    ]:
        ax.plot(x,vals,style,color=color,label=label,lw=2.6,ms=7)
    ax.set_ylim(min(fitted.min(),year_ago.min(),actual.min())*.91,max(actual.max(), year_ago.max(),fitted.max())*1.07)
    for m, val in zip(x,actual):
        ax.annotate(str(val),(m,val),xytext=(0,10),textcoords="offset points",ha="center",weight="bold")
    ax.set_xticks(x,[f"{i} 月" for i in x])
    ax.set_ylabel("月订单量（单）")
    ax.legend(loc="lower left",bbox_to_anchor=(0,1.01),ncol=3,frameon=False)
    save(fig,"03_forecast_results.png")

    fig = chart("04   /   误差分析", "2020 年下半年的逐月预测残差",
                "实际值减预测值    ·    正值表示低估，负值表示高估    ·    按未舍入预测计算")
    ax = axes(fig,[.1,.137,.846,.46])
    for shift, baseline, color, label in [
        (-.19, year_ago, GREEN, "去年同月"), (.19,fitted,INDIGO,"线性回归")
    ]:
        bars = ax.bar(x+shift,actual-baseline,width=.34,color=color,label=label)
        ax.bar_label(bars,fmt="%+.2f",padding=4,size=10)
    ax.axhline(0,lw=1,color=DIM)
    ax.margins(y=.17)
    ax.set_xticks(x,[f"{i} 月" for i in x])
    ax.set_ylabel("残差（单）")
    ax.legend(loc="lower left",bbox_to_anchor=(0,1.01),ncol=2,frameon=False)
    save(fig,"04_residual_analysis.png")


if __name__ == "__main__":
    fonts()
    data = json.loads((OUT / "dashboard_data.json").read_text(encoding="utf-8"))
    if data["forecast"]["train_end"] != 54 or len(data["monthly"]["orders"]) != 60:
        raise ValueError("Expected a 54/6 split. Run scripts/run_all.py first.")
    clean = pd.read_csv(ROOT / "data/clean_orders.csv")
    monthly(data)
    quarter(clean)
    comparison(data["forecast"])
