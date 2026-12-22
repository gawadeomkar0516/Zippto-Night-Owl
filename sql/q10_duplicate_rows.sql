-- Q10: How many duplicate order rows did you remove?
-- Same order_id appearing more than once in the RAW file. An exact-row check finds far fewer,
-- because the two copies differ in timestamp format (UTC vs IST) and city spelling.
SELECT
    COUNT(*)                                                         AS raw_rows,
    COUNT(DISTINCT order_id)                                         AS unique_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id)                              AS duplicate_rows_removed,
    COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM orders_raw)) AS exact_duplicate_rows
FROM orders_raw;
