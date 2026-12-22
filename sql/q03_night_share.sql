-- Q3: What share of orders since launch are night orders (%)?
SELECT
    COUNT(*)                                             AS orders_since_launch,
    SUM(is_night)                                        AS night_orders,
    ROUND(100.0 * SUM(is_night) / COUNT(*), 2)           AS night_share_pct
FROM orders
WHERE since_launch = 1;