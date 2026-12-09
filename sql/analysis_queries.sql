-- =====================================================================
-- E-commerce Sales Analysis: SQL queries
-- Database: data/retail.db   Table: sales (one row per invoice line)
-- Each query starts with "-- name: <query_name>" so the notebook can
-- load and run it by name.
-- =====================================================================


-- name: kpi_overview
-- Headline numbers for the whole period.
SELECT
    MIN(DATE(invoice_date))                         AS first_day,
    MAX(DATE(invoice_date))                         AS last_day,
    ROUND(SUM(revenue), 0)                          AS total_revenue,
    COUNT(DISTINCT invoice)                         AS total_orders,
    COUNT(DISTINCT customer_id)                     AS total_customers,
    COUNT(DISTINCT stock_code)                      AS total_products,
    COUNT(DISTINCT country)                         AS total_countries,
    ROUND(SUM(revenue) / COUNT(DISTINCT invoice), 2) AS avg_order_value
FROM sales;


-- name: monthly_revenue
-- Revenue, orders and active customers per month.
SELECT
    STRFTIME('%Y-%m', invoice_date)  AS month,
    ROUND(SUM(revenue), 0)           AS revenue,
    COUNT(DISTINCT invoice)          AS orders,
    COUNT(DISTINCT customer_id)      AS active_customers
FROM sales
GROUP BY month
ORDER BY month;


-- name: top_products
-- The 10 products that brought in the most revenue.
SELECT
    stock_code,
    MAX(description)            AS description,
    SUM(quantity)               AS units_sold,
    ROUND(SUM(revenue), 0)      AS revenue,
    COUNT(DISTINCT invoice)     AS orders
FROM sales
GROUP BY stock_code
ORDER BY revenue DESC
LIMIT 10;


-- name: product_concentration
-- What share of revenue comes from the top 20% of products? (Pareto check)
WITH product_revenue AS (
    SELECT stock_code, SUM(revenue) AS revenue
    FROM sales
    GROUP BY stock_code
),
ranked AS (
    SELECT
        revenue,
        NTILE(5) OVER (ORDER BY revenue DESC) AS quintile
    FROM product_revenue
)
SELECT
    quintile,
    COUNT(*)                                              AS products,
    ROUND(SUM(revenue), 0)                                AS revenue,
    ROUND(100.0 * SUM(revenue) / (SELECT SUM(revenue) FROM ranked), 1) AS pct_of_revenue
FROM ranked
GROUP BY quintile
ORDER BY quintile;


-- name: revenue_by_country
-- Revenue by country, with each country's share of the total.
SELECT
    country,
    ROUND(SUM(revenue), 0)                                        AS revenue,
    COUNT(DISTINCT customer_id)                                   AS customers,
    ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 2)    AS pct_of_revenue
FROM sales
GROUP BY country
ORDER BY revenue DESC;


-- name: orders_by_weekday_hour
-- When do customers place orders? (0 = Sunday ... 6 = Saturday)
SELECT
    CAST(STRFTIME('%w', invoice_date) AS INTEGER) AS weekday,
    CAST(STRFTIME('%H', invoice_date) AS INTEGER) AS hour,
    COUNT(DISTINCT invoice)                       AS orders
FROM sales
GROUP BY weekday, hour;


-- name: rfm_scores
-- RFM segmentation: for each customer, how Recently they bought,
-- how Frequently, and how much Money they spent. Each is scored 1-5.
WITH snapshot AS (
    SELECT DATE(MAX(invoice_date), '+1 day') AS snapshot_date FROM sales
),
customer_stats AS (
    SELECT
        customer_id,
        CAST(JULIANDAY((SELECT snapshot_date FROM snapshot))
             - JULIANDAY(MAX(DATE(invoice_date))) AS INTEGER) AS recency_days,
        COUNT(DISTINCT invoice)                               AS frequency,
        ROUND(SUM(revenue), 2)                                AS monetary
    FROM sales
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT
    customer_id,
    recency_days,
    frequency,
    monetary,
    NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,  -- more recent = higher
    NTILE(5) OVER (ORDER BY frequency ASC)     AS f_score,  -- more orders = higher
    NTILE(5) OVER (ORDER BY monetary ASC)      AS m_score   -- more spend  = higher
FROM customer_stats;


-- name: cohort_retention
-- Group customers by the month of their first purchase (their "cohort"),
-- then count how many of them came back to buy in each later month.
WITH first_purchase AS (
    SELECT customer_id, MIN(STRFTIME('%Y-%m', invoice_date)) AS cohort_month
    FROM sales
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
),
activity AS (
    SELECT DISTINCT
        s.customer_id,
        f.cohort_month,
        STRFTIME('%Y-%m', s.invoice_date) AS order_month
    FROM sales s
    JOIN first_purchase f ON f.customer_id = s.customer_id
)
SELECT
    cohort_month,
    (CAST(SUBSTR(order_month, 1, 4) AS INTEGER) - CAST(SUBSTR(cohort_month, 1, 4) AS INTEGER)) * 12
      + (CAST(SUBSTR(order_month, 6, 2) AS INTEGER) - CAST(SUBSTR(cohort_month, 6, 2) AS INTEGER))
                                    AS months_since_first,
    COUNT(DISTINCT customer_id)     AS customers
FROM activity
GROUP BY cohort_month, months_since_first
ORDER BY cohort_month, months_since_first;


-- name: repeat_customers
-- How many customers ordered once vs. came back, and how much each group spends.
WITH per_customer AS (
    SELECT customer_id, COUNT(DISTINCT invoice) AS orders, SUM(revenue) AS revenue
    FROM sales
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT
    CASE WHEN orders = 1 THEN 'One-time' ELSE 'Repeat' END AS customer_type,
    COUNT(*)                                             AS customers,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)   AS pct_of_customers,
    ROUND(SUM(revenue), 0)                               AS revenue,
    ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 1) AS pct_of_revenue
FROM per_customer
GROUP BY customer_type;
