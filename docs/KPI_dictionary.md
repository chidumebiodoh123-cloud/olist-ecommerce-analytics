# KPI dictionary

Currency: Brazilian reais (R$) as recorded in the source. Scope unless stated: **revenue orders** = orders that have items and are not `canceled` or `unavailable` (98,199 orders).

| KPI | Formula | Numerator / denominator and exclusions | Grain | Notes |
|---|---|---|---|---|
| Revenue | SUM(item price) | Revenue orders only. Freight excluded | Order | Payments are never used for revenue |
| Revenue Orders | COUNT(orders) | Revenue orders | Order | Includes shipped, invoiced and processing orders (1,722) because they are not cancelled |
| Customers | DISTINCT customer_unique_id | Revenue orders | Customer | `customer_id` must not be used: it is per order |
| Average Order Value | Revenue / Revenue Orders | | Order | |
| Freight % of Gross | Freight / (Revenue + Freight) | Revenue orders | Order | |
| Items per Order | Item lines / Revenue Orders | | Order | |
| Cancellation Rate | Canceled orders / all orders | All orders | Order | Denominator includes every status |
| Avg Delivery Days | AVG(delivered date - purchase date) | Delivered revenue orders with a valid delivery date and no date-logic issue | Order | 189 orders with date errors excluded |
| On-Time Rate | 1 - late orders / valid delivered orders | Late = delivered date later than the estimated date (compared by calendar day) | Order | |
| Avg Review Score | AVG(most recent review score per order) | Revenue orders that have a review | Order | Orders without a review are excluded, not scored 0 |
| % 1-2 Star | Orders scoring 1 or 2 / scored orders | Revenue orders that have a review | Order | |
| Repeat Customer Rate | Customers with 2+ revenue orders / customers | Whole data period | Customer | Only 2016-2018 history; cannot see later repeat purchases |
| Category / Seller revenue | SUM(item price) by product category / seller | Revenue orders | Item | Use Item Revenue measure |

Owner: portfolio project (no business owner). Refresh: static dataset. Known limitations: 2016-2018 data, one marketplace group, no cost data so no margin.
