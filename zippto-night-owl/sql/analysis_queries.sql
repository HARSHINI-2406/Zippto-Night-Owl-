-- Zippto Night Owl SQL answer pack (SQLite-compatible).
-- Tables: launch_orders, cleaned_delivered_orders, raw_orders, deduplicated_orders,
-- experiment_assignment, stores, store_nights, cost_rider_by_hour.
-- CSV import instructions are in README.md. Timestamps in these tables are already IST.
-- Q1: clean delivered orders, all 16 weeks
SELECT COUNT(*) AS cleaned_delivered_orders FROM cleaned_delivered_orders;

-- Q2: net GMV by city since launch
SELECT city, ROUND(SUM(gmv)-SUM(refund_gmv),2) AS net_gmv
FROM launch_orders GROUP BY city ORDER BY net_gmv DESC;

-- Q3: night share
SELECT ROUND(100.0*SUM(CASE WHEN hour_band='Night' THEN 1 ELSE 0 END)/COUNT(*),2) AS night_share_pct
FROM launch_orders;

-- Q4: AOV by day/night (gross GMV)
SELECT hour_band, ROUND(AVG(gmv),2) AS aov FROM launch_orders GROUP BY hour_band;

-- Q5: on-time percentage
SELECT hour_band, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM launch_orders GROUP BY hour_band;

-- Q6: contribution margin/order. Store cost includes every enabled store-night,
-- including store-nights with zero orders. This query spreads the total night
-- store cost over all night orders; day orders have no night-store cost.
WITH base AS (
 SELECT hour_band, SUM(net_revenue-rider_cost-packaging_cost) AS pre_store_margin,
        COUNT(*) AS orders
 FROM launch_orders GROUP BY hour_band
), fixed AS (
 SELECT SUM(store_night_cost_inr) AS total_night_store_cost FROM store_nights
)
SELECT b.hour_band,
 ROUND((b.pre_store_margin-CASE WHEN b.hour_band='Night' THEN f.total_night_store_cost ELSE 0 END)/b.orders,2)
 AS contribution_margin_per_order
FROM base b CROSS JOIN fixed f;

-- Q7: city with worst night CM/order, including all enabled store-nights in each city.
WITH base AS (
 SELECT city, SUM(net_revenue-rider_cost-packaging_cost) AS pre_store_margin, COUNT(*) AS n
 FROM launch_orders WHERE hour_band='Night' GROUP BY city
), fixed AS (
 SELECT city, SUM(store_night_cost_inr) AS store_cost FROM store_nights GROUP BY city
)
SELECT b.city, ROUND((b.pre_store_margin-COALESCE(f.store_cost,0))/b.n,2) AS cm_per_night_order
FROM base b LEFT JOIN fixed f USING(city) ORDER BY cm_per_night_order ASC LIMIT 1;

-- Q8: repeat rate among customers with >=1 night order
WITH c AS (
 SELECT customer_id, COUNT(*) AS night_orders FROM launch_orders
 WHERE hour_band='Night' GROUP BY customer_id
)
SELECT ROUND(100.0*SUM(CASE WHEN night_orders>=2 THEN 1 ELSE 0 END)/COUNT(*),2) AS night_repeat_pct
FROM c;

-- Q9: refund rate = refunded GMV / GMV
SELECT hour_band, ROUND(100.0*SUM(refund_gmv)/SUM(gmv),2) AS refund_rate_pct
FROM launch_orders GROUP BY hour_band;

-- Q10: duplicate order rows removed (recorded during staging)
SELECT (SELECT COUNT(*) FROM raw_orders) - (SELECT COUNT(*) FROM deduplicated_orders) AS duplicate_order_rows_removed;

-- Q11: raw timestamps stamped UTC (created_at ends in Z)
SELECT COUNT(*) AS utc_stamped_raw_rows FROM raw_orders WHERE created_at LIKE '%Z';

-- Q12: night orders per assigned user and lift
SELECT a.experiment_group,
       ROUND(1.0*SUM(CASE WHEN o.hour_band='Night' THEN 1 ELSE 0 END)/COUNT(DISTINCT a.customer_id),4) AS night_orders_per_assigned_user
FROM experiment_assignment a LEFT JOIN launch_orders o ON a.customer_id=o.customer_id
GROUP BY a.experiment_group;
-- Lift = (free_delivery rate / control rate - 1) * 100.
