# Power BI build guide (about 60 to 90 minutes)

Everything here is editable in Power BI Desktop: you build the `.pbix` yourself from these parts. Save the file as `Olist_Dashboard.pbix` in `/powerbi`. If your version supports Power BI Project (`.pbip`), also save it that way so the model and measures can be version-controlled as text.

**Not yet tested by the author in Power BI Desktop.** Validate every measure against `validation_targets.json` before you publish a screenshot.

## 1. Prepare the data
1. Run `python scripts/build_database.py <raw_dir> .` to create `data/clean/*.csv` (or use the CSVs in the zip).
2. In Power BI Desktop: Get data > Blank query > Advanced editor. Create the `DataFolder` parameter and the 8 queries from `Load_Tables.pq`. Close and apply.

## 2. Model (Model view)
Create these relationships, all one-to-many, single direction (one side listed first):

| From (one) | To (many) |
|---|---|
| dim_date[date_key] | fact_orders[purchase_date_key] |
| dim_customer[customer_unique_id] | fact_orders[customer_unique_id] |
| fact_orders[order_id] | fact_order_items[order_id] |
| fact_orders[order_id] | fact_payments[order_id] |
| fact_orders[order_id] | fact_reviews[order_id] |
| dim_product[product_id] | fact_order_items[product_id] |
| dim_seller[seller_id] | fact_order_items[seller_id] |

Then: mark `dim_date` as a date table using `full_date`; hide the key columns; in visuals, order `delivery_bucket` as: On time or early, Late 1-7 days, Late more than 7 days.
**Do not** create a relationship between payments and items. Payments are only used at order level.

## 3. Measures
Create a measures table `_Measures` and paste every measure from `Measures.dax`. Then check the numbers in `validation_targets.json` on a blank page with no slicers. `Revenue` and `Item Revenue` must be equal in total.

## 4. Theme
View > Themes > Browse for themes > `OlistTheme.json`.

## 5. Pages
**Page 1: Executive Overview.** Slicers: dim_date[year_month] (filter dim_date[in_trend_window] = 1 on the page), dim_customer[customer_state].
- Cards: Revenue, Revenue Orders, Average Order Value, Customers, On-Time Rate, Avg Review Score.
- Line + columns: x = dim_date[year_month], columns = Revenue, line = Revenue MoM %. Title: "Revenue peaked in Nov 2017 and has plateaued since".
- Bar: top 10 dim_product[category_en] by Item Revenue (Top N filter), tooltip Category Share %.
- Bar: dim_customer[customer_state] by Revenue.

**Page 2: Category and Seller Performance.**
- Table: category_en, Item Revenue, Category Share %, Items per Order, sorted by Item Revenue.
- Bar: top 10 dim_seller[seller_id] by Item Revenue (Top N filter). Add a note that the top 10% of sellers earn about two thirds of revenue.
- Scatter: x = Avg Review Score, y = Item Revenue, details = category_en (minimum order count filter recommended).

**Page 3: Delivery and Satisfaction.**
- Clustered bar: x = fact_orders[delivery_bucket], y = Avg Review Score. This is the key visual.
- Bar: customer_state by Avg Delivery Days; second bar: customer_state by Late Delivery Rate.
- Line: Late Delivery Rate by year_month.
- Card: % 1-2 Star. Keep the title honest: "Late deliveries are associated with lower scores" (association, not proof of cause).

## 6. Quality checklist
- Every visual has a clear insight title and units (R$).
- Slicers only where they help. No decorative visuals.
- Add a footer text box: source link, licence (CC BY-NC-SA 4.0), data period, "R$ as recorded".
- Export 3 PNGs of the pages for the README.
