-- Monthly order volume and revenue trend.
SELECT
    order_year AS year,
    order_month AS month,
    COUNT(*) AS order_count,
    SUM(line_total) AS revenue
FROM fact_orders
GROUP BY order_year, order_month
ORDER BY order_year, order_month;
