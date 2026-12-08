-- Integrity checks. Every query below must return 0 (violations) unless a comment says otherwise.
-- name: orphan_items_to_orders
SELECT COUNT(*) FROM fact_order_items i LEFT JOIN fact_orders o ON o.order_id = i.order_id WHERE o.order_id IS NULL;
-- name: orphan_items_to_products
SELECT COUNT(*) FROM fact_order_items i LEFT JOIN dim_product p ON p.product_id = i.product_id WHERE p.product_id IS NULL;
-- name: orphan_items_to_sellers
SELECT COUNT(*) FROM fact_order_items i LEFT JOIN dim_seller s ON s.seller_id = i.seller_id WHERE s.seller_id IS NULL;
-- name: orphan_payments_to_orders
SELECT COUNT(*) FROM fact_payments p LEFT JOIN fact_orders o ON o.order_id = p.order_id WHERE o.order_id IS NULL;
-- name: orphan_reviews_to_orders
SELECT COUNT(*) FROM fact_reviews r LEFT JOIN fact_orders o ON o.order_id = r.order_id WHERE o.order_id IS NULL;
-- name: orders_without_customer
SELECT COUNT(*) FROM fact_orders o LEFT JOIN dim_customer c ON c.customer_unique_id = o.customer_unique_id WHERE c.customer_unique_id IS NULL;
-- name: revenue_orders_without_items
SELECT COUNT(*) FROM fact_orders WHERE is_revenue_order = 1 AND has_items = 0;
-- name: revenue_orders_that_are_cancelled
SELECT COUNT(*) FROM fact_orders WHERE is_revenue_order = 1 AND order_status IN ('canceled','unavailable');
-- name: order_items_value_mismatch
-- order-level items_value must equal the sum of its lines
SELECT COUNT(*) FROM fact_orders o JOIN (SELECT order_id, SUM(price) v FROM fact_order_items GROUP BY order_id) i ON i.order_id = o.order_id WHERE ABS(o.items_value - i.v) > 0.005;
-- name: order_payment_value_mismatch
SELECT COUNT(*) FROM fact_orders o JOIN (SELECT order_id, SUM(payment_value) v FROM fact_payments GROUP BY order_id) p ON p.order_id = o.order_id WHERE ABS(o.payment_total - p.v) > 0.005;
-- name: review_count_mismatch
SELECT COUNT(*) FROM fact_orders o LEFT JOIN (SELECT order_id, COUNT(*) n FROM fact_reviews GROUP BY order_id) r ON r.order_id = o.order_id WHERE o.n_reviews <> COALESCE(r.n, 0);
-- name: valid_delivery_with_negative_days
SELECT COUNT(*) FROM fact_orders WHERE delivery_valid = 1 AND delivery_days < 0;
-- name: valid_delivery_missing_flags
SELECT COUNT(*) FROM fact_orders WHERE delivery_valid = 1 AND (delivery_days IS NULL OR is_late IS NULL);
-- name: purchase_date_not_in_dim_date
SELECT COUNT(*) FROM fact_orders o LEFT JOIN dim_date d ON d.date_key = o.purchase_date_key WHERE d.date_key IS NULL;
-- name: duplicate_customer_ids_in_dim
SELECT COUNT(*) FROM (SELECT customer_unique_id FROM dim_customer GROUP BY customer_unique_id HAVING COUNT(*) > 1);
