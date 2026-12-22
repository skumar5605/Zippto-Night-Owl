-- All times in orders are local IST. Dates are the date of original order.
CREATE VIEW post_launch_orders AS
SELECT * FROM orders WHERE since_launch = 1;

-- Store-night calendar includes every enabled store on every launch night,
-- independently of whether any order was received.
CREATE VIEW store_nights AS
WITH night_counts AS (
    SELECT store_id, order_date, COUNT(*) AS order_count
    FROM post_launch_orders
    WHERE hour_band = 'night'
    GROUP BY store_id, order_date
)
SELECT s.store_id, s.city, d.order_date, d.week,
       COALESCE(n.order_count, 0) AS order_count,
       c.night_store_cost AS fixed_cost
FROM stores s
CROSS JOIN calendar d
CROSS JOIN cost_parameters c
LEFT JOIN night_counts n
    ON n.store_id = s.store_id AND n.order_date = d.order_date
WHERE s.night_enabled = 1;

-- The supplied cost sheet explicitly defines net revenue as
-- goods margin * (GMV - discount) + delivery fee, not net GMV.
CREATE VIEW order_economics AS
SELECT o.*,
       c.goods_margin * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
       r.rider_cost_per_order AS rider_cost,
       c.packaging_cost AS packaging_cost,
       c.goods_margin * (o.gmv - o.discount) + o.delivery_fee
          - r.rider_cost_per_order - c.packaging_cost AS margin_before_store,
       CASE WHEN o.hour_band = 'night'
            THEN COALESCE(n.fixed_cost / NULLIF(n.order_count, 0), 0.0)
            ELSE 0.0 END AS allocated_store_cost
FROM post_launch_orders o
JOIN rider_costs r ON o.hour = r.hour
CROSS JOIN cost_parameters c
LEFT JOIN store_nights n
    ON o.hour_band = 'night'
    AND n.store_id = o.store_id AND n.order_date = o.order_date;

-- Sum costs from the calendar ledger, not only from order-level allocation.
-- Thus an entire store-night's cost survives even when its order count is 0.
CREATE VIEW unit_economics_city AS
WITH order_totals AS (
    SELECT city, hour_band, COUNT(*) AS orders,
           SUM(gmv) AS gmv, SUM(refund_amount) AS refunds,
           SUM(net_gmv) AS net_gmv, SUM(discount) AS discounts,
           SUM(delivery_fee) AS delivery_fees, SUM(net_revenue) AS net_revenue,
           SUM(rider_cost) AS rider_cost, SUM(packaging_cost) AS packaging_cost
    FROM order_economics GROUP BY city, hour_band
), fixed AS (
    SELECT city, 'night' AS hour_band, SUM(fixed_cost) AS store_cost
    FROM store_nights GROUP BY city
), keys AS (
    SELECT city, hour_band FROM order_totals
    UNION
    SELECT city, hour_band FROM fixed
), combined AS (
    SELECT k.city, k.hour_band, COALESCE(o.orders, 0) AS orders,
           COALESCE(o.gmv, 0) AS gmv, COALESCE(o.refunds, 0) AS refunds,
           COALESCE(o.net_gmv, 0) AS net_gmv,
           COALESCE(o.discounts, 0) AS discounts,
           COALESCE(o.delivery_fees, 0) AS delivery_fees,
           COALESCE(o.net_revenue, 0) AS net_revenue,
           COALESCE(o.rider_cost, 0) AS rider_cost,
           COALESCE(o.packaging_cost, 0) AS packaging_cost,
           COALESCE(f.store_cost, 0) AS store_cost
    FROM keys k
    LEFT JOIN order_totals o USING (city, hour_band)
    LEFT JOIN fixed f USING (city, hour_band)
)
SELECT *,
       net_revenue - rider_cost - packaging_cost - store_cost AS contribution_margin,
       (net_revenue - rider_cost - packaging_cost - store_cost)
         / NULLIF(orders, 0) AS margin_per_order
FROM combined;

CREATE VIEW unit_economics_band AS
SELECT hour_band, SUM(orders) AS orders,
       SUM(gmv) AS gmv, SUM(refunds) AS refunds, SUM(net_gmv) AS net_gmv,
       SUM(discounts) AS discounts, SUM(delivery_fees) AS delivery_fees,
       SUM(net_revenue) AS net_revenue, SUM(rider_cost) AS rider_cost,
       SUM(packaging_cost) AS packaging_cost, SUM(store_cost) AS store_cost,
       SUM(contribution_margin) AS contribution_margin,
       SUM(contribution_margin) / NULLIF(SUM(orders), 0) AS margin_per_order
FROM unit_economics_city GROUP BY hour_band;
