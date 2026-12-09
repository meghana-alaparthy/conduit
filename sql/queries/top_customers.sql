-- Top customers by lifetime revenue.
SELECT
    c.customer_id,
    c.name,
    c.region,
    COUNT(o.order_id) AS order_count,
    SUM(o.line_total) AS lifetime_revenue
FROM dim_customers c
JOIN fact_orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.name, c.region
ORDER BY lifetime_revenue DESC
LIMIT 10;
