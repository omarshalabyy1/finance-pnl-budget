# 0. Brief

**Audience.** A finance manager or owner who reads a monthly management pack: profit and loss, against last year and against budget.

**Business questions**
1. How did each profit and loss line move against last year?
2. Where does actual differ from budget, and which account groups and divisions drive it?
3. Which departments and cost groups carry the operating expenses, and how fast are they growing?
4. Are net sales, operating profit and net income growing against the same month a year earlier?

**Data.** A public finance fact table from the AdventureWorks data warehouse (Microsoft): amounts by month, division, department, scenario (Actual, Budget) and account, with an account hierarchy. Profiled by `analysis/prepare.py`; counts are in `06-checks.md`.

**KPIs** (formula, comparison)

| KPI | Formula | Comparison |
|---|---|---|
| Net sales | sum of signed amounts in section Net Sales | prior year |
| Gross margin % | (net sales + cost of sales) / net sales | prior year, in points |
| Operating profit | gross margin + operating expenses | prior year |
| Net income | operating profit + other income and expense + taxes | prior year |
| Operating expenses, labor expenses, opex % of sales | section and group sums, share of net sales | prior year |
| Budget scope actual against budget (net sales, cost of sales, operating expenses, operating profit) | actual for the same months, divisions and accounts the budget covers | budget |
| Last 12 months | the 12 months ending with the last month in view | the 12 months before |

No targets other than the budget in the data. Costs are negative so every subtotal is a sum.

**Limits stated on the report.** The budget covers one 12-month window, six divisions and 28 accounts, so the budget page compares like for like only. Amounts are shown as stored in the source; no currency conversion is applied.
