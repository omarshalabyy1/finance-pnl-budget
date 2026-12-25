"""Write the Power BI project (pnl-budget.pbip) from output/ (analysis/prepare.py), powerbi/measures.py and the page layout below.

Run from the repo root, after analysis/prepare.py:  python powerbi/build_pbip.py [--no-backgrounds]
Writes: TMDL semantic model, PBIR report, theme and the drawn page backgrounds (Pillow, no browser).
"""
import json
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from config import load_config  # noqa: E402
from measures import M as MEASURES  # noqa: E402
import pbip_lib as L  # noqa: E402
import pil_render as R  # noqa: E402
from diagram import write_diagram, write_layout  # noqa: E402
from pbip_lib import (chart, column, container, guid, in_filter, kpi_card, matrix, nav_button, slicer, textbox, top_n, write)  # noqa: E402

cfg = load_config()
checks = json.loads((cfg["output_dir"] / "checks.json").read_text(encoding="utf-8"))
brand = json.loads((HERE / "brand" / "brand.json").read_text(encoding="utf-8"))
st = L.Style(brand)
NAME = "pnl-budget"
REP, SEM = HERE / f"{NAME}.Report", HERE / f"{NAME}.SemanticModel"
BASE_THEME, CUSTOM_THEME = "CY26SU09", "FinanceTheme.json"
TITLE = cfg["title"]
DEFAULT_YEAR = cfg["report"]["default_year"]
NO_BACKGROUNDS = "--no-backgrounds" in sys.argv
OUTPUT = str(cfg["output_dir"].absolute()) + "\\"


def mon(iso):
    return date.fromisoformat(iso).strftime("%b %Y")


# ================================================================== semantic model
def col(name, dtype, source=None, hidden=False, fmt=None, m_type=None, summarize="none", **kw):
    c = {"name": name, "dtype": dtype, "hidden": hidden, "fmt": fmt, "summarize": summarize, **kw}
    if source:
        c["source"], c["m_type"] = source, m_type
    return c


def csv_table(name, file, columns, role=None, grain=None, desc=None, hidden=False):
    return {"name": name, "kind": "m", "role": role, "grain": grain, "desc": desc, "columns": columns, "m": L.m_csv(file, columns), "hidden": hidden}


NUM, TEXT, INT, DATE = "type number", "type text", "Int64.Type", "type date"
lo, hi = checks["date_range"]["start"], checks["date_range"]["end"]
bw_first, bw_last = checks["budget_window"]["first"], checks["budget_window"]["last"]
y1, m1, d1 = (int(x) for x in lo.split("-"))
y2, m2, d2 = (int(x) for x in hi.split("-"))
by1, bm1, _ = (int(x) for x in bw_first.split("-"))
by2, bm2, _ = (int(x) for x in bw_last.split("-"))
bend = date(by2 + (bm2 == 12), bm2 % 12 + 1, 1) - timedelta(days=1)


def key(name, source, desc):
    """A surrogate key: hidden, whole number, never summed."""
    return col(name, "int64", source, True, "0", INT, key=True, desc=desc)


def fk(name, source, target):
    return col(name, "int64", source, True, "0", INT, desc=f"Key of the {target} this row belongs to. Hidden: use the {target} columns instead.")


def level(name, stem, desc):
    """A level kept as columns of its dimension: the name, sorted by a hidden statement-order key."""
    return [col(f"{name} Key", "int64", f"{stem}_key", True, "0", INT, desc=f"Position of the {name.lower()} in statement order. Sorts the {name} column."),
            col(name, "string", stem, False, None, TEXT, sort_by=f"{name} Key", desc=desc)]


# Each table: name, kind, grain (one sentence), desc (shown in Power BI), columns. Order = presentation order of the model.
TABLES = [
    csv_table("Profit and Loss", "fact_pl.csv", [
        col("Month", "dateTime", "month", True, "mmm yyyy", DATE, desc="Reporting month (first day). Joins to the Date table."),
        fk("Organization Key", "organization_key", "Organization"),
        fk("Department Key", "department_key", "Department"),
        fk("Scenario Key", "scenario_key", "Scenario"),
        fk("Account Key", "account_key", "Account"),
        col("Amount", "double", "amount", True, "#,0.00", NUM, desc="Amount as stored in the source: income positive, costs also positive."),
        col("Signed Amount", "double", "signed_amount", True, "#,0.00", NUM,
            desc="Amount with the sign it has in net income: income plus, costs minus. Every subtotal is a plain sum of this column.")],
        role="Fact",
        grain="One row per reporting month, organization, department, scenario (Actual or Budget) and profit-and-loss account.",
        desc="The profit-and-loss fact: one signed amount for each month, organization, department, scenario and account. Hidden columns only; use the measures."),
    {
        "name": "Date", "kind": "calculated", "category": "Time", "role": "Dimension",
        "grain": "One row per calendar day from the first to the last day of the reported months.",
        "desc": "Calendar: one row per day. Marked as the date table; the fact joins on its month.",
        "columns": [
            col("Date", "dateTime", fmt="dd mmm yyyy", key=True, calc=True, desc="Calendar day. The fact joins on the first day of its month."),
            col("Year", "int64", fmt="0", calc=True, desc="Calendar year."),
            col("Month Number", "int64", fmt="0", hidden=True, calc=True, desc="Month of the year, 1 to 12. Sorts the Month column."),
            col("Month", "string", calc=True, sort_by="Month Number", desc="Month name, three letters."),
            col("Year Month Number", "int64", fmt="0", hidden=True, calc=True, desc="Year times 100 plus month. Sorts the Year Month column."),
            col("Year Month", "string", calc=True, sort_by="Year Month Number", desc="Year and month as yyyy-MM."),
            col("Year Quarter Number", "int64", fmt="0", hidden=True, calc=True, desc="Year times 10 plus quarter. Sorts the Year Quarter column."),
            col("Year Quarter", "string", calc=True, sort_by="Year Quarter Number", desc="Year and quarter, for example 2013 Q4."),
            col("Fiscal Year", "int64", fmt="0", calc=True, desc="Fiscal year ends in June and is named by the year it ends."),
            col("In Budget Window", "boolean", calc=True, desc="True for the 12 months the budget covers.")],
        "dax": f"""ADDCOLUMNS (
    CALENDAR ( DATE ( {y1}, {m1}, {d1} ), DATE ( {y2}, {m2}, {d2} ) ),
    "Year", YEAR ( [Date] ),
    "Month Number", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "MMM" ),
    "Year Month Number", YEAR ( [Date] ) * 100 + MONTH ( [Date] ),
    "Year Month", FORMAT ( [Date], "yyyy-MM" ),
    "Year Quarter Number", YEAR ( [Date] ) * 10 + QUARTER ( [Date] ),
    "Year Quarter", FORMAT ( [Date], "yyyy" ) & " Q" & QUARTER ( [Date] ),
    "Fiscal Year", YEAR ( [Date] ) + IF ( MONTH ( [Date] ) >= 7, 1, 0 ),
    "In Budget Window", [Date] >= DATE ( {by1}, {bm1}, 1 ) && [Date] <= DATE ( {bend.year}, {bend.month}, {bend.day} )
)"""},
    csv_table("Scenario", "dim_scenario.csv", [
        key("Scenario Key", "scenario_key", "Surrogate key of the scenario."),
        col("Scenario", "string", "scenario", False, None, TEXT, desc="Actual or Budget. The source also lists Forecast, which has no rows.")],
        role="Dimension", grain="One row per scenario that has fact rows (Actual, Budget).",
        desc="Actual or Budget. Every measure chooses one of them."),
    csv_table("Department", "dim_department.csv", [
        key("Department Key", "department_key", "Surrogate key of the department (the source key, already 1 to 7)."),
        col("Department", "string", "department", False, None, TEXT, desc="Department group that books the cost, for example Sales and Marketing.")],
        role="Dimension", grain="One row per department group with fact rows.",
        desc="The department that books the amount. Flat: the source gives every department the same single parent, so there is no hierarchy to normalize."),
    csv_table("Account", "dim_account.csv", [
        key("Account Key", "account_key", "Surrogate key of the account, numbered in chart-of-accounts order. Sorts the Account column."),
        col("Account Code", "string", "account_code", False, None, TEXT, desc="Account number from the chart of accounts, for example 4110."),
        col("Account", "string", "account", False, None, TEXT, sort_by="Account Key", desc="Profit-and-loss account (a leaf of the chart of accounts), in statement order."),
        *level("Account Group", "account_group",
               "Cost or income group, for example Labor Expenses. Where the chart of accounts has no level between section and account, the group repeats the account name."),
        *level("Section", "section", "Profit-and-loss section: Net Sales, Cost of Sales, Operating Expenses, Other Income and Expense or Taxes."),
        col("Account Type", "string", "account_type", True, None, TEXT, desc="Revenue or Expenditures, as the source labels the account. Not used by a visual."),
        col("Operator", "string", "operator", True, None, TEXT, desc="Plus or minus sign the source gives the account against its parent."),
        col("Sign", "int64", "sign", True, "0", INT, desc="Sign of the account in net income, the product of the operators up to Net Income (1 or -1)."),
        col("Budgeted", "string", "budgeted", False, None, TEXT, desc="Yes when the budget has a line for this account.")],
        role="Dimension", grain="One row per profit-and-loss account (a leaf of the chart of accounts).",
        desc="Profit-and-loss accounts, the lowest level of the chart of accounts. Each carries its account group and its section."),
    csv_table("Organization", "dim_organization.csv", [
        key("Organization Key", "organization_key", "Surrogate key of the organization (division, country or operation that books the amount)."),
        col("Organization", "string", "organization", False, None, TEXT, desc="Division or country that books the amount, for example Northeast Division or France."),
        col("Organization Group", "string", "organization_group", False, None, TEXT,
            desc="Operation the organization sits under, for example USA Operations. Canadian Division, France, Germany and Australia sit directly under their region and repeat their own name."),
        col("Region", "string", "region", False, None, TEXT, desc="North America, Europe or Pacific."),
        col("Currency Code", "string", "currency_code", False, None, TEXT, desc="Three-letter ISO code, for example USD."),
        col("Currency", "string", "currency", False, None, TEXT,
            desc="Currency the organization is set up in. The source does not say whether the fact amounts are already converted, so the report shows them as stored."),
        col("Budgeted", "string", "budgeted", False, None, TEXT, desc="Yes when the budget has lines for this division.")],
        role="Dimension", grain="One row per organization with fact rows (nine).",
        desc="Divisions and countries that book the amounts. Each carries its organization group, region and currency."),
    csv_table("Statement Line", "dim_statement_line.csv", [
        col("Line Order", "int64", "line_order", True, "0", INT, desc="Position of the line in the statement. Sorts the Line column."),
        col("Line", "string", "line", False, None, TEXT, sort_by="Line Order",
            desc="Row of the profit-and-loss statement, from Net Sales to Net Income. The measure Line Amt reads the row and returns its amount."),
        col("Line Kind", "string", "line_kind", True, None, TEXT, desc="Line, subtotal or total.")],
        role="Disconnected axis", grain="One row per line of the statement (eight).",
        desc="Disconnected on purpose: it only supplies the eight rows of the statement table. Gross Margin, Operating Profit and Net Income are subtotals of several sections, so they cannot be filtered through a relationship; the measures Line Amt, Line Actual and Line Budget choose the amount for each row."),
    {"name": "_Measures", "kind": "m", "role": "Measures", "grain": "No rows: holds the measures only.",
     "desc": "All measures of the model, in display folders. No data.",
     "columns": [col("Column1", "string", "Column1", True, desc="Placeholder column that lets the table exist. Hidden.")],
     "m": "let\n    Source = #table ( type table [Column1 = text], {} )\nin\n    Source", "measures": MEASURES},
]
REL = [("Profit and Loss", "Month", "Date", "Date"), ("Profit and Loss", "Account Key", "Account", "Account Key"),
       ("Profit and Loss", "Organization Key", "Organization", "Organization Key"),
       ("Profit and Loss", "Department Key", "Department", "Department Key"), ("Profit and Loss", "Scenario Key", "Scenario", "Scenario Key")]
roles = {t["name"]: t["role"] for t in TABLES if "role" in t}
assert all(roles[f] == "Fact" and roles[t] == "Dimension" for f, _, t, _ in REL), "star schema: every relationship goes from a fact to a dimension"
write_model = L.write_model

# the 03-measures.dax documentation file comes from the same list
dax = ["// Every measure of the model. Written by build_pbip.py from powerbi/measures.py; edit that file, not this one.", ""]
folder = None
for m in MEASURES:
    if m["folder"] != folder:
        folder = m["folder"]
        dax += [f"// ===== Display folder: {folder}", ""]
    dax += [f"// {m['desc']}" + (f" Format: {m['fmt']}" if m.get("fmt") else ""), f"{m['name']} =", m["expr"], ""]
write(HERE / "03-measures.dax", "\n".join(dax))

# ================================================================== theme
subprocess.run([sys.executable, str(HERE / "make_theme.py"),
                str(HERE / "brand" / "brand.json"), str(HERE / "theme.json"), "--name", "FinanceTheme"], check=True)

tj = HERE / "theme.json"  # the callout (KPI value) is 22 pt so it fits above the reference line
theme = json.loads(tj.read_text(encoding="utf-8"))
theme["textClasses"]["callout"]["fontSize"] = 22
tj.write_text(json.dumps(theme, indent=2), encoding="utf-8")

# ================================================================== page layout (1280 x 720)
X0, CW, G = 216, 1048, 16
KY, KH = 88, 112
Y1, H1, Y2, H2 = 212, 232, 460, 250
NAV = [("Home", "pg00Home", "home"), ("Profit & loss", "pg01Profit", "chart-column"), ("Budget", "pg02Budget", "target"),
       ("Departments", "pg03Departments", "building-2"), ("Trend", "pg04Trend", "trending-up")]


def kpi_rects(n):
    w = (CW - (n - 1) * G) // n
    return [(X0 + i * (w + G), KY, w, KH) for i in range(n)]


def two_rows(first, second):
    out, x = [], X0
    for w in first:
        out.append((x, Y1, w, H1))
        x += w + G
    x = X0
    for w in second:
        out.append((x, Y2, w, H2))
        x += w + G
    return out


def at(rect, z):
    """x, y, w, h, z of a visual placed inside its drawn card with a 10 px inset."""
    return rect[0] + 10, rect[1] + 6, rect[2] - 20, rect[3] - 12, z


def frame(pid, title, sub, slicers):
    vis = [textbox(st, "brandName", "Finance report", 66, 12, 130, 34, 400, "10pt", True, "#FFFFFF"),
           textbox(st, "brandSub", "Profit and loss", 66, 40, 130, 34, 401, "8pt", False, "#9FB3C2"),
           textbox(st, "footnote1", "Amounts as stored.", 14, 640, 172, 34, 402, "8pt", False, "#9FB3C2"),
           textbox(st, "footnote2", "Costs are negative.", 14, 676, 172, 34, 403, "8pt", False, "#9FB3C2")]
    for i, (label, target, _) in enumerate(NAV):
        vis.append(nav_button(st, f"nav{i}{label.split()[0]}"[:50], target, 20, 110 + 46 * i, 160, 38, 450 + i, f"Open {label}", label,
                              active=target == pid))
    placed, x = [], X0 + CW
    for sp in reversed(slicers):
        x -= sp["w"]
        placed.append((sp, x))
        x -= 8
    text_w = min(560, placed[-1][1] - X0 - 12)
    vis += [textbox(st, "headerTitle", title, X0, 8, text_w, 42, 500, "15pt", True, st.navy),
            textbox(st, "headerSubtitle", sub, X0, 48, text_w, 28, 501, "9pt", False, st.muted)]
    for j, (sp, xx) in enumerate(reversed(placed)):
        vis.append(slicer(st, sp["name"], sp["entity"], sp["prop"], sp["header"], xx, 10, sp["w"], 600 + j,
                          single=sp.get("single", False), pick=sp.get("pick"), sync=sp.get("sync")))
    return vis


def kpis(specs):
    """specs: (value measure, title, reference measure, reference title, change base, units). Returns visuals and the card rectangles."""
    vis, rects = [], kpi_rects(len(specs))
    for i, ((m, title, ref, ref_title, base, units), (x, y, w, h)) in enumerate(zip(specs, rects)):
        vis.append(kpi_card(st, f"kpi{i}{m.split()[0]}"[:50], m, title, ref, ref_title, base, x + 10, y + 6, w - 20 - 40, h - 12, 1000 + i, units, 1))
    return vis, rects


def ref_line(visual, measure_name, label):
    """Analytics pane line on the second axis of a combo chart; its value is a ratio measure."""
    visual["visual"]["objects"]["y2AxisReferenceLine"] = [{"properties": {
        "show": L.lit("true"), "value": {"expr": L.measure(measure_name)}, "lineColor": L.colour("#0E1630"), "style": L.s("dashed"),
        "transparency": L.lit("30D"), "displayName": L.s(label), "dataLabelShow": L.lit("true"), "dataLabelText": L.s("Name"),
        "dataLabelHorizontalPosition": L.s("Right")}, "selector": {"id": "1"}}]
    return visual


def combo(visual, line_measure):
    """Columns (amounts) with a line (rate) on a second axis."""
    visual["visual"]["visualType"] = "lineClusteredColumnComboChart"
    visual["visual"]["query"]["queryState"]["Y2"] = {"projections": [L.proj(L.measure(line_measure))]}
    visual["visual"]["objects"]["legend"] = [{"properties": {"show": L.lit("true"), "position": L.s("Top")}}]
    visual["visual"]["objects"].pop("dataPoint", None)  # the legend must show the theme colour of the columns
    return visual


def donut(visual):
    visual["visual"]["visualType"] = "donutChart"
    visual["visual"]["objects"] = {"legend": [{"properties": {"show": L.lit("false")}}],
                                   "labels": [{"properties": {"show": L.lit("true"), "labelStyle": L.s("Category, percent of total")}}]}
    return visual


def treemap(visual):
    visual["visual"]["visualType"] = "treemap"
    state = visual["visual"]["query"]["queryState"]
    state["Group"], state["Values"] = state.pop("Category"), state.pop("Y")
    visual["visual"]["objects"] = {"legend": [{"properties": {"show": L.lit("false")}}],
                                   "categoryLabels": [{"properties": {"show": L.lit("true")}}], "labels": [{"properties": {"show": L.lit("true")}}]}
    return visual


YEAR_PICK = in_filter("Date", "Year", [f"{DEFAULT_YEAR}L"])
SL_YEAR = dict(name="slicerYear", entity="Date", prop="Year", header="Year", w=130, single=True, pick=YEAR_PICK, sync="Year")
SL_REGION = dict(name="slicerRegion", entity="Organization", prop="Region", header="Region", w=170, sync="Region")
SL_DEPT = dict(name="slicerDepartment", entity="Department", prop="Department", header="Department", w=200, sync="Department")
MU = "1000000D"
PAGES = []  # (id, display name, visuals, card rectangles, kpi icons, cover?)

# ---- Profit and loss
k, kr = kpis([("Net Sales", "Net sales", "Net Sales PY", "Prior year", "Net Sales vs prior year", MU),
              ("Gross Margin %", "Gross margin", "Gross Margin % PY", "Prior year", "Gross Margin % vs prior year", None),
              ("Operating Profit", "Operating profit", "Operating Profit PY", "Prior year", "Operating Profit vs prior year", MU),
              ("Net Income", "Net income", "Net Income PY", "Prior year", "Net Income vs prior year", MU)])
r = two_rows([600, 432], [516, 516])
vis = frame("pg01Profit", "Profit and loss", "Net sales to net income, against last year",
            [SL_YEAR, SL_REGION, SL_DEPT]) + k + [
    matrix(st, "mxStatement", *at(r[0], 2000), "How did each line move against last year?", [column("Statement Line", "Line")],
           [("Line Actual", "Actual"), ("Line PY", "Prior year"), ("Line vs PY %", "Change")]),
    ref_line(combo(chart(st, "colMonthly", "clusteredColumnChart", *at(r[1], 2001),
                         "Net sales, operating profit and operating margin by month", column("Date", "Month"), ["Net Sales", "Operating Profit"],
                         sort_by=column("Date", "Month Number"), descending=False, legend=True, colours=[brand["accent"], brand["dark"]]),
                   "Operating Margin %"), "Operating Margin %", "Overall margin"),
    chart(st, "barOpex", "barChart", *at(r[2], 2002), "What drives operating expenses?",  # a bar: a group can be negative under slicers
          column("Account", "Account Group"), ["Operating Expenses Cost"], labels=L.data_labels(True, "1000000D", 1),
          filters=[top_n("fTop7Groups", "Account", "Account Group", 7, "Operating Expenses Cost")]),
    donut(chart(st, "barRegion", "barChart", *at(r[3], 2003), "Which regions sell the most?", column("Organization", "Region"), ["Net Sales"]))]
PAGES.append(("pg01Profit", "Profit & loss", vis, kr + r, ["trending-up", "percent", "gauge", "piggy-bank"]))

# ---- Budget against actual
bw = checks["budget_window"]
sub_budget = f"Actual in budget scope: {mon(bw['first'])} to {mon(bw['last'])}, {len(bw['organizations'])} divisions, {bw['accounts']} accounts"
k, kr = kpis([("Net Sales (Budget Scope)", "Net sales", "Net Sales Budget", "Budget", "Net Sales (Budget Scope) vs budget", MU),
              ("Cost of Sales (Budget Scope)", "Cost of sales", "Cost of Sales Budget", "Budget", "Cost of Sales (Budget Scope) vs budget", MU),
              ("Operating Expenses (Budget Scope)", "Operating expenses", "Operating Expenses Budget", "Budget", "Operating Expenses (Budget Scope) vs budget", MU),
              ("Operating Profit (Budget Scope)", "Operating profit", "Operating Profit Budget", "Budget", "Operating Profit (Budget Scope) vs budget", MU)])
r = two_rows([600, 432], [516, 516])


vis = frame("pg02Budget", "Budget against actual", sub_budget, [SL_REGION, SL_DEPT]) + k + [
    matrix(st, "mxBudget", *at(r[0], 2000), "Where does actual differ from budget?", [column("Statement Line", "Line")],
           [("Line Actual (Budget Scope)", "Actual"), ("Line Budget", "Budget"), ("Line Variance", "Variance"), ("Line Variance %", "Variance %")]),
    chart(st, "barGroupVariance", "barChart", *at(r[1], 2001), "Which account groups are furthest from budget?",
          column("Account", "Account Group"), ["Variance to Budget"], descending=False, labels=L.data_labels(True, "1000D", 0),
          filters=[top_n("fWorst7Groups", "Account", "Account Group", 7, "Variance to Budget", direction=1)]),
    chart(st, "barDivisionVariance", "barChart", *at(r[2], 2002), "Which divisions are furthest from budget?",
          column("Organization", "Organization"), ["Variance to Budget"], descending=False, labels=L.data_labels(True, "1000D", 0)),
    chart(st, "colMonthVariance", "clusteredColumnChart", *at(r[3], 2003), "How did the variance move month by month?",
          column("Date", "Year Month"), ["Variance to Budget"], sort_by=column("Date", "Year Month Number"), descending=False,
          labels=L.data_labels(True, "1000D", 0))]
PAGES.append(("pg02Budget", "Budget", vis, kr + r, ["trending-up", "receipt", "wallet", "gauge"]))

# ---- Departments
k, kr = kpis([("Operating Expenses", "Operating expenses", "Operating Expenses PY", "Prior year", "Operating Expenses vs prior year", MU),
              ("Labor Expenses", "Labor expenses", "Labor Expenses PY", "Prior year", "Labor Expenses vs prior year", MU),
              ("Opex % of Net Sales", "Opex % of sales", "Opex % of Net Sales PY", "Prior year", "Opex % of Net Sales vs prior year", None),
              ("Net Sales", "Net sales", "Net Sales PY", "Prior year", "Net Sales vs prior year", MU)])
r = two_rows([516, 516], [516, 516])
vis = frame("pg03Departments", "Costs by department", "Operating expenses by department, group and division",
            [SL_YEAR, SL_REGION]) + k + [
    ref_line(combo(chart(st, "barDepartment", "barChart", *at(r[0], 2000), "Which departments cost the most?", column("Department", "Department"),
                         ["Operating Expenses Cost"], labels=L.data_labels(True)), "Operating Expenses Cost vs PY %"), "Operating Expenses Cost vs PY %", "All departments"),
    matrix(st, "tbDepartment", *at(r[1], 2001), "How did each department move against last year?", [column("Department", "Department")],
           [("Operating Expenses Cost", "Cost"), ("Operating Expenses Cost PY", "Prior year"), ("Operating Expenses Cost vs PY %", "Change")],
           vtype="tableEx"),
    treemap(chart(st, "barGroup", "barChart", *at(r[2], 2002), "Which cost groups are largest?", column("Account", "Account Group"),
                  ["Operating Expenses Cost"], filters=[top_n("fTop7Groups", "Account", "Account Group", 7, "Operating Expenses Cost")])),
    chart(st, "barDivision", "barChart", *at(r[3], 2003), "Which divisions spend the most?", column("Organization", "Organization"),
          ["Operating Expenses Cost"], labels=L.data_labels(True, "1000000D", 1),
          filters=[top_n("fTop7Divisions", "Organization", "Organization", 7, "Operating Expenses Cost")])]
PAGES.append(("pg03Departments", "Departments", vis, kr + r, ["wallet", "users", "percent", "trending-up"]))

# ---- Trend
k, kr = kpis([("Net Sales L12M", "Net sales, 12 months", "Net Sales Prior L12M", "Prior 12 months", "Net Sales L12M vs prior 12 months", MU),
              ("Operating Profit L12M", "Op. profit, 12 months", "Operating Profit Prior L12M", "Prior 12 months", "Operating Profit L12M vs prior 12 months", MU),
              ("Net Income L12M", "Net income, 12 months", "Net Income Prior L12M", "Prior 12 months", "Net Income L12M vs prior 12 months", MU),
              ("Operating Margin % L12M", "Op. margin, 12 months", "Operating Margin % Prior L12M", "Prior 12 months", "Operating Margin % L12M vs prior 12 months", None)])
r = [(X0, Y1, CW, H1), (X0, Y2, 516, H2), (X0 + 516 + G, Y2, 516, H2)]
vis = frame("pg04Trend", "Trend against last year", "Net sales by month, the other two by quarter, each against a year earlier",
            [SL_REGION, SL_DEPT]) + k + [
    chart(st, "lnNetSales", "lineChart", *at(r[0], 2000), "Are net sales growing against last year?", column("Date", "Year Month"),
          ["Net Sales", "Net Sales PY"], dashed=["Net Sales PY"], legend=True, colours=[brand["accent"], brand["neutral"]],
          sort_by=column("Date", "Year Month Number")),
    chart(st, "lnOperatingProfit", "lineChart", *at(r[1], 2001), "Is operating profit holding up?", column("Date", "Year Quarter"),
          ["Operating Profit", "Operating Profit PY"], dashed=["Operating Profit PY"], legend=True,
          colours=[brand["accent"], brand["neutral"]], sort_by=column("Date", "Year Quarter Number")),
    chart(st, "lnNetIncome", "clusteredColumnChart", *at(r[2], 2002), "What is left after other items and taxes?", column("Date", "Year Quarter"),
          ["Net Income", "Net Income PY"], legend=True, colours=[brand["accent"], brand["neutral"]],
          sort_by=column("Date", "Year Quarter Number"), descending=False)]
PAGES.append(("pg04Trend", "Trend", vis, kr + r, ["calendar-days", "gauge", "piggy-bank", "percent"]))


# ================================================================== drawn backgrounds (Pillow, see pil_render.py)
def draw_page(pid, rects, kpi_icons, out):
    c = R.Canvas(st.page, HERE / "icons")
    c.gradient(0, 0, 200, 720, st.dark, "#0A1020")
    c.rect(20, 18, 40, 40, st.accent, 12)
    c.icon("wallet", 28, 26, 24, "#FFFFFF")
    c.rect(20, 80, 160, 1, "#2A3556")
    idx = [t for _, t, _ in NAV].index(pid)
    c.rect(14, 110 + 46 * idx, 172, 38, st.accent, 10)
    for i, (_, nid, ic) in enumerate(NAV):
        c.icon(ic, 34, 110 + 46 * i + 9, 20, "#FFFFFF" if nid == pid else "#9FB3C2")
    for x, y, w, h in rects:
        c.card(x, y, w, h)
    c.cards_done(st.navy, cards=rects)
    for (x, y, w, h), ic in zip(rects[:len(kpi_icons)], kpi_icons):
        c.rect(x + w - 52, y + 14, 38, 38, st.soft, 11)
        c.icon(ic, x + w - 52 + 9, y + 14 + 9, 20, st.accent)
        c.rect(x + 18, y, 30, 3, st.accent, 1)
    return c.save(out)


# ================================================================== cover: dark page, how to read, four numbered cards
HOW = ["Costs are negative, so subtotals are plain sums.", "Slicers at the top right filter every page.",
       "Budget compares only the months it covers."]
CARDS = [(620, 170), (924, 170), (620, 376), (924, 376)]
CARD_W, CARD_H = 288, 190
COVER = [("Profit & loss", "Net sales to net income,", "against last year", "chart-column"),
         ("Budget", "Actual against budget,", "like for like", "target"),
         ("Departments", "Operating expenses by", "department and division", "building-2"),
         ("Trend", "Month by month against", "the same month last year", "trending-up")]


def draw_home(out):
    c = R.Canvas(st.dark, HERE / "icons")
    c.gradient(0, 0, 1280, 720, st.dark, "#080D1C")
    c.circle(1180, 60, 230, st.accent, 0.10)
    c.circle(1262, 150, 120, st.accent, 0.12)
    c.circle(40, 710, 180, st.accent, 0.07)
    c.rect(72, 64, 48, 48, st.accent, 14)
    c.icon("wallet", 83, 75, 26, "#FFFFFF")
    c.text(134, 86, "Finance report", 14, "#FFFFFF", "bold")
    c.text(134, 106, "Management accounts", 12, "#9FB3C2")
    c.text(72, 214, "Profit and loss", 54, "#FFFFFF", "bold")
    c.text(72, 276, "against budget", 54, "#FFFFFF", "bold")
    c.rect(72, 304, 72, 4, st.accent, 2)
    c.text(72, 346, "Net sales, margins and costs in one place,", 15, "#C9D6E2")
    c.text(72, 370, "against last year and against budget.", 15, "#C9D6E2")
    c.rect(72, 418, 470, 176, "#141D3B", 16, "#26335C")
    c.text(96, 452, "HOW TO READ", 12, "#8DB0FF", "bold", spacing=2)
    for i, line in enumerate(HOW):
        c.icon("check-circle", 96, 470 + i * 38, 20, st.accent)
        c.text(128, 486 + i * 38, line, 13, "#DCE6EC")
    for i, ((x, y), (name, l1, l2, ic)) in enumerate(zip(CARDS, COVER), 1):
        c.rect(x, y, CARD_W, CARD_H, "#141D3B", 18, "#26335C")
        c.rect(x + 24, y + 24, 48, 48, st.accent, 14)
        c.icon(ic, x + 36, y + 36, 24, "#FFFFFF")
        c.text(x + CARD_W - 56, y + 52, f"0{i}", 16, "#4A5C8F", "bold")
        c.text(x + 24, y + 116, name, 20, "#FFFFFF", "bold")
        c.text(x + 24, y + 142, l1, 13, "#9FB3C2")
        c.text(x + 24, y + 162, l2, 13, "#9FB3C2")
        c.icon("arrow-right", x + CARD_W - 46, y + CARD_H - 46, 22, st.accent)
    return c.save(out)


# ================================================================== write everything
for d in (REP / "definition",):
    if d.is_dir():
        shutil.rmtree(d)
write(HERE / f"{NAME}.pbip", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
                              "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
CULTURE = SEM / "definition" / "cultures" / "en-US.tmdl"  # written by Power BI Desktop (suggested terms of measures); keep it
culture = CULTURE.read_text(encoding="utf-8") if CULTURE.exists() else None
L.write_model(SEM, NAME, TABLES, REL, OUTPUT)
if culture:
    write(CULTURE, culture)
    with open(SEM / "definition" / "model.tmdl", "a", encoding="utf-8") as f:
        f.write("ref cultureInfo en-US\n")
write(REP / ".platform", {"$schema": L.PLATFORM, "metadata": {"type": "Report", "displayName": NAME},
                          "config": {"version": "2.0", "logicalId": guid("report/" + NAME)}})
write(REP / "definition.pbir", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
                                "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
DEF, RES = REP / "definition", REP / "StaticResources" / "RegisteredResources"
RES.mkdir(parents=True, exist_ok=True)
write(DEF / "version.json", {"$schema": f"{L.S}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
backgrounds = {}
if not NO_BACKGROUNDS:
    draw_home(RES / "bg_pg00Home.png")
    backgrounds["pg00Home"] = "bg_pg00Home.png"
    for pid, _, _, rects, icons in PAGES:
        draw_page(pid, rects, icons, RES / f"bg_{pid}.png")
        backgrounds[pid] = f"bg_{pid}.png"
else:
    for f in RES.glob("bg_*.png"):
        backgrounds[f.stem[3:]] = f.name
base_src = Path("C:/Users/DELL/GitHub/sales-performance-dashboard/powerbi/sales-performance.Report/StaticResources/SharedResources/BaseThemes") / f"{BASE_THEME}.json"
base_copy = REP / f"StaticResources/SharedResources/BaseThemes/{BASE_THEME}.json"
base_copy.parent.mkdir(parents=True, exist_ok=True)
if not base_copy.exists():  # first build on a machine: take the base theme from another Power BI report
    shutil.copy(base_src, base_copy)
shutil.copy(HERE / "theme.json", RES / CUSTOM_THEME)
items = [{"name": CUSTOM_THEME, "path": CUSTOM_THEME, "type": "CustomTheme"}] + [
    {"name": n, "path": n, "type": "Image"} for n in sorted(backgrounds.values())]
write(DEF / "report.json", {
    "$schema": f"{L.S}/report/1.3.0/schema.json",
    "themeCollection": {"baseTheme": {"name": BASE_THEME, "reportVersionAtImport": "5.68", "type": "SharedResources"},
                        "customTheme": {"name": CUSTOM_THEME, "reportVersionAtImport": "5.68", "type": "RegisteredResources"}},
    "layoutOptimization": "None",
    "resourcePackages": [{"name": "SharedResources", "type": "SharedResources",
                          "items": [{"name": BASE_THEME, "path": f"BaseThemes/{BASE_THEME}.json", "type": "BaseTheme"}]},
                         {"name": "RegisteredResources", "type": "RegisteredResources", "items": items}],
    "settings": {"useStylableVisualContainerHeader": True, "defaultFilterActionIsDataFilter": True,
                 "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True, "useEnhancedTooltips": True}})

# the cover: one transparent navigation button over each drawn tile
cover = [nav_button(st, f"card{i}{label.split()[0]}"[:50], target, x, y, CARD_W, CARD_H, 100 + i, f"Open {label}")
         for i, ((label, target, _), (x, y)) in enumerate(zip(NAV[1:], CARDS))]
ALL = [("pg00Home", "Home", cover)] + [(pid, name, v) for pid, name, v, _, _ in PAGES]
write(DEF / "pages/pages.json", {"$schema": f"{L.S}/pagesMetadata/1.0.0/schema.json", "pageOrder": [p[0] for p in ALL], "activePageName": "pg00Home"})
count = 0
for pid, name, visuals in ALL:
    page = {"$schema": f"{L.S}/page/2.0.0/schema.json", "name": pid, "displayName": name, "displayOption": "FitToPage", "width": 1280, "height": 720}
    if pid in backgrounds:
        page["objects"] = L.page_background(backgrounds[pid], st.dark if pid == "pg00Home" else "#E9EDF1")
    write(DEF / f"pages/{pid}/page.json", page)
    for v in visuals:
        write(DEF / f"pages/{pid}/visuals/{v['name']}/visual.json", v)
        count += 1
write(HERE / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")

# ================================================================== build-pack documents, from the same specs
pq = ["# 1. Power Query", "", "Written by `build_pbip.py` from the table specs. Power BI reads the clean CSV files in `output/`; Power Query only connects, types",
      "and renames. All logic (period mapping, signs, hierarchy columns) is done in `analysis/prepare.py`. The parameter `OutputFolder` holds the full",
      "path of the `output\\` folder, with a closing backslash.", ""]
for t in TABLES:
    if t["kind"] == "m" and t["name"] != "_Measures":
        pq += [f"## {t['name']}", "", "```m", t["m"], "```", ""]
write(HERE / "01-power-query.md", "\n".join(pq))
ROWS = {**checks["tables"], "Date": (date.fromisoformat(hi) - date.fromisoformat(lo)).days + 1}
bs, stat = checks["other_processes_in_source"]["balance_sheet"], checks["other_processes_in_source"]["statistical"]
N_SL_MEASURES = sum("'Statement Line'" in m["expr"] for m in MEASURES)
N_SL_VISUALS = sum('"Statement Line"' in json.dumps(v) for _, _, vis in ALL for v in vis)
DIAGRAM = HERE.parent / "docs" / "star-schema.drawio.svg"
write_diagram(TABLES, REL, ROWS, DIAGRAM)
write_layout(TABLES, SEM / "diagramLayout.json")
md = ["# 2. Model", "",
      "**Process and grain (M1).** One row of `Profit and Loss` is the signed amount booked in one reporting month, for one organization, one department, "
      "one scenario (Actual or Budget) and one profit-and-loss account. Balance-sheet and statistical accounts are left out (see the second-fact check below).", "",
      f"![Star schema: Profit and Loss in the middle, {len(TABLES) - 3} dimension tables around it, {len(REL)} relationships](../docs/star-schema.drawio.svg)", "",
      "The diagram is `docs/star-schema.drawio.svg` (editable in app.diagrams.net). `diagramLayout.json` opens Model view in the same arrangement.", "",
      "## Tables and grain", "", "| Table | Kind | Grain | Rows |", "|---|---|---|---|"]
md += [f"| `{t['name']}` | {t['role']} | {t['grain']} | {ROWS[t['name']]:,} |" if t["name"] in ROWS else f"| `{t['name']}` | {t['role']} | {t['grain']} | |"
       for t in TABLES]
md += ["", f"{len(TABLES) - 1} data tables and `_Measures` ({len(MEASURES)} measures, display folders: Building blocks, Actual, Prior year, Budget, Last 12 months, KPI deltas).",
       "", "## Relationships", "",
       "All one to many, single direction, from the one side (dimension) to the many side. No bridge, no bidirectional filter.", "",
       "| From (many) | To (one) | Cardinality | Direction | Active |", "|---|---|---|---|---|"]
md += [f"| `{a}`[{b}] | `{c_}`[{d}] | many to one | single, one to many | yes |" for a, b, c_, d in REL]
md += ["", "`Statement Line` has no relationship on purpose (see below).", "",
       "## Hierarchies (M4)", "",
       "The source holds each hierarchy as a parent-child table. Its levels are columns of one dimension, so every level is one relationship from the fact (star schema):", "",
       f"- **Section > Account Group > Account**, columns of `Account`. The chart of accounts has {checks['source_account_rows']} rows; the {ROWS['Account']} profit-and-loss leaves are the rows of `Account`. "
       "Where the chart has no level between section and account, the group repeats the account name (for example Commissions), so the Account Group treemap is complete.",
       "- **Region > Organization Group > Organization**, columns of `Organization`. The source gives every organization a parent. `Organization Group` is the operation a division sits under "
       "(USA Operations holds the five US divisions; Canadian Division, France, Germany and Australia sit directly under their region and repeat their own name).",
       "- **Department** is flat: the source gives all seven departments the same single parent (Corporate, itself a department with rows), so there is no level to add.", "",
       "## Currency (M7)", "",
       "`DimOrganization` carries a currency key. `Currency Code` and `Currency` are columns of `Organization`; the codes come from `DimCurrency.csv` of the same AdventureWorks sample, "
       "because the organization file only has the key (`config/project.json`, `currencies`). The source does not say whether the "
       "fact amounts are already converted, so no measure converts anything and amounts stay as stored.", "",
       "## Disconnected axis (M10)", "",
       "`Statement Line` has eight rows: Net Sales, Cost of Sales, Gross Margin, Operating Expenses, Operating Profit, Other Income and Expense, Taxes, Net Income. "
       "Three of them (Gross Margin, Operating Profit, Net Income) are subtotals of several sections, so they cannot be reached through a relationship to `Account`. "
       "The statement tables use `Statement Line`[Line] as rows, and the measures `Line Amt`, `Line Actual` and `Line Budget` pick the amount with SELECTEDVALUE. "
       f"It is used by {N_SL_VISUALS} visuals and {N_SL_MEASURES} measures, so it is kept.", "",
       "## Second fact table: what I checked (M2)", "",
       f"Actual and Budget stay in one fact with `Scenario`: they share the grain, so two facts would only duplicate every dimension. The source file also holds "
       f"{bs['rows']:,} balance-sheet rows and {stat['rows']:,} statistical rows ({checks['source_rows']:,} in total, {checks['row_accounting']['profit_and_loss']:,} profit and loss).",
       f"- Balance sheet: {bs['rows']:,} rows, {', '.join(bs['scenarios'])} only, {bs['posting_dates']} posting dates, {bs['accounts']} accounts, {bs['departments']} departments; "
       f"assets equal liabilities and equity on all but {bs['dates_where_assets_differ_from_liabilities_and_equity']} dates. This is a real second process (month-end position, "
       "a periodic snapshot), not a different cut of the profit and loss.",
       f"- Statistical accounts: {stat['rows']:,} rows, {stat['accounts']} accounts (headcount, units, unit price, square footage), {', '.join(stat['scenarios'])} only. Different units, not money.",
       "- Decision: not added. The report is a profit-and-loss pack. A balance-sheet fact would need its own account hierarchy (assets, liabilities, equity), semi-additive "
       "measures and a page, and no visual or measure of this report would use it, so rule M10 would fail. If the pack grows a balance-sheet page, it is the second fact: "
       "`Date`, `Organization` (with group, region and currency) and `Department` are already shared dimensions.", "",
       "## Keys (M8)", "",
       "Every dimension key is a surrogate integer numbered in presentation order, so the key also sorts its column. Department and Scenario keys are the source keys, "
       "which are already 1 to n. The source account number is kept as `Account Code`. No fact row has a missing key (`prepare.py` stops if one does), so no Unknown "
       "member (key -1) was added: it would only put an empty entry in every slicer.", "",
       "## Signs", "",
       "The source gives every account a parent and an operator (+ or -). The sign of an account in net income is the product of the operators from the account up to "
       "Net Income. `prepare.py` stores it as `Signed Amount` and proves it a second way by rolling the accounts up level by level. Income counts plus and costs minus, "
       "so every subtotal is a plain sum. Gross Margin, Operating Profit and Net Income are measures over the five sections.", "",
       "## Trade-off", "",
       "Every attribute is one hop from the fact: group and section repeat on the account rows; organization group, region and currency on the organization rows. "
       "No speed claim is made: nothing was timed (`analysis/baseline.py` proves the numbers are unchanged, not that the model is faster or slower).", "",
       "## Tables", ""]
for t in TABLES:
    md += [f"### {t['name']}", "", t["desc"], "", "| Column | Type | Hidden | Description |", "|---|---|---|---|"]
    md += [f"| {c_['name']} | {c_['dtype']} | {'yes' if c_.get('hidden') else ''} | {c_.get('desc', '')} |" for c_ in t["columns"]]
    md += [""]
write(HERE / "02-model.md", "\n".join(md))
pg = ["# 4. Pages", "", "Written by `build_pbip.py`. Each page is 1280 x 720 with a drawn background (sidebar, cards, KPI icon tiles); visuals sit on the cards.", ""]
for pid, name, visuals in ALL:
    pg += [f"## {name} (`{pid}`)", "", "| Visual | Type | Fields |", "|---|---|---|"]
    for v in visuals:
        vv = v["visual"]
        fields = []
        for role in vv.get("query", {}).get("queryState", {}).values():
            fields += [p["nativeQueryRef"] for p in role["projections"]]
        pg.append(f"| {v['name']} | {vv['visualType']} | {', '.join(fields)} |")
    pg.append("")
write(HERE / "04-pages.md", "\n".join(pg))
print(f"written {NAME}.pbip: {len(ALL)} pages, {count} visuals, {len(MEASURES)} measures, {len(TABLES)} tables, {len(REL)} relationships, "
      f"{len(backgrounds)} of {len(ALL)} backgrounds")
