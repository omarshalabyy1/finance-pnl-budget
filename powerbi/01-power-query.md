# 1. Power Query

Written by `build_pbip.py` from the table specs. Power BI reads the clean CSV files in `output/`; Power Query only connects, types
and renames. All logic (period mapping, signs, hierarchy columns) is done in `analysis/prepare.py`. The parameter `OutputFolder` holds the full
path of the `output\` folder, with a closing backslash.

## Profit and Loss

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "fact_pl.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"month", type date}, {"organization_key", Int64.Type}, {"department_key", Int64.Type}, {"scenario_key", Int64.Type}, {"account_key", Int64.Type}, {"amount", type number}, {"signed_amount", type number}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"month", "Month"}, {"organization_key", "Organization Key"}, {"department_key", "Department Key"}, {"scenario_key", "Scenario Key"}, {"account_key", "Account Key"}, {"amount", "Amount"}, {"signed_amount", "Signed Amount"}})
in
    Renamed
```

## Scenario

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_scenario.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"scenario_key", Int64.Type}, {"scenario", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"scenario_key", "Scenario Key"}, {"scenario", "Scenario"}})
in
    Renamed
```

## Department

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_department.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"department_key", Int64.Type}, {"department", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"department_key", "Department Key"}, {"department", "Department"}})
in
    Renamed
```

## Account

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_account.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"account_key", Int64.Type}, {"account_code", type text}, {"account", type text}, {"account_group_key", Int64.Type}, {"account_group", type text}, {"section_key", Int64.Type}, {"section", type text}, {"account_type", type text}, {"operator", type text}, {"sign", Int64.Type}, {"budgeted", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"account_key", "Account Key"}, {"account_code", "Account Code"}, {"account", "Account"}, {"account_group_key", "Account Group Key"}, {"account_group", "Account Group"}, {"section_key", "Section Key"}, {"section", "Section"}, {"account_type", "Account Type"}, {"operator", "Operator"}, {"sign", "Sign"}, {"budgeted", "Budgeted"}})
in
    Renamed
```

## Organization

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_organization.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"organization_key", Int64.Type}, {"organization", type text}, {"organization_group", type text}, {"region", type text}, {"currency_code", type text}, {"currency", type text}, {"budgeted", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"organization_key", "Organization Key"}, {"organization", "Organization"}, {"organization_group", "Organization Group"}, {"region", "Region"}, {"currency_code", "Currency Code"}, {"currency", "Currency"}, {"budgeted", "Budgeted"}})
in
    Renamed
```

## Statement Line

```m
let
    Source = Csv.Document(File.Contents(OutputFolder & "dim_statement_line.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"line_order", Int64.Type}, {"line", type text}, {"line_kind", type text}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"line_order", "Line Order"}, {"line", "Line"}, {"line_kind", "Line Kind"}})
in
    Renamed
```
