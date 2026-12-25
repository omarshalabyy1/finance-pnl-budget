# Profit and loss against budget

A Power BI management pack: net sales to net income, against last year and against budget, by division, department and account.
The model has one signed profit-and-loss fact, a star schema (7 data tables, 5 relationships), and 121 explicit measures.

![Budget against actual: four cards, the gap per statement line, the account groups and divisions behind it, and how the gap built up month by month](docs/screenshots/2-budget.png)

## The problem

A finance manager gets one extract of the ledger and has to answer four questions every month. How did each line of the profit and loss move against last year? Where does actual differ from budget? Which departments and cost groups carry the expenses? Are sales and profit ahead of the same month a year earlier? In a spreadsheet each answer is a separate pivot, and the subtotals (gross margin, operating profit, net income) depend on which accounts are added and which are subtracted.

## The solution

1. **Prepare** (`analysis/prepare.py`): reads the finance fact table and its account, division, department and scenario tables, keeps the 29,846 profit-and-loss rows of 39,409, maps each posting date to its reporting month, gives every account its sign in net income, and writes clean tables to `output/`. The sign rule is proved a second way by rolling the accounts up level by level, and the script stops if the two differ.
2. **Model** (`powerbi/pnl-budget.SemanticModel`): one fact (month, organization, department, scenario, account), Date, Scenario, Department, Account (with its group and section), Organization (with its organization group, region and currency), and one disconnected table for the statement lines. Costs are negative, so every subtotal is a sum. Grain, relationships and the diagram are in [powerbi/02-model.md](powerbi/02-model.md).
3. **Report** (`powerbi/pnl-budget.Report`): a cover and four pages, each built around one question.
4. **Check** (`powerbi/06-checks.md`): the number every card and table must show, computed from the source by script.

## The data

Public finance tables from the AdventureWorks data warehouse sample published by Microsoft:
<https://github.com/microsoft/sql-server-samples/tree/master/samples/databases/adventure-works/data-warehouse-install-script>
(`FactFinance.csv`, `DimAccount.csv`, `DimOrganization.csv`, `DimDepartmentGroup.csv`, `DimScenario.csv`). The repository is under the MIT licence. The data files are not copied into this repo; see [data/README.md](data/README.md).

What the data holds, measured by `analysis/prepare.py`:

| Item | Value |
|---|---|
| Source rows | 39,409 (29,846 profit and loss, 8,124 balance sheet, 1,439 statistical) |
| Fact rows loaded | 29,842 (4 rows share a key after the period mapping and are summed) |
| Months | 37, December 2010 to December 2013 |
| Scenarios | Actual (24,996 rows) and Budget (4,846 rows); no forecast rows |
| Budget window | December 2010 to November 2011, six divisions, 28 accounts |

## What the report shows

Year 2013 against 2012, all regions (from `powerbi/06-checks.md`):

| Measure | 2013 | 2012 | Change |
|---|---|---|---|
| Net sales | 42.9M | 35.3M | +21.4% |
| Gross margin | 68.1% | 69.6% | -1.5 points |
| Operating profit | 11.0M | 9.8M | +11.5% |
| Net income | 8.6M | 6.9M | +23.7% |

Against budget, for the budgeted months, divisions and accounts: net sales 21.8M against 24.2M (-9.7%), operating expenses 8.3M against 7.5M (11.0% over), operating profit 6.1M against 8.3M (-26.6%).

## Pages

| Page | Question |
|---|---|
| Home | Where do I start? |
| Profit & loss | How did each line move against last year? |
| Budget | Where does actual differ from budget? |
| Departments | Who spends the money? |
| Trend | Are we ahead of the same month last year? |

![Profit and loss against last year](docs/screenshots/1-profit-and-loss.png)

## Limits you should know

- The budget covers one 12-month window, six divisions and 28 accounts, so the budget page compares like for like only and leaves other months blank.
- The source stores a currency for each division but does not say whether the fact amounts are already converted. Amounts are shown as stored, with no currency symbol and no conversion.
- The 39 posting dates in the source are not calendar month-ends. A date on the first of a month belongs to the month before it; with that rule the months run without gaps (Dec 2010 to Dec 2013 for Actual, Dec 2010 to Nov 2011 for Budget).
- The report was refreshed in Power BI Desktop on 2026-12-25 with no table or measure error, and the Profit & loss and Budget pages show the numbers of [powerbi/06-checks.md](powerbi/06-checks.md). The other pages were not compared figure by figure.
- `powerbi/build_pbip.py` writes the whole report again. The SVG visuals and chart changes added to the `.pbip` afterwards are not in the script, so running it (or `run.py`) removes them.

## Run it

```
pip install -r requirements.txt
python run.py
```

`run.py` runs `analysis/prepare.py`, `analysis/write_checks.py` and `powerbi/build_pbip.py`. Open `powerbi/pnl-budget.pbip` in Power BI Desktop and refresh. The parameter `OutputFolder` is set to the full path of this repo's `output\` folder when the project is built; change it in Power Query if you move the folder.

## Layout

```
analysis/     prepare.py (clean tables, checks.json, numbers.json), write_checks.py, baseline.py (proves the numbers did not move)
config/       project.json (file names, sections, default year)
data/         README.md (where the source files come from); input/ is not committed
docs/         screenshots/, star-schema.drawio.svg (model diagram)
output/       clean tables (not committed)
numbers.json   row count per table and the headline figures (written by prepare.py)
powerbi/      build_pbip.py, measures.py, diagram.py, baseline.json, the build-pack documents, the .pbip project
```
