-- Q8: Night repeat rate. Of customers with at least one night order since launch,
-- what % placed 2 or more night orders?
WITH night_customers AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY customer_id
)
SELECT
    COUNT(*)                                                         AS customers_with_night_order,
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END)               AS repeat_customers,
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
FROM night_customers;