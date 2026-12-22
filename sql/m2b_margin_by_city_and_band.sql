-- M2 (part 2): margin per order by city and band (night / day), since launch.
WITH city_pool AS (
    SELECT city, SUM(night_cost) AS pool FROM store_nights GROUP BY city
),
agg AS (
    SELECT city, band,
           COUNT(*)            AS orders,
           SUM(net_revenue)    AS net_revenue,
           SUM(rider_cost)     AS rider_cost,
           SUM(packaging_cost) AS packaging_cost
    FROM order_economics
    WHERE since_launch = 1
    GROUP BY city, band
)
SELECT
    a.city,
    a.band,
    a.orders,
    ROUND(a.net_revenue / a.orders, 2)                                AS net_revenue_per_order,
    ROUND(a.rider_cost / a.orders, 2)                                 AS rider_cost_per_order,
    ROUND(a.packaging_cost / a.orders, 2)                             AS packaging_per_order,
    ROUND(CASE WHEN a.band = 'night' THEN p.pool / a.orders ELSE 0 END, 2) AS store_cost_per_order,
    ROUND((a.net_revenue - a.rider_cost - a.packaging_cost
           - CASE WHEN a.band = 'night' THEN p.pool ELSE 0 END) / a.orders, 2) AS contribution_margin_per_order
FROM agg a
LEFT JOIN city_pool p ON p.city = a.city
ORDER BY a.band DESC, contribution_margin_per_order ASC;