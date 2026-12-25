# 2. Model

**Process and grain (M1).** One row of `Profit and Loss` is the signed amount booked in one reporting month, for one organization, one department, one scenario (Actual or Budget) and one profit-and-loss account. Balance-sheet and statistical accounts are left out (see the second-fact check below).

![Star schema: Profit and Loss in the middle, 5 dimension tables around it, 5 relationships](../docs/star-schema.drawio.svg)

The diagram is `docs/star-schema.drawio.svg` (editable in app.diagrams.net). `diagramLayout.json` opens Model view in the same arrangement.

## Tables and grain

| Table | Kind | Grain | Rows |
|---|---|---|---|
| `Profit and Loss` | Fact | One row per reporting month, organization, department, scenario (Actual or Budget) and profit-and-loss account. | 29,842 |
| `Date` | Dimension | One row per calendar day from the first to the last day of the reported months. | 1,127 |
| `Scenario` | Dimension | One row per scenario that has fact rows (Actual, Budget). | 2 |
| `Department` | Dimension | One row per department group with fact rows. | 7 |
| `Account` | Dimension | One row per profit-and-loss account (a leaf of the chart of accounts). | 35 |
| `Organization` | Dimension | One row per organization with fact rows (nine). | 9 |
| `Statement Line` | Disconnected axis | One row per line of the statement (eight). | 8 |
| `_Measures` | Measures | No rows: holds the measures only. | |

7 data tables and `_Measures` (121 measures, display folders: Building blocks, Actual, Prior year, Budget, Last 12 months, KPI deltas).

## Relationships

All one to many, single direction, from the one side (dimension) to the many side. No bridge, no bidirectional filter.

| From (many) | To (one) | Cardinality | Direction | Active |
|---|---|---|---|---|
| `Profit and Loss`[Month] | `Date`[Date] | many to one | single, one to many | yes |
| `Profit and Loss`[Account Key] | `Account`[Account Key] | many to one | single, one to many | yes |
| `Profit and Loss`[Organization Key] | `Organization`[Organization Key] | many to one | single, one to many | yes |
| `Profit and Loss`[Department Key] | `Department`[Department Key] | many to one | single, one to many | yes |
| `Profit and Loss`[Scenario Key] | `Scenario`[Scenario Key] | many to one | single, one to many | yes |

`Statement Line` has no relationship on purpose (see below).

## Hierarchies (M4)

The source holds each hierarchy as a parent-child table. Its levels are columns of one dimension, so every level is one relationship from the fact (star schema):

- **Section > Account Group > Account**, columns of `Account`. The chart of accounts has 99 rows; the 35 profit-and-loss leaves are the rows of `Account`. Where the chart has no level between section and account, the group repeats the account name (for example Commissions), so the Account Group treemap is complete.
- **Region > Organization Group > Organization**, columns of `Organization`. The source gives every organization a parent. `Organization Group` is the operation a division sits under (USA Operations holds the five US divisions; Canadian Division, France, Germany and Australia sit directly under their region and repeat their own name).
- **Department** is flat: the source gives all seven departments the same single parent (Corporate, itself a department with rows), so there is no level to add.

## Currency (M7)

`DimOrganization` carries a currency key. `Currency Code` and `Currency` are columns of `Organization`; the codes come from `DimCurrency.csv` of the same AdventureWorks sample, because the organization file only has the key (`config/project.json`, `currencies`). The source does not say whether the fact amounts are already converted, so no measure converts anything and amounts stay as stored.

## Disconnected axis (M10)

`Statement Line` has eight rows: Net Sales, Cost of Sales, Gross Margin, Operating Expenses, Operating Profit, Other Income and Expense, Taxes, Net Income. Three of them (Gross Margin, Operating Profit, Net Income) are subtotals of several sections, so they cannot be reached through a relationship to `Account`. The statement tables use `Statement Line`[Line] as rows, and the measures `Line Amt`, `Line Actual` and `Line Budget` pick the amount with SELECTEDVALUE. It is used by 2 visuals and 1 measures, so it is kept.

## Second fact table: what I checked (M2)

Actual and Budget stay in one fact with `Scenario`: they share the grain, so two facts would only duplicate every dimension. The source file also holds 8,124 balance-sheet rows and 1,439 statistical rows (39,409 in total, 29,846 profit and loss).
- Balance sheet: 8,124 rows, Actual only, 38 posting dates, 33 accounts, 3 departments; assets equal liabilities and equity on all but 0 dates. This is a real second process (month-end position, a periodic snapshot), not a different cut of the profit and loss.
- Statistical accounts: 1,439 rows, 3 accounts (headcount, units, unit price, square footage), Actual only. Different units, not money.
- Decision: not added. The report is a profit-and-loss pack. A balance-sheet fact would need its own account hierarchy (assets, liabilities, equity), semi-additive measures and a page, and no visual or measure of this report would use it, so rule M10 would fail. If the pack grows a balance-sheet page, it is the second fact: `Date`, `Organization` (with group, region and currency) and `Department` are already shared dimensions.

## Keys (M8)

Every dimension key is a surrogate integer numbered in presentation order, so the key also sorts its column. Department and Scenario keys are the source keys, which are already 1 to n. The source account number is kept as `Account Code`. No fact row has a missing key (`prepare.py` stops if one does), so no Unknown member (key -1) was added: it would only put an empty entry in every slicer.

## Signs

The source gives every account a parent and an operator (+ or -). The sign of an account in net income is the product of the operators from the account up to Net Income. `prepare.py` stores it as `Signed Amount` and proves it a second way by rolling the accounts up level by level. Income counts plus and costs minus, so every subtotal is a plain sum. Gross Margin, Operating Profit and Net Income are measures over the five sections.

## Trade-off

Every attribute is one hop from the fact: group and section repeat on the account rows; organization group, region and currency on the organization rows. No speed claim is made: nothing was timed (`analysis/baseline.py` proves the numbers are unchanged, not that the model is faster or slower).

## Tables

### Profit and Loss

The profit-and-loss fact: one signed amount for each month, organization, department, scenario and account. Hidden columns only; use the measures.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Month | dateTime | yes | Reporting month (first day). Joins to the Date table. |
| Organization Key | int64 | yes | Key of the Organization this row belongs to. Hidden: use the Organization columns instead. |
| Department Key | int64 | yes | Key of the Department this row belongs to. Hidden: use the Department columns instead. |
| Scenario Key | int64 | yes | Key of the Scenario this row belongs to. Hidden: use the Scenario columns instead. |
| Account Key | int64 | yes | Key of the Account this row belongs to. Hidden: use the Account columns instead. |
| Amount | double | yes | Amount as stored in the source: income positive, costs also positive. |
| Signed Amount | double | yes | Amount with the sign it has in net income: income plus, costs minus. Every subtotal is a plain sum of this column. |

### Date

Calendar: one row per day. Marked as the date table; the fact joins on its month.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Date | dateTime |  | Calendar day. The fact joins on the first day of its month. |
| Year | int64 |  | Calendar year. |
| Month Number | int64 | yes | Month of the year, 1 to 12. Sorts the Month column. |
| Month | string |  | Month name, three letters. |
| Year Month Number | int64 | yes | Year times 100 plus month. Sorts the Year Month column. |
| Year Month | string |  | Year and month as yyyy-MM. |
| Year Quarter Number | int64 | yes | Year times 10 plus quarter. Sorts the Year Quarter column. |
| Year Quarter | string |  | Year and quarter, for example 2013 Q4. |
| Fiscal Year | int64 |  | Fiscal year ends in June and is named by the year it ends. |
| In Budget Window | boolean |  | True for the 12 months the budget covers. |

### Scenario

Actual or Budget. Every measure chooses one of them.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Scenario Key | int64 | yes | Surrogate key of the scenario. |
| Scenario | string |  | Actual or Budget. The source also lists Forecast, which has no rows. |

### Department

The department that books the amount. Flat: the source gives every department the same single parent, so there is no hierarchy to normalize.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Department Key | int64 | yes | Surrogate key of the department (the source key, already 1 to 7). |
| Department | string |  | Department group that books the cost, for example Sales and Marketing. |

### Account

Profit-and-loss accounts, the lowest level of the chart of accounts. Each carries its account group and its section.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Account Key | int64 | yes | Surrogate key of the account, numbered in chart-of-accounts order. Sorts the Account column. |
| Account Code | string |  | Account number from the chart of accounts, for example 4110. |
| Account | string |  | Profit-and-loss account (a leaf of the chart of accounts), in statement order. |
| Account Group Key | int64 | yes | Position of the account group in statement order. Sorts the Account Group column. |
| Account Group | string |  | Cost or income group, for example Labor Expenses. Where the chart of accounts has no level between section and account, the group repeats the account name. |
| Section Key | int64 | yes | Position of the section in statement order. Sorts the Section column. |
| Section | string |  | Profit-and-loss section: Net Sales, Cost of Sales, Operating Expenses, Other Income and Expense or Taxes. |
| Account Type | string | yes | Revenue or Expenditures, as the source labels the account. Not used by a visual. |
| Operator | string | yes | Plus or minus sign the source gives the account against its parent. |
| Sign | int64 | yes | Sign of the account in net income, the product of the operators up to Net Income (1 or -1). |
| Budgeted | string |  | Yes when the budget has a line for this account. |

### Organization

Divisions and countries that book the amounts. Each carries its organization group, region and currency.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Organization Key | int64 | yes | Surrogate key of the organization (division, country or operation that books the amount). |
| Organization | string |  | Division or country that books the amount, for example Northeast Division or France. |
| Organization Group | string |  | Operation the organization sits under, for example USA Operations. Canadian Division, France, Germany and Australia sit directly under their region and repeat their own name. |
| Region | string |  | North America, Europe or Pacific. |
| Currency Code | string |  | Three-letter ISO code, for example USD. |
| Currency | string |  | Currency the organization is set up in. The source does not say whether the fact amounts are already converted, so the report shows them as stored. |
| Budgeted | string |  | Yes when the budget has lines for this division. |

### Statement Line

Disconnected on purpose: it only supplies the eight rows of the statement table. Gross Margin, Operating Profit and Net Income are subtotals of several sections, so they cannot be filtered through a relationship; the measures Line Amt, Line Actual and Line Budget choose the amount for each row.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Line Order | int64 | yes | Position of the line in the statement. Sorts the Line column. |
| Line | string |  | Row of the profit-and-loss statement, from Net Sales to Net Income. The measure Line Amt reads the row and returns its amount. |
| Line Kind | string | yes | Line, subtotal or total. |

### _Measures

All measures of the model, in display folders. No data.

| Column | Type | Hidden | Description |
|---|---|---|---|
| Column1 | string | yes | Placeholder column that lets the table exist. Hidden. |
