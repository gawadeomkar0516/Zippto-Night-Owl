-- Q6: Contribution margin per order, night vs day, since launch.
-- net revenue (after discounts) - rider cost - packaging - night store cost.
-- Night store cost = the FULL pool (every night-enabled store x every night x 2,300), spread over
-- the night orders. Using the full store_nights grid means empty store-nights are still charged.
WITH pool AS (
    SELECT SUM(night_cost) AS night_store_pool FROM store_nights
),
per_band AS (
    SELECT band,
           COUNT(*)            AS orders,
           SUM(net_revenue)    AS net_revenue,
           SUM(rider_cost)     AS rider_cost,
           SUM(packaging_cost) AS packaging_cost
    FROM order_economics
    WHERE since_launch = 1
    GROUP BY band
)
SELECT
    b.band,
    b.orders,
    ROUND(b.net_revenue / b.orders, 2)                                              AS net_revenue_per_order,
    ROUND(b.rider_cost / b.orders, 2)                                               AS rider_cost_per_order,
    ROUND(b.packaging_cost / b.orders, 2)                                           AS packaging_per_order,
    ROUND(CASE WHEN b.band = 'night' THEN p.night_store_pool / b.orders ELSE 0 END, 2) AS night_store_cost_per_order,
    ROUND((b.net_revenue - b.rider_cost - b.packaging_cost) / b.orders, 2)          AS margin_before_store_cost,
    ROUND((b.net_revenue - b.rider_cost - b.packaging_cost
           - CASE WHEN b.band = 'night' THEN p.night_store_pool ELSE 0 END) / b.orders, 2) AS contribution_margin_per_order,
    ROUND(b.net_revenue - b.rider_cost - b.packaging_cost
           - CASE WHEN b.band = 'night' THEN p.night_store_pool ELSE 0 END, 0)      AS total_contribution
FROM per_band b
CROSS JOIN pool p
ORDER BY b.band DESC;