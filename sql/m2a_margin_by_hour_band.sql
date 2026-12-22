-- M2 (part 1): margin per order by 4-hour band, since launch.
-- The night store cost lands only on the 00-04 band.
WITH pool AS (
    SELECT SUM(night_cost) AS night_store_pool FROM store_nights
)
SELECT
    e.hour_band,
    COUNT(*)                                                         AS orders,
    ROUND(AVG(e.net_revenue), 2)                                     AS net_revenue_per_order,
    ROUND(AVG(e.rider_cost), 2)                                      AS rider_cost_per_order,
    ROUND(AVG(e.packaging_cost), 2)                                  AS packaging_per_order,
    ROUND(CASE WHEN e.hour_band = '00-04' THEN p.night_store_pool / COUNT(*) ELSE 0 END, 2) AS store_cost_per_order,
    ROUND(AVG(e.net_revenue - e.rider_cost - e.packaging_cost)
          - CASE WHEN e.hour_band = '00-04' THEN p.night_store_pool / COUNT(*) ELSE 0 END, 2) AS contribution_margin_per_order
FROM order_economics e
CROSS JOIN pool p
WHERE e.since_launch = 1
GROUP BY e.hour_band, p.night_store_pool
ORDER BY e.hour_band;