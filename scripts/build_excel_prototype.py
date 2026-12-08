"""Excel prototype: order-level table + formula-driven KPI, monthly and state summaries + reconciliation to the SQL results.
Usage: python scripts/build_excel_prototype.py <repo_root>"""
import sys, os, json
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

root = sys.argv[1]; cl = lambda f, **k: pd.read_csv(os.path.join(root, 'data/clean', f), **k)
o = cl('fact_orders.csv', dtype={'order_id': str}); c = cl('dim_customer.csv', dtype=str)
o = o.merge(c[['customer_unique_id', 'customer_state']], on='customer_unique_id', how='left')
o['purchase_month'] = pd.to_datetime(o.purchase_ts).dt.to_period('M').dt.to_timestamp()
cols = ['order_id', 'purchase_month', 'order_status', 'customer_state', 'is_revenue_order', 'items_value', 'freight_value', 'delivery_valid', 'delivery_days', 'is_late', 'review_score']
d = o[cols].copy(); N = len(d); LAST = N + 1
kp = lambda n: pd.read_csv(os.path.join(root, f'docs/kpi_results/{n}.csv'))
F = 'Arial'; HF = PatternFill('solid', start_color='1F3864'); BL = Font(name=F, size=10, color='0000FF'); BK = Font(name=F, size=10); BD = Font(name=F, size=10, bold=True)
thin = Side(style='thin', color='BFBFBF'); BR = Border(left=thin, right=thin, top=thin, bottom=thin)
def hdr(ws, r, labels):
    for i, l in enumerate(labels, 1):
        x = ws.cell(row=r, column=i, value=l); x.font = Font(name=F, size=10, bold=True, color='FFFFFF'); x.fill = HF; x.border = BR; x.alignment = Alignment(wrap_text=True, vertical='center')
def put(ws, r, col, v, font=BK, fmt=None):
    x = ws.cell(row=r, column=col, value=v); x.font = font; x.border = BR
    if fmt: x.number_format = fmt
    return x
wb = Workbook()
# ---------- README
ws = wb.active; ws.title = 'README'
ws['A1'] = 'Olist e-commerce: Excel prototype and reconciliation benchmark'; ws['A1'].font = Font(name=F, size=14, bold=True, color='1F3864')
lines = ['Purpose: an independent, formula-driven calculation of the headline KPIs from the order-level table, reconciled to the SQL results.',
 'Source: Olist Brazilian E-Commerce Public Dataset, https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce (CC BY-NC-SA 4.0). Non-commercial use with credit.',
 f'Order_Data holds {N:,} orders (one row per order) from the cleaned database. Money is in Brazilian reais as recorded in the source.',
 'Revenue = sum of item prices on revenue orders (has items, not canceled or unavailable). Freight is reported separately.',
 'KPI_Summary, Monthly and By_State are live formulas on Order_Data. Reconciliation compares them to the SQL query results (blue = pasted from SQL).',
 'Not in this workbook: distinct-customer and repeat-rate KPIs (need customer-level distinct counts; see SQL and Power BI) and category or seller analysis (item-level).',
 'Next step for you: insert a PivotTable from Order_Data (Insert > PivotTable) with purchase_month in Rows and items_value in Values, and check it against the Monthly sheet.',
 'AI assistance: built with Claude (Anthropic); every number is a formula or a reconciled SQL result.']
for i, l in enumerate(lines, 3): ws.cell(row=i, column=1, value=l).font = BK; ws.cell(row=i, column=1).alignment = Alignment(wrap_text=True, vertical='top')
ws.column_dimensions['A'].width = 140
# ---------- Order_Data
wo = wb.create_sheet('Order_Data'); wo.append(cols)
for r in d.itertuples(index=False):
    wo.append([r.order_id, r.purchase_month.to_pydatetime(), r.order_status, r.customer_state, int(r.is_revenue_order),
               None if pd.isna(r.items_value) else float(r.items_value), None if pd.isna(r.freight_value) else float(r.freight_value),
               int(r.delivery_valid), None if pd.isna(r.delivery_days) else round(float(r.delivery_days), 4), None if pd.isna(r.is_late) else int(r.is_late),
               None if pd.isna(r.review_score) else int(r.review_score)])
for i in range(1, N + 2): wo.cell(row=i, column=2).number_format = 'yyyy-mm' if i > 1 else 'General'
tab = Table(displayName='tblOrders', ref=f'A1:{get_column_letter(len(cols))}{LAST}'); tab.tableStyleInfo = TableStyleInfo(name='TableStyleLight9', showRowStripes=True); wo.add_table(tab)
for i, w in enumerate([34, 12, 14, 12, 12, 12, 12, 12, 12, 9, 12], 1): wo.column_dimensions[get_column_letter(i)].width = w
wo.freeze_panes = 'A2'
rng = lambda col: f'Order_Data!${col}$2:${col}${LAST}'
A, B, C, D, E, Fc, G, H, I, J, K = [rng(x) for x in 'ABCDEFGHIJK']
# ---------- KPI_Summary
wk = wb.create_sheet('KPI_Summary'); wk['A1'] = 'Headline KPIs (formulas on Order_Data)'; wk['A1'].font = Font(name=F, size=13, bold=True, color='1F3864')
hdr(wk, 3, ['KPI', 'Value', 'Definition'])
kpis = [('Revenue orders', f'=COUNTIFS({E},1)', '#,##0', 'Orders with items, excluding canceled and unavailable'),
 ('Revenue (items)', f'=SUMIFS({Fc},{E},1)', '#,##0.00', 'Sum of item prices on revenue orders'),
 ('Freight', f'=SUMIFS({G},{E},1)', '#,##0.00', 'Sum of freight on revenue orders'),
 ('Average order value', '=B5/B4', '#,##0.00', 'Revenue / revenue orders'),
 ('Freight % of gross order value', '=B6/(B5+B6)', '0.00%', 'Freight / (revenue + freight)'),
 ('Cancellation rate', f'=COUNTIFS({C},"canceled")/COUNTA({A})', '0.00%', 'Canceled orders / all orders'),
 ('Average delivery days', f'=AVERAGEIFS({I},{H},1,{E},1)', '0.00', 'Purchase to delivery; valid delivered revenue orders'),
 ('On-time delivery rate', f'=1-AVERAGEIFS({J},{H},1,{E},1)', '0.00%', 'Delivered on or before the estimated date'),
 ('Average review score', f'=AVERAGEIFS({K},{E},1)', '0.000', 'Most recent review per order; orders without a review excluded'),
 ('% reviews of 1 or 2 stars', f'=COUNTIFS({E},1,{K},"<=2")/COUNTIFS({E},1,{K},">=1")', '0.00%', 'Share of scored revenue orders')]
for i, (n, f, fmt, df_) in enumerate(kpis, 4): put(wk, i, 1, n, BD); put(wk, i, 2, f, BK, fmt); put(wk, i, 3, df_)
wk.column_dimensions['A'].width = 34; wk.column_dimensions['B'].width = 18; wk.column_dimensions['C'].width = 70
# ---------- Monthly
wm = wb.create_sheet('Monthly'); wm['A1'] = 'Monthly revenue, Jan 2017 to Aug 2018 (full-volume months)'; wm['A1'].font = Font(name=F, size=13, bold=True, color='1F3864')
hdr(wm, 3, ['Month', 'Revenue orders', 'Revenue', 'MoM %', 'Cumulative revenue'])
months = pd.period_range('2017-01', '2018-08', freq='M')
for i, m in enumerate(months, 4):
    put(wm, i, 1, m.to_timestamp().to_pydatetime(), BK, 'yyyy-mm')
    put(wm, i, 2, f'=COUNTIFS({B},A{i},{E},1)', BK, '#,##0'); put(wm, i, 3, f'=SUMIFS({Fc},{B},A{i},{E},1)', BK, '#,##0.00')
    put(wm, i, 4, None if i == 4 else f'=C{i}/C{i-1}-1', BK, '0.00%'); put(wm, i, 5, f'=SUM($C$4:C{i})', BK, '#,##0.00')
lastm = 3 + len(months)
for col, w in zip('ABCDE', [12, 16, 16, 10, 20]): wm.column_dimensions[col].width = w
# ---------- By_State
wsx = wb.create_sheet('By_State'); wsx['A1'] = 'Revenue by customer state (top 10 in SQL)'; wsx['A1'].font = Font(name=F, size=13, bold=True, color='1F3864')
hdr(wsx, 3, ['State', 'Revenue orders', 'Revenue', 'Share of revenue'])
states = kp('revenue_by_state').state.tolist()
for i, s in enumerate(states, 4):
    put(wsx, i, 1, s, BL); put(wsx, i, 2, f'=COUNTIFS({D},A{i},{E},1)', BK, '#,##0'); put(wsx, i, 3, f'=SUMIFS({Fc},{D},A{i},{E},1)', BK, '#,##0.00'); put(wsx, i, 4, f'=C{i}/KPI_Summary!$B$5', BK, '0.00%')
for col, w in zip('ABCD', [10, 16, 16, 16]): wsx.column_dimensions[col].width = w
# ---------- Reconciliation
wr = wb.create_sheet('Reconciliation'); wr['A1'] = 'Reconciliation: Excel (formulas) vs SQL (pasted results)'; wr['A1'].font = Font(name=F, size=13, bold=True, color='1F3864')
hdr(wr, 3, ['Metric', 'Excel', 'SQL', 'Difference', 'Status'])
h = kp('headline').iloc[0]; cr = kp('cancellation_rate').iloc[0]; dp = kp('delivery_performance').iloc[0]; rs = kp('review_score_overall').iloc[0]; st = kp('revenue_by_state').iloc[0]; mo = kp('monthly_revenue')
rows = [('Revenue orders', '=KPI_Summary!B4', int(h.revenue_orders), '#,##0', 0), ('Revenue (items)', '=KPI_Summary!B5', float(h.revenue), '#,##0.00', 2), ('Freight', '=KPI_Summary!B6', float(h.freight), '#,##0.00', 2),
 ('Average order value', '=KPI_Summary!B7', float(h.avg_order_value), '#,##0.00', 2), ('Freight % of gross (x100)', '=KPI_Summary!B8*100', float(h.freight_pct_of_gross), '0.00', 2),
 ('Cancellation rate (x100)', '=KPI_Summary!B9*100', float(cr.canceled_pct), '0.00', 2), ('Average delivery days', '=KPI_Summary!B10', float(dp.avg_delivery_days), '0.00', 2),
 ('On-time rate (x100)', '=KPI_Summary!B11*100', float(dp.on_time_pct), '0.00', 2), ('Average review score', '=KPI_Summary!B12', float(rs.avg_score), '0.000', 3), ('% 1 or 2 stars (x100)', '=KPI_Summary!B13*100', float(rs.pct_1_or_2_stars), '0.00', 2),
 ('Revenue Jan 2017 to Aug 2018', f'=Monthly!E{lastm}', float(mo.cumulative_revenue.iloc[-1]), '#,##0.00', 2), ('Revenue, state SP', '=By_State!C4', float(st.revenue), '#,##0.00', 2)]
for i, (n, f, v, fmt, dec) in enumerate(rows, 4):
    put(wr, i, 1, n, BD); put(wr, i, 2, f, BK, fmt); put(wr, i, 3, v, BL, fmt); put(wr, i, 4, f'=ROUND(B{i}-C{i},{dec})', BK, fmt); put(wr, i, 5, f'=IF(D{i}=0,"OK","CHECK")')
end = 3 + len(rows); put(wr, end + 2, 1, 'Overall', BD); put(wr, end + 2, 2, f'=IF(COUNTIF(E4:E{end},"OK")=ROWS(E4:E{end}),"ALL RECONCILED","REVIEW")', BD)
for col, w in zip('ABCDE', [34, 18, 18, 14, 12]): wr.column_dimensions[col].width = w
# ---------- Cleaning log
lg = json.load(open(os.path.join(root, 'docs/cleaning_log.json')))['log']; wl = wb.create_sheet('Cleaning_Log'); hdr(wl, 1, ['LogID', 'Issue', 'Table', 'Records', 'Action', 'Rationale'])
for i, e in enumerate(lg, 2):
    for j, k in enumerate(['LogID', 'Issue', 'Table', 'Records', 'Action', 'Rationale'], 1):
        x = wl.cell(row=i, column=j, value=e[k]); x.font = BK; x.alignment = Alignment(wrap_text=True, vertical='top'); x.border = BR
for col, w in zip('ABCDEF', [8, 50, 12, 10, 60, 60]): wl.column_dimensions[col].width = w
for s in wb.worksheets: s.sheet_view.showGridLines = False if s.title != 'Order_Data' else True
wb.save(os.path.join(root, 'excel/Olist_Excel_Prototype.xlsx')); print('saved')
