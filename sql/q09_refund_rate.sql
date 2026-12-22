-- Q9: Refund rate (refunded GMV as % of GMV) for night and day orders since launch.
-- The band comes from the ORIGINAL order (a refund row has its own, later timestamp).
WITH refund_by_order AS (
    SELECT parent_order_id, SUM(refund_amount) AS refund_amount
    FROM refunds
    GROUP BY parent_order_id
)
SELECT
    o.band,
    ROUND(SUM(o.gmv), 2)                                             AS gmv,
    ROUND(COALESCE(SUM(r.refund_amount), 0), 2)                      AS refunded_gmv,
    ROUND(100.0 * COALESCE(SUM(r.refund_amount), 0) / SUM(o.gmv), 2) AS refund_rate_pct
FROM orders o
LEFT JOIN refund_by_order r ON r.parent_order_id = o.order_id
WHERE o.since_launch = 1
GROUP BY o.band
ORDER BY o.band DESC;