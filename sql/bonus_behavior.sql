-- One row per assigned customer, including customers with zero orders.
WITH pre AS (
  SELECT customer_id, COUNT(*) AS pre_day_orders, SUM(gmv) AS pre_day_gmv
  FROM orders WHERE since_launch=0 AND hour_band='day' GROUP BY customer_id
), post AS (
  SELECT customer_id,
         SUM(CASE WHEN hour_band='night' THEN 1 ELSE 0 END) AS night_orders,
         SUM(CASE WHEN hour_band='day' THEN 1 ELSE 0 END) AS post_day_orders,
         SUM(CASE WHEN hour_band='day' THEN gmv ELSE 0 END) AS post_day_gmv,
         SUM(CASE WHEN hour_band='day' THEN margin_before_store ELSE 0 END) AS day_variable_margin,
         SUM(margin_before_store) AS total_variable_margin
  FROM order_economics GROUP BY customer_id
)
SELECT a.customer_id,a.experiment_group,
       COALESCE(pre.pre_day_orders,0) AS pre_day_orders,
       COALESCE(pre.pre_day_gmv,0) AS pre_day_gmv,
       COALESCE(post.night_orders,0) AS night_orders,
       COALESCE(post.post_day_orders,0) AS post_day_orders,
       COALESCE(post.post_day_gmv,0) AS post_day_gmv,
       COALESCE(post.day_variable_margin,0) AS day_variable_margin,
       COALESCE(post.total_variable_margin,0) AS total_variable_margin
FROM assignments a LEFT JOIN pre USING(customer_id)
LEFT JOIN post USING(customer_id);
