-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked.
-- A refund counts for the city/period of its ORIGINAL order, so we join refunds back to orders.
WITH refund_by_order AS (
    SELECT parent_order_id, SUM(refund_amount) AS refund_amount
    FROM refunds
    GROUP BY parent_order_id
)
SELECT
    RANK() OVER (ORDER BY SUM(o.gmv) - COALESCE(SUM(r.refund_amount), 0) DESC) AS city_rank,
    o.city,
    ROUND(SUM(o.gmv), 2)                                                        AS gmv,
    ROUND(COALESCE(SUM(r.refund_amount), 0), 2)                                 AS refunds,
    ROUND(SUM(o.gmv) - COALESCE(SUM(r.refund_amount), 0), 2)                    AS net_gmv
FROM orders o
LEFT JOIN refund_by_order r ON r.parent_order_id = o.order_id
WHERE o.since_launch = 1
GROUP BY o.city
ORDER BY net_gmv DESC;