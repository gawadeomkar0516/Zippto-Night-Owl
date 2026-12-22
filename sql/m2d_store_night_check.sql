-- Check: how many store-nights had NO night orders? (They still cost 2,300 each.)
WITH night_orders AS (
    SELECT store_id, order_date, COUNT(*) AS orders
    FROM orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY store_id, order_date
)
SELECT
    COUNT(*)                                                    AS store_nights,
    SUM(CASE WHEN n.orders IS NULL THEN 1 ELSE 0 END)           AS empty_store_nights,
    ROUND(SUM(sn.night_cost), 0)                                AS total_night_store_cost
FROM store_nights sn
LEFT JOIN night_orders n ON n.store_id = sn.store_id AND n.order_date = sn.night_date;