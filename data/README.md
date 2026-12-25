# Data

The source files are not committed. Put these five files from the AdventureWorks data warehouse sample in `data/input/`:

| File | Used for |
|---|---|
| `FactFinance.csv` | amounts by posting date, division, department group, scenario, account (39,409 rows) |
| `DimAccount.csv` | chart of accounts: parent, code, name, type, operator |
| `DimOrganization.csv` | divisions and countries, parent, currency key |
| `DimDepartmentGroup.csv` | departments |
| `DimScenario.csv` | Actual, Budget, Forecast |

Source: <https://github.com/microsoft/sql-server-samples/tree/master/samples/databases/adventure-works/data-warehouse-install-script>
(Microsoft SQL Server sample code, MIT licence; no separate licence for the data files was found).

The files are pipe-delimited with no header row. `python analysis/prepare.py` reads them and writes the clean tables to `output/`.
