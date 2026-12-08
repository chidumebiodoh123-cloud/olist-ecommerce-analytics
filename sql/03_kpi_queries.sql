-- KPI queries. Definitions (see docs/KPI_dictionary.md):
--   Revenue = SUM(item price) on revenue orders (has items, not canceled/unavailable). Freight reported separately.
--   Payments are NEVER joined to items; use fact_orders.payment_total.
-- name: headline
SELECT
  COUNT(*)                                                        AS revenue_orders,
  COUNT(DISTINCT customer_unique_id)                              AS customers,
  ROUND(SUM(items_value), 2)                                      AS revenue,
  ROUND(SUM(freight_value), 2)                                    AS freight,
  ROUND(SUM(items_value) / COUNT(*), 2)                           AS avg_order_value,
  ROUND(100.0 * SUM(freight_value) / (SUM(items_value) + SUM(freight_value)), 2) AS freight_pct_of_gross
FROM fact_orders WHERE is_revenue_order = 1;
-- name: order_status_mix
SELECT order_status, COUNT(*) AS orders, ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct FROM fact_orders GROUP BY order_status ORDER BY orders DESC;
-- name: cancellation_rate
SELECT ROUND(100.0 * SUM(order_status = 'canceled') / COUNT(*), 2) AS canceled_pct, SUM(order_status = 'canceled') AS canceled, COUNT(*) AS all_orders FROM fact_orders;
-- name: items_per_order
SELECT ROUND(1.0 * SUM(n) / COUNT(*), 3) AS items_per_order FROM (SELECT i.order_id, COUNT(*) n FROM fact_order_items i JOIN fact_orders o ON o.order_id = i.order_id WHERE o.is_revenue_order = 1 GROUP BY i.order_id);
-- name: delivery_performance
SELECT COUNT(*) AS valid_delivered_orders, ROUND(AVG(delivery_days), 2) AS avg_delivery_days,
       ROUND(100.0 * AVG(is_late), 2) AS late_pct, ROUND(100.0 * (1 - AVG(is_late)), 2) AS on_time_pct
FROM fact_orders WHERE delivery_valid = 1 AND is_revenue_order = 1;
-- name: review_score_overall
SELECT COUNT(review_score) AS orders_with_score, ROUND(AVG(review_score), 3) AS avg_score,
       ROUND(100.0 * AVG(review_score <= 2), 2) AS pct_1_or_2_stars FROM fact_orders WHERE is_revenue_order = 1;
-- name: review_by_delivery_bucket
SELECT delivery_bucket AS bucket, COUNT(*) AS orders, ROUND(AVG(review_score), 3) AS avg_score, ROUND(100.0 * AVG(review_score <= 2), 2) AS pct_1_or_2_stars
FROM fact_orders WHERE delivery_valid = 1 AND is_revenue_order = 1 AND review_score IS NOT NULL GROUP BY delivery_bucket ORDER BY MIN(days_late);
-- name: repeat_customer_rate
WITH c AS (SELECT customer_unique_id, COUNT(*) AS orders FROM fact_orders WHERE is_revenue_order = 1 GROUP BY customer_unique_id)
SELECT COUNT(*) AS customers, SUM(orders > 1) AS repeat_customers, ROUND(100.0 * SUM(orders > 1) / COUNT(*), 2) AS repeat_rate_pct FROM c;
-- name: monthly_revenue
WITH m AS (
  SELECT d.year_month, COUNT(*) AS orders, ROUND(SUM(o.items_value), 2) AS revenue
  FROM fact_orders o JOIN dim_date d ON d.date_key = o.purchase_date_key
  WHERE o.is_revenue_order = 1 AND d.in_trend_window = 1 GROUP BY d.year_month)
SELECT year_month, orders, revenue, ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY year_month)) / LAG(revenue) OVER (ORDER BY year_month), 2) AS mom_pct,
       ROUND(SUM(revenue) OVER (ORDER BY year_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2) AS cumulative_revenue
FROM m ORDER BY year_month;
-- name: top_categories
WITH cat AS (
  SELECT p.category_en AS category, COUNT(DISTINCT i.order_id) AS orders, ROUND(SUM(i.price), 2) AS revenue
  FROM fact_order_items i JOIN fact_orders o ON o.order_id = i.order_id JOIN dim_product p ON p.product_id = i.product_id
  WHERE o.is_revenue_order = 1 GROUP BY p.category_en)
SELECT DENSE_RANK() OVER (ORDER BY revenue DESC) AS rnk, category, orders, revenue,
       ROUND(100.0 * revenue / SUM(revenue) OVER (), 2) AS share_pct,
       ROUND(100.0 * SUM(revenue) OVER (ORDER BY revenue DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) / SUM(revenue) OVER (), 2) AS cumulative_share_pct
FROM cat ORDER BY revenue DESC LIMIT 10;
-- name: revenue_by_state
SELECT c.customer_state AS state, COUNT(*) AS orders, ROUND(SUM(o.items_value), 2) AS revenue, ROUND(AVG(o.delivery_days), 2) AS avg_delivery_days,
       ROUND(100.0 * SUM(o.items_value) / SUM(SUM(o.items_value)) OVER (), 2) AS share_pct
FROM fact_orders o JOIN dim_customer c ON c.customer_unique_id = o.customer_unique_id
WHERE o.is_revenue_order = 1 GROUP BY c.customer_state ORDER BY revenue DESC LIMIT 10;
-- name: seller_concentration
WITH s AS (SELECT i.seller_id, SUM(i.price) AS revenue FROM fact_order_items i JOIN fact_orders o ON o.order_id = i.order_id WHERE o.is_revenue_order = 1 GROUP BY i.seller_id),
     t AS (SELECT revenue, NTILE(10) OVER (ORDER BY revenue DESC) AS decile FROM s)
SELECT decile, COUNT(*) AS sellers, ROUND(SUM(revenue), 2) AS revenue, ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 2) AS share_pct FROM t GROUP BY decile ORDER BY decile;
-- name: payment_type_mix
-- order-level payments only (no join to items)
SELECT p.payment_type, COUNT(DISTINCT p.order_id) AS orders, ROUND(SUM(p.payment_value), 2) AS payment_value,
       ROUND(100.0 * SUM(p.payment_value) / SUM(SUM(p.payment_value)) OVER (), 2) AS share_pct
FROM fact_payments p GROUP BY p.payment_type ORDER BY payment_value DESC;
-- name: payments_vs_items_reconciliation
SELECT ROUND(SUM(CASE WHEN has_items = 1 THEN items_value + freight_value END), 2) AS items_plus_freight,
       ROUND(SUM(payment_total), 2) AS payments_all_orders,
       ROUND(SUM(CASE WHEN has_items = 0 THEN payment_total END), 2) AS payments_on_orders_without_items,
       ROUND(SUM(CASE WHEN has_items = 1 THEN payment_total END) - SUM(CASE WHEN has_items = 1 THEN items_value + freight_value END), 2) AS unexplained_gap_on_orders_with_items
FROM fact_orders;
-- name: join_trap_demo
-- Shows why payments must not be joined to items: revenue is inflated.
SELECT (SELECT ROUND(SUM(price), 2) FROM fact_order_items) AS correct_item_revenue,
       (SELECT ROUND(SUM(i.price), 2) FROM fact_order_items i JOIN fact_payments p ON p.order_id = i.order_id) AS inflated_by_join;
-- name: peak_days
SELECT date(o.purchase_ts) AS day, COUNT(*) AS orders, ROUND(SUM(o.items_value), 2) AS revenue
FROM fact_orders o WHERE o.is_revenue_order = 1 GROUP BY date(o.purchase_ts) ORDER BY orders DESC LIMIT 5;
-- name: nov_2017_day_share
WITH d AS (SELECT date(purchase_ts) AS day, COUNT(*) n FROM fact_orders WHERE is_revenue_order = 1 AND purchase_ts >= '2017-11-01' AND purchase_ts < '2017-12-01' GROUP BY 1)
SELECT (SELECT n FROM d WHERE day = '2017-11-24') AS orders_on_peak_day, SUM(n) AS orders_in_month, ROUND(100.0 * (SELECT n FROM d WHERE day = '2017-11-24') / SUM(n), 2) AS peak_day_share_pct, ROUND(AVG(n), 1) AS avg_daily_orders FROM d;
