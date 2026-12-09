# E-commerce Sales & Customer Analysis

Analysis of **~1 million real transactions** from a UK online gift retailer (Dec 2009 – Dec 2011) using **SQL** and **Python**. The goal: understand what drives revenue, find the most valuable customers, and recommend actions to grow the business.

**Tools:** SQL (SQLite, window functions, CTEs) · Python (pandas, matplotlib) · Jupyter

📓 **[Read the full analysis notebook →](notebooks/ecommerce_analysis.ipynb)**

---

## Key numbers

| Revenue | Orders | Customers | Products | Countries | Avg. order value |
|---|---|---|---|---|---|
| **£18.8M** | 39,009 | 5,830 | 4,893 | 43 | £481 |

## Key findings

**1. Sales are highly seasonal, and growth is flat.** Revenue roughly doubles from September to November, as customers stock up for Christmas. Comparing the same months (Jan–Nov), 2011 grew only **+2.1%** over 2010.

![Monthly revenue](images/01_monthly_revenue.png)

**2. A quarter of customers bring in 71% of revenue.** Using RFM segmentation (Recency, Frequency, Monetary), "Champions" make up 25% of customers but 71% of revenue. There are also **812 "At Risk" customers**: former regulars who haven't ordered in about a year and spent £1.5M in total.

![RFM segments](images/07_rfm_segments.png)

**3. Keeping new customers is the weak spot.** Only ~19% of new customers order again the month after their first purchase. Yet repeat customers make up **97% of revenue**.

![Cohort retention](images/08_cohort_retention.png)

**4. Revenue is concentrated.** The top 20% of products bring in **78%** of revenue, and the UK brings in **85.5%**. Ireland, the biggest export market, is just 3 customers.

**5. Orders come in on weekdays, around lunchtime.** Activity peaks 10:00–15:00, Monday to Thursday, and there are almost no orders on Saturdays.

![Orders heatmap](images/06_orders_heatmap.png)

## Recommendations

1. **Plan for Q4 early:** build stock and launch campaigns in August, before the autumn rush.
2. **Protect the Champions** with a loyalty programme or dedicated account managers.
3. **Win back the 812 At-Risk customers** with a targeted re-engagement offer.
4. **Focus on the second order:** follow up with new customers within 30 days of their first purchase.
5. **Grow outside the UK:** build on Germany and France (90+ customers each) instead of relying on a few large accounts.

---

## How I did it

1. **Cleaning** ([`src/build_database.py`](src/build_database.py)): removed duplicates, cancellations, zero-price rows and non-product lines (postage, fees). I also removed **orders that were later cancelled**. Without this step, a single 80,995-unit order entered by mistake would have shown up as a top-5 product. The cleaned data (990,791 rows) is stored in a SQLite database.
2. **SQL analysis** ([`sql/analysis_queries.sql`](sql/analysis_queries.sql)): one named query per business question, using CTEs, window functions (`NTILE`, `SUM() OVER()`) and date logic for RFM scoring and cohort retention.
3. **Python analysis & charts** ([`notebooks/ecommerce_analysis.ipynb`](notebooks/ecommerce_analysis.ipynb)): runs the queries, builds the segments and retention table, and creates the charts.

## Project structure

```
├── data/
│   ├── raw/                  # original Excel file (not committed, see below)
│   └── retail.db             # cleaned SQLite database (built by the script)
├── sql/analysis_queries.sql  # all business queries
├── src/
│   ├── build_database.py     # clean raw data -> SQLite
│   ├── queries.py            # helper to run named SQL queries
│   ├── chart_style.py        # shared chart style
│   └── make_notebook.py      # builds the notebook
├── notebooks/ecommerce_analysis.ipynb
└── images/                   # charts used in this README
```

## Run it yourself

1. Download the dataset from the [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii) and put `online_retail_II.xlsx` in `data/raw/`.
2. Then:

```bash
pip install -r requirements.txt
python src/build_database.py          # ~2 minutes
jupyter notebook notebooks/ecommerce_analysis.ipynb
```

## Limitations

- About 20% of rows have no customer ID. These rows are included in revenue totals but left out of customer analysis.
- The data begins in Dec 2009, so the first cohort includes existing customers and looks more loyal than it really is.
- The data shows revenue only (no costs), so I can't analyse profit.

---
*Data: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D*
