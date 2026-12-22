-- Q5: On-time % (delivered within the promised minutes) for night and day since launch.
-- Each order is compared with ITS OWN promise (night promises 15 min, day promises 10 min).
SELECT
    band,
    MIN(promised_minutes)                                                        AS promised_minutes,
    COUNT(*)                                                                     AS orders,
    ROUND(100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct
FROM orders
WHERE since_launch = 1
GROUP BY band
ORDER BY band DESC;