-- One row per assigned customer; never select just purchasers.
-- Pre-launch counts are used for balance checks, not treated as outcomes.
WITH pre AS (
    SELECT customer_id, COUNT(*) AS pre_orders, SUM(gmv) AS pre_gmv
    FROM orders WHERE since_launch = 0 GROUP BY customer_id
), night AS (
    SELECT customer_id, COUNT(*) AS night_orders, SUM(gmv) AS night_gmv,
           SUM(delivery_fee) AS night_fees,
           SUM(CASE WHEN delivery_fee = 0 THEN 1 ELSE 0 END) AS zero_fee_orders,
           SUM(margin_before_store) AS variable_margin,
           SUM(allocated_store_cost) AS allocated_cost
    FROM order_economics WHERE hour_band = 'night'
    GROUP BY customer_id
)
SELECT a.customer_id, a.experiment_group, a.assigned_at,
       COALESCE(p.pre_orders,0) AS pre_orders,
       COALESCE(p.pre_gmv,0) AS pre_gmv,
       COALESCE(n.night_orders,0) AS night_orders,
       COALESCE(n.night_gmv,0) AS night_gmv,
       COALESCE(n.night_fees,0) AS night_fees,
       COALESCE(n.zero_fee_orders,0) AS zero_fee_orders,
       COALESCE(n.variable_margin,0) AS variable_margin,
       COALESCE(n.allocated_cost,0) AS allocated_cost
FROM assignments a
LEFT JOIN pre p USING (customer_id)
LEFT JOIN night n USING (customer_id);
