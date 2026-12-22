-- Q7: Which city has the most negative contribution margin per night order?
-- Same build-up as Q6, night orders only, with each city's OWN store pool
-- (4 night-enabled stores x 56 nights x 2,300 = 515,200 per city).
WITH city_pool AS (
    SELECT city, SUM(night_cost) AS pool FROM store_nights GROUP BY city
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
    RANK() OVER (ORDER BY (n.variable_margin - p.pool) / n.orders ASC)  AS worst_rank,
    n.city,
    n.orders                                                            AS night_orders,
    ROUND(n.variable_margin / n.orders, 2)                              AS margin_before_store_cost,
    ROUND(p.pool / n.orders, 2)                                         AS store_cost_per_order,
    ROUND((n.variable_margin - p.pool) / n.orders, 2)                   AS contribution_margin_per_night_order
FROM night n
JOIN city_pool p ON p.city = n.city
ORDER BY contribution_margin_per_night_order ASC;