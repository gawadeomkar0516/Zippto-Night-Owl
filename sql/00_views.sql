-- Per-order economics. Built once by build_db.py; every margin query reads from this view.
--   net_revenue    = 22% x (GMV - discount) + delivery fee          (cost_sheet.json notes)
--   rider_cost     = cost for the order's IST hour                  (cost_rider_by_hour.csv)
--   packaging_cost = flat per order
-- Night store cost is NOT here: it belongs to store-nights, not to single orders.
CREATE VIEW order_economics AS
SELECT
    o.order_id, o.customer_id, o.store_id, o.city, o.order_date, o.hour, o.band,
    o.is_night, o.since_launch, o.week, o.gmv, o.discount, o.delivery_fee,
    o.promised_minutes, o.delivered_minutes,
    CASE WHEN o.hour < 4  THEN '00-04'
         WHEN o.hour < 8  THEN '04-08'
         WHEN o.hour < 12 THEN '08-12'
         WHEN o.hour < 16 THEN '12-16'
         WHEN o.hour < 20 THEN '16-20'
         ELSE '20-24' END                                              AS hour_band,
    p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee    AS net_revenue,
    rc.rider_cost_per_order                                            AS rider_cost,
    p.packaging_cost_per_order                                         AS packaging_cost
FROM orders o
JOIN rider_cost rc ON rc.hour = o.hour
CROSS JOIN params p;