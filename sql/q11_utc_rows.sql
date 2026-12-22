-- Q11: How many RAW rows have timestamps stamped in UTC?
-- UTC timestamps end in 'Z' and come only from the legacy_pos system.
SELECT
    COUNT(*)                                                        AS raw_rows,
    SUM(CASE WHEN created_at LIKE '%Z' THEN 1 ELSE 0 END)           AS rows_utc,
    SUM(CASE WHEN created_at NOT LIKE '%Z' THEN 1 ELSE 0 END)       AS rows_ist,
    SUM(CASE WHEN source_system = 'legacy_pos' THEN 1 ELSE 0 END)   AS legacy_pos_rows
FROM orders_raw;