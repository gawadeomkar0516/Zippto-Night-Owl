-- M2 (part 3): how many night orders must a store get per night to cover its 2,300 cost?
-- Each night order earns a positive margin BEFORE store cost; the store cost is a fixed charge.
WITH sn AS (
    SELECT city, COUNT(*) AS store_nights, SUM(night_cost) AS pool FROM store_nights GROUP BY city
),
night AS (
    SELECT city,
           COUNT(*) AS orders,
           SUM(net_revenue - rider_cost - packaging_cost) AS variable_margin
    FROM order_economics
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY city
)
SELECT
    n.city,
    sn.store_nights,
    n.orders,
    ROUND(1.0 * n.orders / sn.store_nights, 1)                          AS orders_per_store_night,
    ROUND(n.variable_margin / n.orders, 2)                              AS margin_before_store_cost,
    ROUND((sn.pool / sn.store_nights) / (n.variable_margin / n.orders), 1) AS breakeven_orders_per_store_night
FROM night n
JOIN sn ON sn.city = n.city
ORDER BY n.city;