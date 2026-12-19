"""Create the README charts from the dbt marts in the local DuckDB database.

Run after `dbt build`:
    python scripts/make_charts.py
"""
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)

BLUE = "#257de0"
TEXT = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"

plt.rcParams.update({
    "font.size": 11,
    "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

con = duckdb.connect(str(ROOT / "olist.duckdb"), read_only=True)

# 1. Review score by delivery timing
reviews = con.execute(
    """
    select delivery_bucket, orders, avg_review_score
    from main_marts.mart_delivery_impact_on_reviews
    order by delivery_bucket
    """
).fetchall()
labels = [r[0].split(". ", 1)[1] for r in reviews]
scores = [float(r[2]) for r in reviews]
counts = [r[1] for r in reviews]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
bars = ax.bar(labels, scores, color=BLUE, width=0.6)
for bar, score, n in zip(bars, scores, counts):
    ax.text(bar.get_x() + bar.get_width() / 2, score + 0.08, f"{score:.1f}",
            ha="center", va="bottom", color=TEXT, fontsize=12, fontweight="bold")
    ax.text(bar.get_x() + bar.get_width() / 2, 0.12, f"{n:,} orders",
            ha="center", va="bottom", color="white", fontsize=9)
ax.set_ylim(0, 5)
ax.set_ylabel("Average review score (1-5)")
ax.yaxis.grid(True, color=GRID)
ax.set_axisbelow(True)
ax.set_title("Late deliveries cut review scores from 4.3 to 1.7",
             loc="left", color=TEXT, fontsize=13, fontweight="bold")
ax.set_xlabel("Delivery compared with the promised date")
fig.tight_layout()
fig.savefig(OUT / "reviews_by_delivery_timing.png")
plt.close(fig)

# 2. Monthly revenue (complete months only: Jan 2017 - Aug 2018)
monthly = con.execute(
    """
    select order_month, revenue
    from main_marts.mart_monthly_kpis
    where order_month between date '2017-01-01' and date '2018-08-01'
    order by order_month
    """
).fetchall()
months = [m[0] for m in monthly]
revenue_k = [float(m[1]) / 1000 for m in monthly]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
ax.plot(months, revenue_k, color=BLUE, linewidth=2, marker="o", markersize=4)
peak = max(range(len(revenue_k)), key=revenue_k.__getitem__)
ax.annotate("Black Friday\nNov 2017",
            xy=(months[peak], revenue_k[peak]),
            xytext=(-95, -10), textcoords="offset points",
            color=TEXT, fontsize=10,
            arrowprops={"arrowstyle": "-", "color": MUTED})
ax.set_ylim(0, max(revenue_k) * 1.15)
ax.set_ylabel("Revenue (thousand BRL)")
ax.yaxis.grid(True, color=GRID)
ax.set_axisbelow(True)
ax.set_title("Monthly revenue grew about 8x in 2017, then levelled off",
             loc="left", color=TEXT, fontsize=13, fontweight="bold")
fig.autofmt_xdate()
fig.tight_layout()
fig.savefig(OUT / "monthly_revenue.png")
plt.close(fig)

print(f"Charts saved to {OUT}")
