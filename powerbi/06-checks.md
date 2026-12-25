# 6. Checks

The numbers each page must show. Every value below is computed by `analysis/write_checks.py` from `output/checks.json`,
which `analysis/prepare.py` writes from the source files. If a card shows anything else, the build is wrong.

Slicers as the report opens: Year 2013 on Profit & loss and Departments, everything else cleared. Amounts are shown as stored in
the source, costs are negative, and no currency conversion is applied.

## Row counts (Data view)

| # | Table | Rows |
|---|---|---|
| C1 | `Profit and Loss` | 29,842 |
| C2 | `Account` | 35 |
| C3 | `Organization` | 9 |
| C4 | `Department` | 7 |
| C5 | `Scenario` | 2 |
| C6 | `Statement Line` | 8 |
| C7 | `Date` | 1,127 |

`Date` is a calculated table, one row per day from 2010-12-01 to 2013-12-31. `_Measures` holds the measures and no rows.

Source rows: 39,409 in `FactFinance`: 29,846 profit and loss, 8,124 balance sheet, 1,439 statistical. Only the profit and loss rows are loaded; 4 rows share a key after the period mapping and are summed, which leaves 29,842 fact rows.


## Profit & loss (Year 2013, all regions)

| # | Visual | Must show | Exact value |
|---|---|---|---|
| C8 | Net sales card | 42.9M, prior year 35.3M, ▲ 21.4% | 42,856,930.86 |
| C9 | Gross margin card | 68.1%, prior year 69.6%, ▼ 1.5 pts | 29,204,882.54 |
| C10 | Operating profit card | 11.0M, prior year 9.8M, ▲ 11.5% | 10,953,495.90 |
| C11 | Net income card | 8.6M, prior year 6.9M, ▲ 23.7% | 8,551,500.52 |

## Profit & loss statement table (Year 2013)

| # | Line | Actual | Prior year | Change |
|---|---|---|---|---|
| C12 | Net Sales | 42,856,930.86 | 35,298,263.43 | +21.4% |
| C13 | Cost of Sales | -13,652,048.32 | -10,725,214.82 | -27.3% |
| C14 | Gross Margin | 29,204,882.54 | 24,573,048.61 | +18.8% |
| C15 | Operating Expenses | -18,251,386.64 | -14,750,839.50 | -23.7% |
| C16 | Operating Profit | 10,953,495.90 | 9,822,209.11 | +11.5% |
| C17 | Other Income and Expense | 16,898.44 | 14,314.14 | +18.1% |
| C18 | Taxes | -2,418,893.82 | -2,921,485.87 | +17.2% |
| C19 | Net Income | 8,551,500.52 | 6,915,037.38 | +23.7% |

## Net sales by region (Year 2013)

| # | Region | Net sales |
|---|---|---|
| C20 | Europe | 6,441,397.95 |
| C21 | North America | 33,090,061.65 |
| C22 | Pacific | 3,325,471.26 |

## Budget against actual (no year slicer; budget scope)

| # | Card | Actual | Budget | Badge |
|---|---|---|---|---|
| C23 | Net Sales | 21,821,826.43 | 24,161,650.00 | ▼ 9.7% |
| C24 | Cost of Sales | -7,398,906.58 | -8,356,700.00 | ▲ 11.5% |
| C25 | Operating Expenses | -8,329,775.70 | -7,507,200.00 | ▼ 11.0% |
| C26 | Operating Profit | 6,093,144.15 | 8,297,750.00 | ▼ 26.6% |

Budget scope: 2010-12-01 to 2011-11-01 (12 months), divisions Canadian Division, Central Division, Northeast Division, Northwest Division, Southeast Division, Southwest Division, 28 accounts.
Actual operating profit in those months outside the budgeted accounts and divisions (left out of the comparison): -8,416.89.

## Departments (Year 2013)

| # | Visual | Must show | Exact value |
|---|---|---|---|
| C27 | Operating expenses card | -18.3M, prior year -14.8M, ▼ 23.7% | -18,251,386.64 |
| C28 | Labor expenses card | -14.4M, prior year -12.0M, ▼ 19.7% | -14,396,885.71 |
| C29 | Opex % of sales card | 42.6%, prior year 41.8%, ▲ 0.8 pts (lower is better) |  |
| C30 | Net sales card | 42.9M | 42,856,930.86 |

## Operating cost by department (Year 2013, shown as positive cost)

| # | Department | Cost | Prior year | Change |
|---|---|---|---|---|
| C31 | Corporate | 7,383,401.75 | 6,265,388.49 | +17.8% |
| C32 | Executive General and Administration | 1,637,217.47 | 1,020,369.47 | +60.5% |
| C33 | Inventory Management | 711,531.92 | 609,127.46 | +16.8% |
| C34 | Manufacturing | 535,869.62 | 462,459.92 | +15.9% |
| C35 | Quality Assurance | 258,125.12 | 249,906.72 | +3.3% |
| C36 | Research and Development | 7,468,922.96 | 5,893,985.14 | +26.7% |
| C37 | Sales and Marketing | 256,317.80 | 249,602.30 | +2.7% |

## Operating cost by account group and division (Year 2013)

| # | Group or division | Cost |
|---|---|---|
| C38 | Commissions | 1,413,457.80 |
| C39 | Depreciation | 627,784.88 |
| C40 | Labor Expenses | 14,396,885.71 |
| C41 | Marketing | 109,936.31 |
| C42 | Office Supplies | 111,988.16 |
| C43 | Other Expenses | 71,043.54 |
| C44 | Professional Services | 115,677.52 |
| C45 | Rent | 238,773.82 |
| C46 | Telephone and Utilities | 679,872.46 |
| C47 | Travel Expenses | 485,966.44 |
| C48 | Australia | 1,545,801.21 |
| C49 | Canadian Division | 3,326,878.10 |
| C50 | Central Division | 1,826,237.90 |
| C51 | France | 1,845,042.66 |
| C52 | Germany | 1,099,816.57 |
| C53 | Northeast Division | 2,173,110.50 |
| C54 | Northwest Division | 2,327,771.80 |
| C55 | Southeast Division | 1,708,260.00 |
| C56 | Southwest Division | 2,398,467.90 |

## Trend (no slicers; last 12 months = 2013)

| # | Card | Must show | Exact value |
|---|---|---|---|
| C57 | Net sales, 12 months | 42.9M, prior 12 months 35.3M, ▲ 21.4% | 42,856,930.86 |
| C58 | Op. profit, 12 months | 11.0M, prior 9.8M, ▲ 11.5% | 10,953,495.90 |
| C59 | Net income, 12 months | 8.6M, prior 6.9M, ▲ 23.7% | 8,551,500.52 |
| C60 | Op. margin, 12 months | 25.6%, prior 27.8%, ▼ 2.3 pts |  |

## Baseline before the redesign against now

`powerbi/baseline.json` was captured from the tables as they were before the model was normalized (8 tables, flat account and organization columns). `analysis/baseline.py` recomputes the same figures from the current tables by joining Account and Organization back onto the fact. It exits with an error if any figure differs.

| Figure | Before | Now | Same |
|---|---|---|---|
| Actual, all months: Net Sales | 103,072,498.59 | 103,072,498.59 | yes |
| Actual, all months: Cost of Sales | -32,651,198.98 | -32,651,198.98 | yes |
| Actual, all months: Gross Margin | 70,421,299.61 | 70,421,299.61 | yes |
| Actual, all months: Operating Expenses | -42,547,825.20 | -42,547,825.20 | yes |
| Actual, all months: Operating Profit | 27,873,474.41 | 27,873,474.41 | yes |
| Actual, all months: Other Income and Expense | 50,937.46 | 50,937.46 | yes |
| Actual, all months: Taxes | -7,243,791.01 | -7,243,791.01 | yes |
| Actual, all months: Net Income | 20,680,620.86 | 20,680,620.86 | yes |
| Budget, all months: Net Sales | 24,161,650.00 | 24,161,650.00 | yes |
| Budget, all months: Operating Profit | 8,297,750.00 | 8,297,750.00 | yes |
| Budget, all months: Net Income | 8,297,750.00 | 8,297,750.00 | yes |
| Actual 2012: Net Income | 6,915,037.38 | 6,915,037.38 | yes |
| Actual 2013: Net Income | 8,551,500.52 | 8,551,500.52 | yes |
| 7 department totals, 2013 | -18,251,386.64 (sum) | -18,251,386.64 (sum) | yes |
| 9 organization totals, 2013 | 42,856,930.86 (sum) | 42,856,930.86 (sum) | yes |
| 3 region totals, 2013 | 42,856,930.86 (sum) | 42,856,930.86 (sum) | yes |
| 10 account group totals, 2013 | -18,251,386.64 (sum) | -18,251,386.64 (sum) | yes |
| Fact rows | 29,842 | 29,842 | yes |
| Fingerprint of every fact row with all names resolved (SHA-256) | `63f6c54fea72c171...` | `63f6c54fea72c171...` | yes |

All 12 headline groups identical: **yes**. Table rows before: fact_pl 29,842, dim_account 35, dim_organization 9, dim_department 7, dim_scenario 2, dim_pl_line 8.


## If a number is off

| Symptom | Likely cause |
|---|---|
| Every amount is zero or blank | `OutputFolder` points to the wrong folder: set it to the full path of `output\`, then Refresh |
| Net sales are double what is shown above | the Scenario filter is missing from a measure, so Actual and Budget are added together |
| Budget variance is far too large | the budget-scope filters on `Budgeted` or `In Budget Window` were removed from a measure |
| Prior year is blank | `Date` is not marked as the date table, or the Year slicer is not on one year |
| Months are missing or doubled | `'Profit and Loss'[Month]` was typed as text; it must be a date |
