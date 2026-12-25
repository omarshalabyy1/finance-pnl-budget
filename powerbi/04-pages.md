# 4. Pages

Written by `build_pbip.py`. Each page is 1280 x 720 with a drawn background (sidebar, cards, KPI icon tiles); visuals sit on the cards.

## Home (`pg00Home`)

| Visual | Type | Fields |
|---|---|---|
| card0Profit | actionButton |  |
| card1Budget | actionButton |  |
| card2Departments | actionButton |  |
| card3Trend | actionButton |  |

## Profit & loss (`pg01Profit`)

| Visual | Type | Fields |
|---|---|---|
| brandName | textbox |  |
| brandSub | textbox |  |
| footnote1 | textbox |  |
| footnote2 | textbox |  |
| nav0Home | actionButton |  |
| nav1Profit | actionButton |  |
| nav2Budget | actionButton |  |
| nav3Departments | actionButton |  |
| nav4Trend | actionButton |  |
| headerTitle | textbox |  |
| headerSubtitle | textbox |  |
| slicerYear | slicer | Year |
| slicerRegion | slicer | Region |
| slicerDepartment | slicer | Department |
| kpi0Net | cardVisual | Net Sales, Net Sales vs prior year Label |
| kpi1Gross | cardVisual | Gross Margin %, Gross Margin % vs prior year Label |
| kpi2Operating | cardVisual | Operating Profit, Operating Profit vs prior year Label |
| kpi3Net | cardVisual | Net Income, Net Income vs prior year Label |
| mxStatement | pivotTable | Line, Line Actual, Line PY, Line vs PY % |
| colMonthly | lineClusteredColumnComboChart | Month, Net Sales, Operating Profit, Operating Margin % |
| barOpex | barChart | Account Group, Operating Expenses Cost |
| barRegion | donutChart | Region, Net Sales |

## Budget (`pg02Budget`)

| Visual | Type | Fields |
|---|---|---|
| brandName | textbox |  |
| brandSub | textbox |  |
| footnote1 | textbox |  |
| footnote2 | textbox |  |
| nav0Home | actionButton |  |
| nav1Profit | actionButton |  |
| nav2Budget | actionButton |  |
| nav3Departments | actionButton |  |
| nav4Trend | actionButton |  |
| headerTitle | textbox |  |
| headerSubtitle | textbox |  |
| slicerRegion | slicer | Region |
| slicerDepartment | slicer | Department |
| kpi0Net | cardVisual | Net Sales (Budget Scope), Net Sales (Budget Scope) vs budget Label |
| kpi1Cost | cardVisual | Cost of Sales (Budget Scope), Cost of Sales (Budget Scope) vs budget Label |
| kpi2Operating | cardVisual | Operating Expenses (Budget Scope), Operating Expenses (Budget Scope) vs budget Label |
| kpi3Operating | cardVisual | Operating Profit (Budget Scope), Operating Profit (Budget Scope) vs budget Label |
| mxBudget | pivotTable | Line, Line Actual (Budget Scope), Line Budget, Line Variance, Line Variance % |
| barGroupVariance | barChart | Account Group, Variance to Budget |
| barDivisionVariance | barChart | Organization, Variance to Budget |
| colMonthVariance | clusteredColumnChart | Year Month, Variance to Budget |

## Departments (`pg03Departments`)

| Visual | Type | Fields |
|---|---|---|
| brandName | textbox |  |
| brandSub | textbox |  |
| footnote1 | textbox |  |
| footnote2 | textbox |  |
| nav0Home | actionButton |  |
| nav1Profit | actionButton |  |
| nav2Budget | actionButton |  |
| nav3Departments | actionButton |  |
| nav4Trend | actionButton |  |
| headerTitle | textbox |  |
| headerSubtitle | textbox |  |
| slicerYear | slicer | Year |
| slicerRegion | slicer | Region |
| kpi0Operating | cardVisual | Operating Expenses, Operating Expenses vs prior year Label |
| kpi1Labor | cardVisual | Labor Expenses, Labor Expenses vs prior year Label |
| kpi2Opex | cardVisual | Opex % of Net Sales, Opex % of Net Sales vs prior year Label |
| kpi3Net | cardVisual | Net Sales, Net Sales vs prior year Label |
| barDepartment | lineClusteredColumnComboChart | Department, Operating Expenses Cost, Operating Expenses Cost vs PY % |
| tbDepartment | tableEx | Department, Operating Expenses Cost, Operating Expenses Cost PY, Operating Expenses Cost vs PY % |
| barGroup | treemap | Account Group, Operating Expenses Cost |
| barDivision | barChart | Organization, Operating Expenses Cost |

## Trend (`pg04Trend`)

| Visual | Type | Fields |
|---|---|---|
| brandName | textbox |  |
| brandSub | textbox |  |
| footnote1 | textbox |  |
| footnote2 | textbox |  |
| nav0Home | actionButton |  |
| nav1Profit | actionButton |  |
| nav2Budget | actionButton |  |
| nav3Departments | actionButton |  |
| nav4Trend | actionButton |  |
| headerTitle | textbox |  |
| headerSubtitle | textbox |  |
| slicerRegion | slicer | Region |
| slicerDepartment | slicer | Department |
| kpi0Net | cardVisual | Net Sales L12M, Net Sales L12M vs prior 12 months Label |
| kpi1Operating | cardVisual | Operating Profit L12M, Operating Profit L12M vs prior 12 months Label |
| kpi2Net | cardVisual | Net Income L12M, Net Income L12M vs prior 12 months Label |
| kpi3Operating | cardVisual | Operating Margin % L12M, Operating Margin % L12M vs prior 12 months Label |
| lnNetSales | lineChart | Year Month, Net Sales, Net Sales PY |
| lnOperatingProfit | lineChart | Year Quarter, Operating Profit, Operating Profit PY |
| lnNetIncome | clusteredColumnChart | Year Quarter, Net Income, Net Income PY |
