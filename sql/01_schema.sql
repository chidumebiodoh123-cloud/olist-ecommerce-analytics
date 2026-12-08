-- Olist e-commerce: star-schema style database (SQLite; ANSI-style, portable to PostgreSQL/MySQL with type tweaks)
-- Source: Olist Brazilian E-Commerce Public Dataset, https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce (CC BY-NC-SA 4.0)
-- Money is in Brazilian reais as recorded in the source. Timestamps are ISO-8601 text (YYYY-MM-DD HH:MM:SS).
PRAGMA foreign_keys = ON;

CREATE TABLE dim_date (
    date_key         INTEGER PRIMARY KEY,          -- yyyymmdd
    full_date        TEXT    NOT NULL UNIQUE,
    year             INTEGER NOT NULL,
    quarter          INTEGER NOT NULL,
    month            INTEGER NOT NULL,
    month_name       TEXT    NOT NULL,
    year_month       TEXT    NOT NULL,             -- YYYY-MM
    day_of_week      INTEGER NOT NULL,             -- 1 = Monday
    day_name         TEXT    NOT NULL,
    in_trend_window  INTEGER NOT NULL CHECK (in_trend_window IN (0, 1))  -- 1 = Jan 2017 to Aug 2018 (full-volume months)
);

CREATE TABLE dim_customer (                         -- one row per real customer (customer_unique_id)
    customer_unique_id  TEXT PRIMARY KEY,
    customer_city       TEXT,
    customer_state      TEXT,
    customer_zip_prefix TEXT                        -- text: keeps leading zeros
);

CREATE TABLE dim_product (
    product_id          TEXT PRIMARY KEY,
    category_pt         TEXT NOT NULL,              -- 'unknown' when the source is blank
    category_en         TEXT NOT NULL,
    name_length         INTEGER,                    -- source column spelled 'lenght'
    description_length  INTEGER,
    photos_qty          INTEGER,
    weight_g            INTEGER,
    length_cm           INTEGER,
    height_cm           INTEGER,
    width_cm            INTEGER,
    category_missing    INTEGER NOT NULL CHECK (category_missing IN (0, 1)),
    translation_missing INTEGER NOT NULL CHECK (translation_missing IN (0, 1))
);

CREATE TABLE dim_seller (
    seller_id        TEXT PRIMARY KEY,
    seller_zip_prefix TEXT,
    seller_city_raw  TEXT,
    seller_city      TEXT,
    seller_state     TEXT,
    city_was_cleaned INTEGER NOT NULL CHECK (city_was_cleaned IN (0, 1))
);

CREATE TABLE fact_orders (                          -- grain: one row per order
    order_id            TEXT PRIMARY KEY,
    customer_id         TEXT NOT NULL,              -- per-order id in the source
    customer_unique_id  TEXT NOT NULL REFERENCES dim_customer (customer_unique_id),
    order_status        TEXT NOT NULL,
    purchase_ts         TEXT NOT NULL,
    approved_ts         TEXT,
    carrier_ts          TEXT,
    delivered_ts        TEXT,
    estimated_ts        TEXT NOT NULL,
    purchase_date_key   INTEGER NOT NULL REFERENCES dim_date (date_key),
    has_items           INTEGER NOT NULL CHECK (has_items IN (0, 1)),
    is_revenue_order    INTEGER NOT NULL CHECK (is_revenue_order IN (0, 1)),  -- has items and not canceled/unavailable
    items_value         REAL,                       -- sum of item prices
    freight_value       REAL,                       -- sum of item freight
    payment_total       REAL,
    n_payments          INTEGER NOT NULL,
    date_logic_issue    INTEGER NOT NULL CHECK (date_logic_issue IN (0, 1)),
    delivery_valid      INTEGER NOT NULL CHECK (delivery_valid IN (0, 1)),    -- delivered, has delivery date, no date-logic issue
    delivery_days       REAL,                       -- purchase to customer delivery (valid orders only)
    is_late             INTEGER,                    -- 1 if delivered after the estimated date (valid orders only)
    days_late           INTEGER,                    -- delivered date minus estimated date, in days (valid orders only; negative = early)
    delivery_bucket     TEXT,                       -- 'On time or early' | 'Late 1-7 days' | 'Late more than 7 days' (valid orders only)
    review_score        INTEGER,                    -- most recent review for the order
    n_reviews           INTEGER NOT NULL
);

CREATE TABLE fact_order_items (                     -- grain: one row per order line
    order_id         TEXT    NOT NULL REFERENCES fact_orders (order_id),
    order_item_id    INTEGER NOT NULL,
    product_id       TEXT    NOT NULL REFERENCES dim_product (product_id),
    seller_id        TEXT    NOT NULL REFERENCES dim_seller (seller_id),
    shipping_limit_ts TEXT,
    price            REAL    NOT NULL CHECK (price > 0),
    freight_value    REAL    NOT NULL CHECK (freight_value >= 0),
    PRIMARY KEY (order_id, order_item_id)
);

CREATE TABLE fact_payments (                        -- grain: one row per payment instalment record
    order_id            TEXT    NOT NULL REFERENCES fact_orders (order_id),
    payment_sequential  INTEGER NOT NULL,
    payment_type        TEXT    NOT NULL,
    payment_installments INTEGER NOT NULL,
    payment_value       REAL    NOT NULL,
    PRIMARY KEY (order_id, payment_sequential)
);

CREATE TABLE fact_reviews (                         -- review_id alone is NOT unique in the source
    review_id        TEXT    NOT NULL,
    order_id         TEXT    NOT NULL REFERENCES fact_orders (order_id),
    review_score     INTEGER NOT NULL CHECK (review_score BETWEEN 1 AND 5),
    comment_title    TEXT,
    comment_message  TEXT,
    has_comment      INTEGER NOT NULL CHECK (has_comment IN (0, 1)),
    creation_date    TEXT,
    answer_ts        TEXT,
    PRIMARY KEY (review_id, order_id)
);

CREATE INDEX ix_orders_customer ON fact_orders (customer_unique_id);
CREATE INDEX ix_orders_date     ON fact_orders (purchase_date_key);
CREATE INDEX ix_items_product   ON fact_order_items (product_id);
CREATE INDEX ix_items_seller    ON fact_order_items (seller_id);
