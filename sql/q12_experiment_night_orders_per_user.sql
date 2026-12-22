-- Q12: Night orders per ASSIGNED user since launch, free-delivery vs control, and the % lift.
-- The denominator is every assigned user (including users who never ordered at night),
-- otherwise we would be comparing only the buyers.
WITH users AS (
    SELECT experiment_group, COUNT(*) AS assigned_users
    FROM experiment
    GROUP BY experiment_group
),
night AS (
    SELECT e.experiment_group, COUNT(*) AS night_orders
    FROM orders o
    JOIN experiment e ON e.customer_id = o.customer_id
    WHERE o.since_launch = 1 AND o.is_night = 1
    GROUP BY e.experiment_group
),
rates AS (
    SELECT u.experiment_group,
           u.assigned_users,
           COALESCE(n.night_orders, 0)                                 AS night_orders,
           1.0 * COALESCE(n.night_orders, 0) / u.assigned_users        AS orders_per_user
    FROM users u
    LEFT JOIN night n ON n.experiment_group = u.experiment_group
)
SELECT
    f.assigned_users                                  AS free_users,
    f.night_orders                                    AS free_night_orders,
    ROUND(f.orders_per_user, 4)                       AS free_orders_per_user,
    c.assigned_users                                  AS control_users,
    c.night_orders                                    AS control_night_orders,
    ROUND(c.orders_per_user, 4)                       AS control_orders_per_user,
    ROUND(100.0 * (f.orders_per_user / c.orders_per_user - 1), 2) AS lift_pct
FROM rates f
JOIN rates c ON f.experiment_group = 'free_delivery' AND c.experiment_group = 'control';