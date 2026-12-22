-- Q01 Clean delivered orders (all 16 weeks)
SELECT COUNT(*) AS delivered_orders FROM orders;

-- Q02 Net GMV by city since launch, ranked
SELECT RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS rank,
       city, ROUND(SUM(net_gmv), 2) AS net_gmv_inr
FROM post_launch_orders
GROUP BY city ORDER BY rank, city;

-- Q03 Share of orders since launch that are night
SELECT SUM(CASE WHEN hour_band = 'night' THEN 1 ELSE 0 END) AS night_orders,
       COUNT(*) AS all_orders,
       ROUND(100.0 * SUM(CASE WHEN hour_band = 'night' THEN 1 ELSE 0 END)
             / NULLIF(COUNT(*), 0), 4) AS night_share_pct
FROM post_launch_orders;

-- Q04 Average GMV per order by hour band
SELECT hour_band, ROUND(AVG(gmv), 2) AS aov_inr
FROM post_launch_orders GROUP BY hour_band ORDER BY hour_band;

-- Q05 On-time percentage by hour band
SELECT hour_band,
       ROUND(100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes
                              THEN 1.0 ELSE 0.0 END), 4) AS on_time_pct
FROM post_launch_orders GROUP BY hour_band ORDER BY hour_band;

-- Q06 Contribution margin per order including all enabled store nights
SELECT hour_band, orders, ROUND(contribution_margin, 2) AS total_margin_inr,
       ROUND(margin_per_order, 2) AS margin_per_order_inr
FROM unit_economics_band ORDER BY hour_band;

-- Q07 City with worst night contribution margin per order
SELECT city, ROUND(margin_per_order, 2) AS margin_per_order_inr
FROM unit_economics_city WHERE hour_band = 'night' AND orders > 0
ORDER BY margin_per_order, city LIMIT 1;

-- Q08 Night repeat rate (2+ orders among customers with at least one)
WITH customer_counts AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM post_launch_orders WHERE hour_band = 'night' GROUP BY customer_id
)
SELECT COUNT(*) AS night_customers,
       SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
       ROUND(100.0 * AVG(CASE WHEN night_orders >= 2 THEN 1.0 ELSE 0.0 END), 4)
          AS repeat_pct
FROM customer_counts;

-- Q09 Refunded GMV percentage by hour band
SELECT hour_band, ROUND(100.0 * SUM(refund_amount) / NULLIF(SUM(gmv), 0), 4)
       AS refund_pct
FROM post_launch_orders GROUP BY hour_band ORDER BY hour_band;

-- Q10 Duplicate extra rows removed (raw order IDs including refund IDs)
SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_rows_removed
FROM raw_order_keys;

-- Q11 Raw UTC timestamp rows (before duplicates or tests are removed)
SELECT COUNT(*) AS raw_utc_rows
FROM raw_order_keys WHERE SUBSTR(created_at, -1) = 'Z';

-- Q12 Night orders per assigned user (including users with zero orders) and lift
WITH customer_counts AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM post_launch_orders WHERE hour_band = 'night' GROUP BY customer_id
), groups AS (
    SELECT a.experiment_group, COUNT(*) AS users,
           SUM(COALESCE(n.night_orders, 0)) AS night_orders,
           AVG(COALESCE(n.night_orders, 0)) AS orders_per_user
    FROM assignments a LEFT JOIN customer_counts n USING (customer_id)
    GROUP BY a.experiment_group
)
SELECT f.users AS free_users, f.night_orders AS free_night_orders,
       ROUND(f.orders_per_user, 6) AS free_orders_per_user,
       c.users AS control_users, c.night_orders AS control_night_orders,
       ROUND(c.orders_per_user, 6) AS control_orders_per_user,
       ROUND(100.0 * (f.orders_per_user / NULLIF(c.orders_per_user, 0) - 1), 4)
         AS lift_pct
FROM groups f CROSS JOIN groups c
WHERE f.experiment_group = 'free_delivery' AND c.experiment_group = 'control';
