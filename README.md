# Olist E-Commerce: Full-Stack Analytics (SQL, Excel & Power BI)

**Business Question:** Which product categories, regions, and sellers drive marketplace revenue, and how does delivery performance affect customer review scores?

---

## Executive Summary

Analysis of **98,199 revenue orders** (Sep 2016 – Oct 2018; monthly trend window Jan 2017 – Aug 2018) from the Olist Brazilian E-Commerce marketplace recorded **R$13.49M** in item revenue and **R$2.24M** in freight at an average order value of **R$137.42**.

Delivery timeliness is the strongest driver of customer ratings: orders delivered on time or early average **4.29**, orders 1–7 days late drop to **2.71**, and orders more than 7 days late fall to **1.70**. Although late deliveries represent only **6.7%** of valid scored deliveries, they generate **32.5%** of all 1- and 2-star reviews (**3,982 of 12,248**). Revenue is heavily concentrated—the top 10% of sellers (**306 sellers**) capture **67.5%** of sales and São Paulo state accounts for **38.3%**—while repeat purchasing remains low at **3.0%** (**2,887 of 94,983 customers**). All core KPIs reconcile identically across **SQLite (SQL)**, **Excel**, and **Power BI (DAX)**.

---

## Data Source & Scope

- **Dataset:** [Olist Brazilian E-Commerce Public Dataset (Kaggle)](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
- **Licence:** CC BY-NC-SA 4.0 (raw CSVs are excluded from version control; see `data/raw/README.md`)
- **Coverage:** 8 relational tables, Sep 2016 – Oct 2018, amounts in Brazilian Reais (`R$`)
- **Revenue Scope (`is_revenue_order = 1`):** Orders containing at least one item and not marked `canceled` or `unavailable` (**98,199 orders** across **94,983 unique customers**)

---

## Data Architecture

```text
raw CSVs ─▶ scripts/build_database.py ─▶ SQLite (sql/01_schema.sql)
                                              │
         ┌────────────────────────────────────┼────────────────────────────────────┐
         ▼                                    ▼                                    ▼
sql/02_integrity_checks.sql          sql/03_kpi_queries.sql               data/clean/*.csv
   (15 checks, 0 errors)            (verified KPI outputs)                 (star schema)
                                                                                   │
                                                             ┌─────────────────────┴─────────────────────┐
                                                             ▼                                           ▼
                                               excel/Olist_Excel_Prototype.xlsx             powerbi/ & Olist Dashboard PBIX
                                                    (formula validation)                        (DAX measures & 3-page report)
```

- **Fact tables:** `fact_orders`, `fact_order_items`, `fact_payments`, `fact_reviews`
- **Dimension tables:** `dim_date`, `dim_customer`, `dim_product`, `dim_seller`

---

## Data Quality Audit & Cleaning

| Issue Identified | Scope / Impact | Resolution Applied |
|---|---|---|
| Corrupted initial reviews CSV (884 distinct IDs across ~54,600 lines, invalid UTF-8 bytes) | 1 source file | Re-downloaded clean file; verified 99,224 rows, valid UTF-8, zero orphan keys |
| `customer_id` is generated per order rather than per person (99,441 IDs vs. 96,096 buyers) | 2,997 multi-order buyers | Standardized customer metrics on `customer_unique_id` |
| Duplicate `review_id` values; 547 orders with 2–3 reviews; 768 orders with no review | Multi-review orders | Composite key `(review_id, order_id)`; retained latest review per order; left missing scores as `NULL` |
| 775 orders without items plus `canceled` / `unavailable` orders | Non-revenue orders | Added `is_revenue_order` flag and excluded from revenue totals |
| Chronological delivery errors (carrier pickup before purchase, delivery before pickup) and missing timestamps | 189 / 8 orders | Flagged `delivery_valid = 0` and excluded from delivery-speed KPIs |
| Many-to-many join inflation when joining `fact_payments` directly to `fact_order_items` | +4.5% inflated revenue (R$14.21M vs. R$13.59M) | Aggregated payments strictly to order level; never joined to item lines |
| Total payments exceed item price + freight by R$165,319 | R$162,592 + R$2,727 | R$162,592 traced to the 775 itemless orders; remaining R$2,727 flagged (likely instalment interest) |
| 610 products missing category; 2 untranslated categories; inconsistent seller city strings | Dimension hygiene | Labelled, normalized, and recorded in `docs/cleaning_log.json` |
| Sparse boundary months (4 orders in Sep 2016, 0 in Nov 2016, 20 in Sep–Oct 2018) | Trend distortion | Restricted MoM trend reporting to Jan 2017 – Aug 2018 (`in_trend_window = 1`) |

---

## Key Findings

1. **Late deliveries drive one-third of poor reviews:** Average review score is **4.29** when on time or early (89,258 orders), **2.71** when 1–7 days late (3,598 orders), and **1.70** when more than 7 days late (2,781 orders). The 1–2 star share climbs from **9.3%** to **49.4%** to **79.3%** across those buckets. *(Note: observational association; late orders may also correlate with category or seller mix.)*
2. **Rapid 2017 growth followed by a 2018 plateau:** Monthly revenue scaled from **R$120k** (Jan 2017) to a peak of **R$1.00M** in Nov 2017 before stabilizing between **R$0.84M and R$0.99M** per month in 2018. November 24, 2017 (Black Friday) generated **1,166 orders**—**15.7%** of the month's volume and **4.7x** the November daily average.
3. **High revenue concentration:** The top 10% of sellers (**306 sellers**) generate **67.5%** of revenue. The top 10 categories account for **62.4%** (led by `health_beauty` at 9.3%, `watches_gifts` at 8.9%, and `bed_bath_table` at 7.7%), while São Paulo state contributes **38.3%**.
4. **Wide regional transit disparity:** Across the top 10 states by revenue, average delivery takes **8.8 days** in São Paulo compared with **19.3 days** in Bahia.
5. **Low customer retention:** Only **2,887 of 94,983 customers (3.04%)** placed more than one revenue order during the observed window.
6. **Payment and freight profile:** Credit cards account for **78.3%** of total payment value and boleto for **17.9%**. Freight represents **14.24%** of gross order value (`items + freight`).

---

## Cross-Tool Reconciliation

| Metric | SQL (SQLite) | Excel | Power BI (DAX) |
|---|---:|---:|---:|
| Revenue orders | 98,199 | 98,199 | 98,199 |
| Revenue (R$) | 13,494,400.74 | 13,494,400.74 | 13,494,400.74 |
| Freight (R$) | 2,241,126.29 | 2,241,126.29 | 2,241,126.29 |
| Average order value (R$) | 137.42 | 137.42 | 137.42 |
| Cancellation rate | 0.63% | 0.63% | 0.63% |
| On-time rate | 93.22% | 93.22% | 93.22% |
| Avg review score | 4.116 | 4.116 | 4.116 |

All headline metrics reconcile across SQL (`docs/kpi_results/headline.csv`), Excel (`excel/Olist_Excel_Prototype.xlsx`, *Reconciliation* tab), and the Power BI semantic model (`powerbi/Measures.dax` & `powerbi/validation_targets.json`). Raw item-file tie-out: total item price equals **R$13,591,643.70** in both raw items and SQLite; the **R$97,243** variance to revenue corresponds exactly to `canceled` and `unavailable` orders.

---

## Power BI Dashboard

The 3-page Power BI report (`Olist Dashboard PBIX.pbix` and `Olist Dashboard PBIP.pbip`) covers Executive Overview, Category & Seller Performance, and Delivery & Satisfaction:

![Executive Overview](screenshots/executive_overview.png)
![Category and Seller Performance](screenshots/category_seller_performance.png)
![Delivery and Customer Satisfaction](screenshots/delivery_customer_satisfaction.png)

---

## Recommendations

1. **Prioritize severe delivery delays (>7 days late):** Focus operational escalation on the **2,781** severely delayed orders where 1–2 star review rates reach **79.3%**. Track monthly late-order share and 1–2 star review rate as primary KPIs.
2. **Audit underperforming regional lanes and carriers:** Benchmark carrier SLAs in high-latency states (e.g., Bahia at 19.3 days vs. São Paulo at 8.8 days) to isolate seller dispatch delays versus line-haul bottlenecks.
3. **Pilot post-purchase retention campaigns:** Test targeted follow-up offers to lift repeat purchase rate above the **3.04%** baseline.
4. **Pre-allocate peak-event logistics capacity:** Model carrier and warehouse capacity ahead of seasonal spikes using the **4.7x** Black Friday daily surge as a stress benchmark.
5. **Monitor top-decile seller dependency:** Track revenue concentration and fulfillment SLAs among the top 10% of sellers generating **67.5%** of GMV.

---

## Limitations

- Historical window covers Sep 2016 – Oct 2018 for a single marketplace operator; unit cost and margin data are unavailable, so profitability cannot be evaluated.
- Review scores reflect customer-submitted responses (99% coverage on revenue orders) and capture product quality expectations in addition to delivery speed.
- Lateness is measured relative to Olist's own estimated delivery date, which varies by region and carrier tier.

---

## Repository Structure

```text
├── data/
│   ├── raw/                        # Raw CSV placement guide (raw files excluded)
│   └── clean/                      # Rebuilt star-schema CSVs & SQLite DB (excluded)
├── docs/
│   ├── kpi_results/                # Exported SQL query result CSVs
│   ├── KPI_dictionary.md           # Formal metric definitions and grain rules
│   └── cleaning_log.json           # Logged data quality findings and actions
├── excel/
│   └── Olist_Excel_Prototype.xlsx  # Formula-driven workbook and reconciliation sheet
├── powerbi/
│   ├── BUILD_GUIDE.md              # Step-by-step Power BI Desktop build notes
│   ├── Load_Tables.pq              # Power Query M ingestion scripts
│   ├── Measures.dax                # Complete DAX measure definitions
│   ├── OlistTheme.json             # Custom report theme
│   └── validation_targets.json     # Benchmark targets for DAX QA
├── screenshots/                    # Exported Power BI report pages
├── scripts/
│   ├── build_database.py           # Cleans raw CSVs, builds star schema & SQLite DB
│   ├── run_sql.py                  # Executes SQL checks and KPI exports
│   └── build_excel_prototype.py    # Generates reconciled Excel workbook
├── sql/
│   ├── 01_schema.sql               # Star schema DDL
│   ├── 02_integrity_checks.sql     # 15 automated relational & logic assertions
│   └── 03_kpi_queries.sql          # Production KPI queries
├── Olist Dashboard PBIP.pbip       # Power BI Project definition
├── Olist Dashboard PBIX.pbix       # Compiled Power BI report
├── Olist Dashboard.Report/         # PBIP report metadata
└── Olist Dashboard.SemanticModel/  # PBIP semantic model (TMDL)
```

---

## How to Reproduce

```bash
pip install pandas numpy openpyxl
python scripts/build_database.py data/raw .
python scripts/run_sql.py . sql/02_integrity_checks.sql --expect-zero
python scripts/run_sql.py . sql/03_kpi_queries.sql
python scripts/build_excel_prototype.py .
```

*(Note: `build_database.py` expects the clean reviews CSV to be named `olist_order_reviews_dataset_1.csv`; update the `FILES` mapping in the script if using the original Kaggle filename.)*
