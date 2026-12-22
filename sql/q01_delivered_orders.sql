-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
-- The orders table already holds only cleaned, delivered, de-duplicated, non-test orders.
SELECT COUNT(*) AS delivered_orders
FROM orders;