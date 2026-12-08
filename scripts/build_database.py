"""
Olist e-commerce: raw CSVs -> cleaned tables -> SQLite database (+ clean CSV exports for Excel / Power BI).
Usage: python scripts/build_database.py <raw_dir> <repo_root>
Raw files are read-only. Every cleaning action is counted in docs/cleaning_log.json.
"""
import sys, os, json, hashlib, sqlite3
import numpy as np, pandas as pd

RAW, ROOT = sys.argv[1], sys.argv[2]
FILES = dict(orders='olist_orders_dataset.csv', items='olist_order_items_dataset.csv', pay='olist_order_payments_dataset.csv',
             rev='olist_order_reviews_dataset_1.csv', cust='olist_customers_dataset.csv', prod='olist_products_dataset.csv',
             sell='olist_sellers_dataset.csv', tr='product_category_name_translation.csv')
rd = lambda k, **kw: pd.read_csv(os.path.join(RAW, FILES[k]), dtype=str, keep_default_na=False, na_values=[''], **kw)
t = {k: rd(k, encoding='utf-8-sig') for k in FILES}
md5 = {FILES[k]: hashlib.md5(open(os.path.join(RAW, FILES[k]), 'rb').read()).hexdigest() for k in FILES}
log = []
def add(issue, table, n, action, why): log.append(dict(LogID=f'CL-{len(log)+1:02d}', Issue=issue, Table=table, Records=int(n), Action=action, Rationale=why))
raw_rows = {k: len(v) for k, v in t.items()}

# ---------------- customers / dim_customer ----------------
o, c = t['orders'].copy(), t['cust'].copy()
for col in ['order_purchase_timestamp', 'order_approved_at', 'order_delivered_carrier_date', 'order_delivered_customer_date', 'order_estimated_delivery_date']:
    o[col] = pd.to_datetime(o[col])
oc = o.merge(c, on='customer_id', how='left', validate='one_to_one')
last = oc.sort_values('order_purchase_timestamp').drop_duplicates('customer_unique_id', keep='last')
dim_customer = last[['customer_unique_id', 'customer_city', 'customer_state', 'customer_zip_code_prefix']].rename(columns={'customer_zip_code_prefix': 'customer_zip_prefix'})
multi = c.groupby('customer_unique_id').customer_id.nunique()
add('customer_id is per order; one person can have several ids', 'customers', (multi > 1).sum(),
    'Built dim_customer keyed on customer_unique_id (location from the most recent order); fact_orders carries both ids.',
    'Repeat-customer and customer-count KPIs are wrong if customer_id is used.')
loc_change = oc.groupby('customer_unique_id')[['customer_state']].nunique()
add('Customers whose orders list more than one state', 'customers', (loc_change.customer_state > 1).sum(),
    'Kept the most recent order location for dim_customer; orders keep their own customer_id.', 'A person who moved or used another address would otherwise be double counted.')

# ---------------- dim_product ----------------
p, tr = t['prod'].copy(), t['tr'].copy()
p = p.rename(columns={'product_name_lenght': 'name_length', 'product_description_lenght': 'description_length', 'product_photos_qty': 'photos_qty',
                      'product_weight_g': 'weight_g', 'product_length_cm': 'length_cm', 'product_height_cm': 'height_cm', 'product_width_cm': 'width_cm',
                      'product_category_name': 'category_pt'})
add("Misspelled source columns 'lenght'", 'products', 2, 'Renamed to name_length / description_length.', 'Typos propagate into every downstream report.')
p['category_missing'] = p.category_pt.isna().astype(int)
p = p.merge(tr.rename(columns={'product_category_name': 'category_pt', 'product_category_name_english': 'category_en'}), on='category_pt', how='left')
p['translation_missing'] = (p.category_pt.notna() & p.category_en.isna()).astype(int)
add('Products without a category', 'products', p.category_missing.sum(), "Category set to 'unknown' (flag category_missing).", 'Kept: these products still have sales.')
add('Categories missing from the translation file', 'products', p.translation_missing.sum(), 'English name = Portuguese name (flag translation_missing).',
    f"Categories: {sorted(p[p.translation_missing==1].category_pt.unique())}")
p['category_pt'] = p.category_pt.fillna('unknown')
p['category_en'] = p.category_en.fillna(p.category_pt)
for col in ['name_length', 'description_length', 'photos_qty', 'weight_g', 'length_cm', 'height_cm', 'width_cm']: p[col] = pd.to_numeric(p[col]).astype('Int64')
dim_product = p[['product_id', 'category_pt', 'category_en', 'name_length', 'description_length', 'photos_qty', 'weight_g', 'length_cm', 'height_cm', 'width_cm', 'category_missing', 'translation_missing']]

# ---------------- dim_seller ----------------
s = t['sell'].copy().rename(columns={'seller_zip_code_prefix': 'seller_zip_prefix'})
s['seller_city_raw'] = s.seller_city
def clean_city(x):
    x = str(x).strip().lower()
    if x.replace(' ', '').isdigit(): return 'unknown'
    if '/' in x: x = x.split('/')[0].strip()
    return x
s['seller_city'] = s.seller_city_raw.map(clean_city)
s['city_was_cleaned'] = (s.seller_city != s.seller_city_raw).astype(int)
add('Messy seller city values (state suffix such as "city/sp", postcode in the city field)', 'sellers', s.city_was_cleaned.sum(),
    "Kept text before '/'; all-digit values -> 'unknown'. Raw value kept in seller_city_raw.", 'Abbreviations such as "sbc" cannot be resolved without assumptions, so they are not expanded.')
dim_seller = s[['seller_id', 'seller_zip_prefix', 'seller_city_raw', 'seller_city', 'seller_state', 'city_was_cleaned']]

# ---------------- items / payments / reviews ----------------
it = t['items'].copy(); it['order_item_id'] = it.order_item_id.astype(int)
it['price'] = it.price.astype(float); it['freight_value'] = it.freight_value.astype(float)
pay = t['pay'].copy(); pay['payment_sequential'] = pay.payment_sequential.astype(int); pay['payment_installments'] = pay.payment_installments.astype(int); pay['payment_value'] = pay.payment_value.astype(float)
rev = t['rev'].copy(); rev['review_score'] = rev.review_score.astype(int)
rev['has_comment'] = (rev.review_comment_title.notna() | rev.review_comment_message.notna()).astype(int)
dup_ids = rev.review_id.duplicated(keep=False)
add('review_id is not unique (same id attached to several orders)', 'reviews', rev.review_id.duplicated().sum(),
    'Primary key = (review_id, order_id). No rows removed.', 'Treating review_id as unique would drop valid reviews.')
n_multi = (rev.groupby('order_id').size() > 1).sum()
rv = rev.assign(ans=pd.to_datetime(rev.review_answer_timestamp), cre=pd.to_datetime(rev.review_creation_date)).sort_values(['ans', 'cre', 'review_id'])
latest = rv.drop_duplicates('order_id', keep='last').set_index('order_id').review_score
nrev = rev.groupby('order_id').size()
add('Orders with more than one review', 'reviews', n_multi, 'Order-level review_score = most recent review (answer timestamp, then creation date). Assumption.',
    'One score per order avoids double counting; alternative is the average, which would change the KPI slightly.')
add('Orders with no review', 'orders', (~o.order_id.isin(rev.order_id)).sum(), 'review_score left NULL (not zero).', 'Missing is not the same as a bad score.')

# ---------------- fact_orders ----------------
iv = it.groupby('order_id').agg(items_value=('price', 'sum'), freight_value=('freight_value', 'sum'))
pv = pay.groupby('order_id').agg(payment_total=('payment_value', 'sum'), n_payments=('payment_sequential', 'size'))
f = oc.rename(columns={'order_purchase_timestamp': 'purchase_ts', 'order_approved_at': 'approved_ts', 'order_delivered_carrier_date': 'carrier_ts',
                       'order_delivered_customer_date': 'delivered_ts', 'order_estimated_delivery_date': 'estimated_ts'})
f = f.join(iv, on='order_id').join(pv, on='order_id')
f['n_payments'] = f.n_payments.fillna(0).astype(int)
f['has_items'] = f.items_value.notna().astype(int)
f['is_revenue_order'] = ((f.has_items == 1) & ~f.order_status.isin(['canceled', 'unavailable'])).astype(int)
f['date_logic_issue'] = ((f.carrier_ts < f.purchase_ts) | (f.delivered_ts < f.carrier_ts)).fillna(False).astype(int)
f['delivery_valid'] = ((f.order_status == 'delivered') & f.delivered_ts.notna() & (f.date_logic_issue == 0)).astype(int)
f['delivery_days'] = np.where(f.delivery_valid == 1, (f.delivered_ts - f.purchase_ts).dt.total_seconds() / 86400, np.nan)
f['is_late'] = np.where(f.delivery_valid == 1, (f.delivered_ts.dt.normalize() > f.estimated_ts.dt.normalize()).astype(float), np.nan)
f['days_late'] = np.where(f.delivery_valid == 1, (f.delivered_ts.dt.normalize() - f.estimated_ts.dt.normalize()).dt.days, np.nan)
f['delivery_bucket'] = np.select([f.delivery_valid == 0, f.days_late <= 0, f.days_late <= 7], [None, 'On time or early', 'Late 1-7 days'], default='Late more than 7 days')
f.loc[f.delivery_valid == 0, 'delivery_bucket'] = None
f['days_late'] = f.days_late.astype('Int64')
f['review_score'] = f.order_id.map(latest); f['n_reviews'] = f.order_id.map(nrev).fillna(0).astype(int)
f['purchase_date_key'] = f.purchase_ts.dt.strftime('%Y%m%d').astype(int)
add('Orders with no items (cancelled / unavailable / created)', 'orders', (f.has_items == 0).sum(), 'Kept; has_items = 0 and is_revenue_order = 0.', 'Excluded from revenue; still counted in cancellation analysis.')
add('Cancelled/unavailable orders that do have items', 'orders', ((f.has_items == 1) & f.order_status.isin(['canceled', 'unavailable'])).sum(), 'is_revenue_order = 0.', 'Not realised revenue.')
add('Date-logic errors (carrier pickup before purchase, or customer delivery before pickup)', 'orders', f.date_logic_issue.sum(), 'Flagged date_logic_issue; excluded from delivery-time and on-time KPIs; otherwise kept.', 'Timestamps are untrustworthy for these orders.')
add("Orders marked 'delivered' with no delivery date", 'orders', ((f.order_status == 'delivered') & f.delivered_ts.isna()).sum(), 'delivery_valid = 0.', 'Cannot compute delivery time.')
for col in ['purchase_ts', 'approved_ts', 'carrier_ts', 'delivered_ts', 'estimated_ts']: f[col] = f[col].dt.strftime('%Y-%m-%d %H:%M:%S')
fact_orders = f[['order_id', 'customer_id', 'customer_unique_id', 'order_status', 'purchase_ts', 'approved_ts', 'carrier_ts', 'delivered_ts', 'estimated_ts', 'purchase_date_key',
                 'has_items', 'is_revenue_order', 'items_value', 'freight_value', 'payment_total', 'n_payments', 'date_logic_issue', 'delivery_valid', 'delivery_days', 'is_late', 'days_late', 'delivery_bucket', 'review_score', 'n_reviews']]
add('Payments differ from items + freight', 'payments', 0, 'Reported only. Payments are never joined to items; they are aggregated to order level (fact_orders.payment_total).',
    'Joining order_items to order_payments multiplies rows for multi-payment and multi-item orders and inflates revenue.')

# ---------------- dim_date ----------------
dd = pd.DataFrame({'full_date': pd.date_range('2016-09-01', '2018-12-31')})
dd['date_key'] = dd.full_date.dt.strftime('%Y%m%d').astype(int); dd['year'] = dd.full_date.dt.year; dd['quarter'] = dd.full_date.dt.quarter; dd['month'] = dd.full_date.dt.month
dd['month_name'] = dd.full_date.dt.strftime('%b'); dd['year_month'] = dd.full_date.dt.strftime('%Y-%m'); dd['day_of_week'] = dd.full_date.dt.dayofweek + 1; dd['day_name'] = dd.full_date.dt.strftime('%a')
dd['in_trend_window'] = ((dd.full_date >= '2017-01-01') & (dd.full_date <= '2018-08-31')).astype(int)
dd['full_date'] = dd.full_date.dt.strftime('%Y-%m-%d')
dim_date = dd[['date_key', 'full_date', 'year', 'quarter', 'month', 'month_name', 'year_month', 'day_of_week', 'day_name', 'in_trend_window']]
add('Sparse first months and near-empty last two months', 'orders', ((f.purchase_ts < '2017-01-01') | (f.purchase_ts >= '2018-09-01')).sum(),
    'dim_date.in_trend_window = 1 for Jan 2017 to Aug 2018; all orders are kept.', 'Only 4 orders in Sep 2016, none in Nov 2016 and 20 in Sep to Oct 2018: month-on-month comparisons would mislead.')

fact_order_items = it[['order_id', 'order_item_id', 'product_id', 'seller_id', 'shipping_limit_date', 'price', 'freight_value']].rename(columns={'shipping_limit_date': 'shipping_limit_ts'})
fact_payments = pay[['order_id', 'payment_sequential', 'payment_type', 'payment_installments', 'payment_value']]
fact_reviews = rev[['review_id', 'order_id', 'review_score', 'review_comment_title', 'review_comment_message', 'has_comment', 'review_creation_date', 'review_answer_timestamp']].rename(
    columns={'review_comment_title': 'comment_title', 'review_comment_message': 'comment_message', 'review_creation_date': 'creation_date', 'review_answer_timestamp': 'answer_ts'})

# ---------------- build database ----------------
db = os.path.join(ROOT, 'data/clean/olist.db')
if os.path.exists(db): os.remove(db)
con = sqlite3.connect(db); con.executescript(open(os.path.join(ROOT, 'sql/01_schema.sql')).read())
for name, df in [('dim_date', dim_date), ('dim_customer', dim_customer), ('dim_product', dim_product), ('dim_seller', dim_seller), ('fact_orders', fact_orders),
                 ('fact_order_items', fact_order_items), ('fact_payments', fact_payments), ('fact_reviews', fact_reviews)]:
    df.to_sql(name, con, if_exists='append', index=False)
    df.to_csv(os.path.join(ROOT, f'data/clean/{name}.csv'), index=False)
con.commit()
fk = con.execute('PRAGMA foreign_key_check').fetchall()
assert not fk, f'foreign key violations: {fk[:3]}'
counts = {n: con.execute(f'select count(*) from {n}').fetchone()[0] for n in ['dim_date', 'dim_customer', 'dim_product', 'dim_seller', 'fact_orders', 'fact_order_items', 'fact_payments', 'fact_reviews']}
assert counts['fact_orders'] == raw_rows['orders'] and counts['fact_order_items'] == raw_rows['items'] and counts['fact_payments'] == raw_rows['pay'] and counts['fact_reviews'] == raw_rows['rev']
assert counts['dim_product'] == raw_rows['prod'] and counts['dim_seller'] == raw_rows['sell']
json.dump(dict(raw_md5=md5, raw_rows=raw_rows, loaded_rows=counts, log=log), open(os.path.join(ROOT, 'docs/cleaning_log.json'), 'w'), indent=1)
print('loaded rows:', counts); print('foreign_key_check: no violations'); print(len(log), 'log entries')
