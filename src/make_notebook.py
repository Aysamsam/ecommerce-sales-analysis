"""Generates notebooks/ecommerce_analysis.ipynb (the main deliverable)."""
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
cells = []


def md(text):
    cells.append(nbf.v4.new_markdown_cell(text.strip()))


def code(text):
    cells.append(nbf.v4.new_code_cell(text.strip()))


md("""
# E-commerce Sales & Customer Analysis

**Dataset:** [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii): about 1 million real transactions from a UK-based online gift shop that sells mostly to wholesalers, December 2009 to December 2011.

**Tools:** SQL (SQLite) for the business queries, Python (pandas, matplotlib) for cleaning, analysis and charts.

### Business questions
1. How is the business performing over time, and is there seasonality?
2. Which products and countries drive revenue?
3. When do customers place their orders?
4. Who are the most valuable customers, and who is at risk of leaving? (RFM segmentation)
5. Do new customers come back? (Cohort retention)

> **How this project is organised:** `src/build_database.py` cleans the raw Excel file and loads it into `data/retail.db`.
> Every business question is answered by a named SQL query in `sql/analysis_queries.sql`, which this notebook runs and then charts.
""")

code("""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path.cwd().parent / "src"))
from queries import run                     # runs a named query from sql/analysis_queries.sql
from chart_style import apply_style, save, money, BLUE, ORANGE, GREY, TEXT_2, BLUES

apply_style()
pd.set_option("display.float_format", "{:,.2f}".format)
""")

# ---------------------------------------------------------------- cleaning
md("""
## 1. Data cleaning

The raw data needed cleaning before analysis. The steps live in `src/build_database.py`:

| Problem | What we did |
|---|---|
| Exact duplicate rows | Removed |
| Cancelled invoices (invoice number starts with `C`) | Removed, **plus the original orders they cancelled**. For example, one customer ordered 80,995 paper birdies and cancelled straight away. Keeping that order would have made it the #4 product. |
| Zero or negative prices/quantities | Removed (free samples, stock adjustments) |
| Non-product lines (postage, bank charges, manual fixes) | Removed so they don't count as product revenue |
| Missing customer ID (~20% of rows) | **Kept** for revenue analysis, excluded from customer-level analysis (RFM, cohorts) |
""")

code("""
import sqlite3
with sqlite3.connect(Path.cwd().parent / "data" / "retail.db") as con:
    log = pd.read_sql_query("SELECT * FROM cleaning_log", con)
log["rows_removed"] = (-log["rows"].diff()).fillna(0).astype(int)
log
""")

# ---------------------------------------------------------------- KPIs
md("## 2. Headline numbers")
code("""
kpi = run("kpi_overview").T.rename(columns={0: "value"})
kpi
""")

# ---------------------------------------------------------------- trend
md("""
## 3. Revenue over time

The data ends on 9 December 2011, so **December 2011 is incomplete**. We leave it out of the trend so it doesn't look like a sudden drop.
""")
code("""
monthly = run("monthly_revenue")
monthly = monthly[monthly["month"] != "2011-12"].copy()
monthly["date"] = pd.to_datetime(monthly["month"])

fig, ax = plt.subplots()
ax.plot(monthly["date"], monthly["revenue"], color=BLUE, linewidth=2, marker="o", markersize=5)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(money))
ax.set_ylim(0)
ax.set_title("Monthly revenue, Dec 2009 – Nov 2011")
ax.set_ylabel("Revenue")

peak = monthly.loc[monthly["revenue"].idxmax()]
ax.annotate(f"Peak: {peak['date']:%b %Y}\\n{money(peak['revenue'])}",
            xy=(peak["date"], peak["revenue"]), xytext=(-110, -10),
            textcoords="offset points", color=TEXT_2,
            arrowprops=dict(arrowstyle="-", color=TEXT_2))
save(fig, "01_monthly_revenue")
plt.show()
""")

md("""
To check whether the business is **growing**, we compare each month with the same month a year earlier.
""")
code("""
monthly["year"] = monthly["date"].dt.year
monthly["month_num"] = monthly["date"].dt.month
# Compare like for like: Jan–Nov only (we don't have a full Dec 2011)
same_months = monthly["year"].isin([2010, 2011]) & (monthly["month_num"] <= 11)
yoy = monthly[same_months].pivot(index="month_num", columns="year", values="revenue")

fig, ax = plt.subplots()
x = np.arange(len(yoy))
w = 0.38
ax.bar(x - w / 2 - 0.01, yoy[2010], w, color=BLUE, label="2010")
ax.bar(x + w / 2 + 0.01, yoy[2011], w, color=ORANGE, label="2011")
ax.set_xticks(x, [pd.Timestamp(2000, m, 1).strftime("%b") for m in yoy.index])
ax.yaxis.set_major_formatter(mticker.FuncFormatter(money))
ax.set_title("Monthly revenue, 2010 vs 2011 (Jan – Nov)")
ax.legend(loc="upper left")
ax.grid(axis="x", visible=False)
save(fig, "02_revenue_2010_vs_2011")
plt.show()

growth = yoy.sum()
print(f"Jan–Nov revenue: 2010 = {money(growth[2010])}, 2011 = {money(growth[2011])}, "
      f"change = {growth[2011] / growth[2010] - 1:+.1%}")
""")

# ---------------------------------------------------------------- products
md("## 4. Products: what sells?")
code("""
top = run("top_products").sort_values("revenue")
top["label"] = top["description"].str.title().str.slice(0, 34)

fig, ax = plt.subplots(figsize=(10, 5.5))
ax.barh(top["label"], top["revenue"], color=BLUE, height=0.6)
ax.xaxis.set_major_formatter(mticker.FuncFormatter(money))
ax.set_title("Top 10 products by revenue")
ax.grid(axis="y", visible=False)
for y, v in enumerate(top["revenue"]):
    ax.text(v, y, f"  {money(v)}", va="center", color=TEXT_2, fontsize=10)
save(fig, "03_top_products")
plt.show()
""")

md("""
**Is revenue concentrated in a few products?** We split all products into 5 equal groups (quintiles) by revenue.
""")
code("""
conc = run("product_concentration")
conc["group"] = ["Top 20%", "20–40%", "40–60%", "60–80%", "Bottom 20%"]

fig, ax = plt.subplots(figsize=(10, 4))
colors = [BLUE] + [GREY] * 4
ax.bar(conc["group"], conc["pct_of_revenue"], color=colors, width=0.6)
ax.yaxis.set_major_formatter(mticker.PercentFormatter())
ax.set_title("Share of total revenue, products grouped by revenue rank")
ax.grid(axis="x", visible=False)
for i, v in enumerate(conc["pct_of_revenue"]):
    ax.text(i, v + 1, f"{v:.1f}%", ha="center", color=TEXT_2)
save(fig, "04_product_concentration")
plt.show()
conc
""")

# ---------------------------------------------------------------- countries
md("## 5. Countries: where are the customers?")
code("""
countries = run("revenue_by_country")
print(f"United Kingdom share of revenue: {countries.iloc[0]['pct_of_revenue']:.1f}%")

intl = countries[countries["country"] != "United Kingdom"].head(10).sort_values("revenue")
fig, ax = plt.subplots(figsize=(10, 5))
ax.barh(intl["country"], intl["revenue"], color=BLUE, height=0.6)
ax.xaxis.set_major_formatter(mticker.FuncFormatter(money))
ax.set_title("Top 10 international markets by revenue (UK excluded)")
ax.grid(axis="y", visible=False)
for y, (v, c) in enumerate(zip(intl["revenue"], intl["customers"])):
    ax.text(v, y, f"  {money(v)}  ·  {c} customers", va="center", color=TEXT_2, fontsize=10)
save(fig, "05_top_countries")
plt.show()
""")

# ---------------------------------------------------------------- timing
md("## 6. When do customers order?")
code("""
wh = run("orders_by_weekday_hour")
grid = wh.pivot(index="weekday", columns="hour", values="orders").reindex(range(7)).fillna(0)
grid = grid.loc[[1, 2, 3, 4, 5, 6, 0]]       # Monday first
grid = grid.loc[:, (grid.sum() > 0)]          # only hours with orders
days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

fig, ax = plt.subplots(figsize=(10, 4))
im = ax.imshow(grid, cmap=BLUES, aspect="auto")
ax.set_xticks(range(grid.shape[1]), [f"{h}:00" for h in grid.columns], rotation=0, fontsize=9)
ax.set_yticks(range(7), days)
ax.grid(False)
ax.set_title("Number of orders by day of week and hour")
cbar = fig.colorbar(im, ax=ax, shrink=0.8)
cbar.outline.set_visible(False)
cbar.set_label("Orders")
save(fig, "06_orders_heatmap")
plt.show()

by_day = grid.sum(axis=1).set_axis(days)
print("Orders by day:", by_day.astype(int).to_dict())
print("Busiest hour:", f"{grid.sum().idxmax()}:00")
""")

# ---------------------------------------------------------------- RFM
md("""
## 7. Customer segmentation (RFM)

RFM is a standard marketing technique. For each customer we measure:
- **Recency**: days since their last order (lower is better)
- **Frequency**: number of orders
- **Monetary**: total amount spent

The SQL query gives every customer a score from 1 to 5 on each measure, where 5 is best. We then turn the Recency and Frequency scores into segments that a marketing team can act on.
""")
code("""
rfm = run("rfm_scores")

def segment(r, f):
    if r >= 4 and f >= 4: return "Champions"
    if r >= 3 and f >= 3: return "Loyal"
    if r >= 4:            return "New / Promising"
    if r <= 2 and f >= 3: return "At Risk"
    if r <= 2:            return "Lost"
    return "Needs Attention"

rfm["segment"] = [segment(r, f) for r, f in zip(rfm["r_score"], rfm["f_score"])]

seg = (rfm.groupby("segment")
          .agg(customers=("customer_id", "count"),
               avg_recency_days=("recency_days", "mean"),
               avg_orders=("frequency", "mean"),
               avg_spend=("monetary", "mean"),
               revenue=("monetary", "sum"))
          .sort_values("revenue", ascending=False))
seg["pct_customers"] = 100 * seg["customers"] / seg["customers"].sum()
seg["pct_revenue"] = 100 * seg["revenue"] / seg["revenue"].sum()
seg.round(1)
""")
code("""
order = seg.index[::-1]
fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
for ax, col, title in [(axes[0], "pct_customers", "% of customers"),
                       (axes[1], "pct_revenue", "% of revenue")]:
    vals = seg.loc[order, col]
    colors = [BLUE if s == "Champions" else GREY for s in order]
    ax.barh(order, vals, color=colors, height=0.6)
    ax.set_title(title, fontsize=12)
    ax.xaxis.set_major_formatter(mticker.PercentFormatter())
    ax.grid(axis="y", visible=False)
    for y, v in enumerate(vals):
        ax.text(v, y, f" {v:.0f}%", va="center", color=TEXT_2, fontsize=10)
    ax.set_xlim(0, seg[col].max() * 1.18)
fig.suptitle("Customer segments: share of customers vs share of revenue",
             x=0.02, ha="left", fontweight="bold", fontsize=14)
fig.tight_layout()
save(fig, "07_rfm_segments")
plt.show()
""")

# ---------------------------------------------------------------- cohorts
md("""
## 8. Do customers come back? (Cohort retention)

A **cohort** is the group of customers who made their first purchase in the same month. For each cohort we check what percentage bought again 1, 2, 3 … months later.

Each row is a cohort. Read from left to right to see how that group's activity fades over time.
""")
code("""
coh = run("cohort_retention")
table = coh.pivot(index="cohort_month", columns="months_since_first", values="customers")
retention = table.div(table[0], axis=0) * 100

# Show the first 13 cohorts and the first 12 months after first purchase
ret = retention.iloc[:13, :13]

fig, ax = plt.subplots(figsize=(12, 6.5))
im = ax.imshow(ret.iloc[:, 1:], cmap=BLUES, vmin=0, vmax=50, aspect="auto")
ax.set_xticks(range(12), range(1, 13))
ax.set_yticks(range(len(ret)), [f"{pd.Timestamp(m):%b %Y}  (n={int(table.loc[m, 0])})" for m in ret.index])
ax.set_xlabel("Months since first purchase")
ax.grid(False)
for i in range(ret.shape[0]):
    for j in range(1, 13):
        v = ret.iloc[i, j]
        if pd.notna(v):
            ax.text(j - 1, i, f"{v:.0f}", ha="center", va="center", fontsize=8.5,
                    color="white" if v > 30 else "#191919")
ax.set_title("Monthly retention by first-purchase cohort (% of cohort who ordered again)")
cbar = fig.colorbar(im, ax=ax, shrink=0.8)
cbar.outline.set_visible(False)
cbar.set_label("% of cohort")
save(fig, "08_cohort_retention")
plt.show()

first = retention.iloc[0]
later = retention.iloc[1:13, 1:4].mean()
print(f"Dec 2009 cohort: {first[1]:.0f}% came back in month 1, {first[12]:.0f}% in month 12")
print("Average for later cohorts (Jan–Dec 2010), months 1–3:", later.round(1).to_dict())
""")

md("**How much do repeat customers matter?**")
code("""
run("repeat_customers")
""")

md("""
> **Caveat:** the data starts on 1 Dec 2009, so the "Dec 2009" cohort includes long-standing customers who simply ordered that month. That is why its retention looks much higher. The 2010 cohorts are the true picture for **new** customers.
""")

md("""
## 9. Key findings & recommendations

### Findings
1. **Sales are highly seasonal.** Revenue sits around £500–700K a month for most of the year, then roughly doubles from September to November and peaks at about £1.4M in November. That fits a gift wholesaler whose customers stock up for Christmas.
2. **Growth is flat.** Jan–Nov 2011 revenue was only **+2.1%** above the same months of 2010.
3. **A small share of products drives most sales.** The top 20% of products bring in **78%** of revenue. The bottom 40% bring in just over 2%.
4. **The business depends on the UK.** The UK accounts for **85.5%** of revenue. The biggest export market, Ireland (£579K), comes from only **3 customers**, which is a concentration risk.
5. **A quarter of customers bring in most of the money.** "Champions" are **25%** of customers but **71%** of revenue. Another **812 "At Risk" customers**, once regular buyers (about 5 orders each), haven't ordered in about a year. Together they spent **£1.5M**.
6. **Keeping new customers is the weak spot.** Only about **19%** of new customers order again the month after their first purchase. But customers who do come back are what makes the business: repeat customers are 72% of customers and **97% of revenue**.
7. **Orders come in on weekdays, around lunchtime.** Activity peaks between 10:00 and 15:00, Monday to Thursday, with a smaller Sunday session and almost no Saturday orders.

### Recommendations
- **Plan for Q4 early:** build stock and start marketing campaigns in August, before the September–November rush.
- **Protect the Champions:** offer them a loyalty programme or a dedicated account manager. Losing a few of them would noticeably hurt revenue.
- **Run a win-back campaign for "At Risk" customers:** a targeted offer to these 812 former regulars is the cheapest revenue available.
- **Focus on the second order:** send a follow-up offer within 30 days of a customer's first purchase, because that is where most new customers drop off.
- **Grow outside the UK:** Germany and France already have 90–110 customers each. Grow those markets rather than relying on a few large accounts.
- **Time emails and promotions** for Tuesday–Thursday mornings, just before the lunchtime peak.
""")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = ROOT / "notebooks" / "ecommerce_analysis.ipynb"
out.parent.mkdir(exist_ok=True)
nbf.write(nb, out)
print("Wrote", out.relative_to(ROOT))
