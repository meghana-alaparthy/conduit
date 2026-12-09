-- Revenue, order count, and average order value by region.
SELECT
    region,
    COUNT(*) AS order_count,
    SUM(line_total) AS revenue,
    ROUND(AVG(line_total), 2) AS avg_order_value
FROM fact_orders
GROUP BY region
ORDER BY revenue DESC;
