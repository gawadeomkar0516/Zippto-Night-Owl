-- Q4: Average order value (GMV) of night and of day orders since launch.
SELECT
    band,
    COUNT(*)              AS orders,
    ROUND(AVG(gmv), 2)    AS avg_order_value
FROM orders
WHERE since_launch = 1
GROUP BY band
ORDER BY band DESC;