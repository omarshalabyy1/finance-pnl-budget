"""Every measure of the model, as data. build_pbip.py writes them to TMDL and to powerbi/03-measures.dax."""
GOOD, BAD, MUTED = "#2E9E6B", "#C2410C", "#5B6B7A"
GOOD_BG, BAD_BG, NEUTRAL_BG = "#E6F4EC", "#FBEAE2", "#EEF1F4"
SECTIONS = ["Net Sales", "Cost of Sales", "Operating Expenses", "Other Income and Expense", "Taxes"]
BUDGET_SCOPE = ("Scenario[Scenario] = \"Actual\", Account[Budgeted] = \"Yes\", Organization[Budgeted] = \"Yes\", "
                "'Date'[In Budget Window] = TRUE ()")
M = []


def add(folder, name, expr, fmt, desc):
    M.append({"folder": folder, "name": name, "expr": expr, "fmt": fmt, "desc": desc})


# ------------------------------------------------------------------ building blocks (scenario not yet chosen)
F = "Building blocks"
add(F, "Amount", "SUM ( 'Profit and Loss'[Signed Amount] )", "#,0",
    "Signed amount: income counts plus and costs minus, so every subtotal adds up. Scenario is not chosen here.")
for sec in SECTIONS:
    add(F, f"{sec} Amt", f'CALCULATE ( [Amount], Account[Section] = "{sec}" )', "#,0", f"Signed amount of the {sec} section, any scenario.")
add(F, "Gross Margin Amt", "[Net Sales Amt] + [Cost of Sales Amt]", "#,0", "Net sales plus cost of sales (cost is negative).")
add(F, "Operating Profit Amt", "[Gross Margin Amt] + [Operating Expenses Amt]", "#,0", "Gross margin plus operating expenses (negative).")
add(F, "Net Income Amt", "[Operating Profit Amt] + [Other Income and Expense Amt] + [Taxes Amt]", "#,0",
    "Operating profit plus other income and expense plus taxes (negative).")
add(F, "Line Amt", """SWITCH (
    SELECTEDVALUE ( 'Statement Line'[Line] ),
    "Net Sales", [Net Sales Amt],
    "Cost of Sales", [Cost of Sales Amt],
    "Gross Margin", [Gross Margin Amt],
    "Operating Expenses", [Operating Expenses Amt],
    "Operating Profit", [Operating Profit Amt],
    "Other Income and Expense", [Other Income and Expense Amt],
    "Taxes", [Taxes Amt],
    "Net Income", [Net Income Amt]
)""", "#,0", "The amount for the profit and loss line on the current row of the statement table.")

# ------------------------------------------------------------------ actual
F = "Actual"
ACT = 'Scenario[Scenario] = "Actual"'
for n in ["Net Sales", "Cost of Sales", "Operating Expenses", "Gross Margin", "Operating Profit", "Other Income and Expense", "Taxes", "Net Income"]:
    add(F, n, f"CALCULATE ( [{n} Amt], {ACT} )", "#,0", f"{n}, actual, signed (costs are negative).")
add(F, "Labor Expenses", "CALCULATE ( [Operating Expenses], Account[Account Group] = \"Labor Expenses\" )", "#,0",
    "Salaries, payroll taxes and employee benefits, actual.")
add(F, "Gross Margin %", "DIVIDE ( [Gross Margin], [Net Sales] )", "0.0%", "Gross margin as a share of net sales.")
add(F, "Operating Margin %", "DIVIDE ( [Operating Profit], [Net Sales] )", "0.0%", "Operating profit as a share of net sales.")
add(F, "Opex % of Net Sales", "DIVIDE ( -[Operating Expenses], [Net Sales] )", "0.0%", "Operating expenses as a share of net sales.")
add(F, "Labor % of Opex", "DIVIDE ( [Labor Expenses], [Operating Expenses] )", "0.0%", "Share of operating expenses that is labor.")
add(F, "Line Actual", f"CALCULATE ( [Line Amt], {ACT} )", "#,0;-#,0", "Actual amount for the statement line.")
add(F, "Operating Expenses Cost", "-[Operating Expenses]", "#,0", "Operating expenses as a positive cost, for bars and tables.")

# ------------------------------------------------------------------ prior year
F = "Prior year"
PY = "SAMEPERIODLASTYEAR ( 'Date'[Date] )"
for n in ["Net Sales", "Gross Margin", "Operating Expenses", "Labor Expenses", "Operating Profit", "Net Income"]:
    add(F, f"{n} PY", f"CALCULATE ( [{n}], {PY} )", "#,0", f"{n} for the same period one year earlier.")
add(F, "Operating Expenses Cost PY", "-[Operating Expenses PY]", "#,0", "Operating expenses as a positive cost, one year earlier.")
add(F, "Operating Expenses Cost vs PY %", "DIVIDE ( [Operating Expenses Cost] - [Operating Expenses Cost PY], [Operating Expenses Cost PY] )",
    "+0.0%;-0.0%;0.0%", "Change in operating cost against last year. Positive means costs rose.")
add(F, "Gross Margin % PY","DIVIDE ( [Gross Margin PY], [Net Sales PY] )", "0.0%", "Gross margin % one year earlier.")
add(F, "Opex % of Net Sales PY", "DIVIDE ( -[Operating Expenses PY], [Net Sales PY] )", "0.0%", "Operating expenses as a share of net sales, one year earlier.")
add(F, "Line PY", f"CALCULATE ( [Line Actual], {PY} )", "#,0;-#,0", "Statement line for the same period one year earlier.")
add(F, "Line vs PY %", "DIVIDE ( [Line Actual] - [Line PY], ABS ( [Line PY] ) )", "+0.0%;-0.0%;0.0%",
    "Change against last year, as a share of last year. Positive is better because costs are negative.")

# ------------------------------------------------------------------ budget (like for like)
F = "Budget"
add(F, "Amount Budget", 'CALCULATE ( [Amount], Scenario[Scenario] = "Budget" )', "#,0",
    "Budget amount. The budget covers one 12-month window, six divisions and 28 accounts.")
add(F, "Amount in Budget Scope", f"CALCULATE ( [Amount], {BUDGET_SCOPE} )", "#,0",
    "Actual amount for the same months, divisions and accounts the budget covers, so the comparison is like for like.")
add(F, "Variance to Budget", "IF ( ISBLANK ( [Amount Budget] ), BLANK (), [Amount in Budget Scope] - [Amount Budget] )", "+#,0;-#,0;0",
    "Actual minus budget on signed amounts: positive is better (more income or less cost).")
add(F, "Variance to Budget %", "DIVIDE ( [Variance to Budget], ABS ( [Amount Budget] ) )", "+0.0%;-0.0%;0.0%", "Variance as a share of the budget.")
for n in ["Net Sales", "Cost of Sales", "Operating Expenses", "Operating Profit"]:
    add(F, f"{n} (Budget Scope)", f"CALCULATE ( [{n} Amt], {BUDGET_SCOPE} )", "#,0", f"{n}, actual, for the budgeted months, divisions and accounts.")
    add(F, f"{n} Budget", f'CALCULATE ( [{n} Amt], Scenario[Scenario] = "Budget" )', "#,0", f"{n} in the budget.")
add(F, "Line Actual (Budget Scope)", f"CALCULATE ( [Line Amt], {BUDGET_SCOPE} )", "#,0;-#,0", "Actual for the statement line, budget scope.")
add(F, "Line Budget", 'CALCULATE ( [Line Amt], Scenario[Scenario] = "Budget" )', "#,0;-#,0", "Budget for the statement line.")
add(F, "Line Variance", "IF ( ISBLANK ( [Line Budget] ), BLANK (), [Line Actual (Budget Scope)] - [Line Budget] )", "+#,0;-#,0;0",
    "Actual minus budget for the statement line.")
add(F, "Line Variance %", "DIVIDE ( [Line Variance], ABS ( [Line Budget] ) )", "+0.0%;-0.0%;0.0%", "Line variance as a share of the budget.")

# ------------------------------------------------------------------ last 12 months
F = "Last 12 months"
L12 = "DATESINPERIOD ( 'Date'[Date], MAX ( 'Date'[Date] ), -12, MONTH )"
for n in ["Net Sales", "Operating Profit", "Net Income"]:
    add(F, f"{n} L12M", f"CALCULATE ( [{n}], {L12} )", "#,0", f"{n} over the 12 months ending with the last month in view.")
    add(F, f"{n} Prior L12M", f"CALCULATE ( [{n} L12M], {PY} )", "#,0", f"{n} over the 12 months before that.")
add(F, "Operating Margin % L12M", "DIVIDE ( [Operating Profit L12M], [Net Sales L12M] )", "0.0%", "Operating margin over the last 12 months.")
add(F, "Operating Margin % Prior L12M", "DIVIDE ( [Operating Profit Prior L12M], [Net Sales Prior L12M] )", "0.0%", "Operating margin over the 12 months before that.")


# ------------------------------------------------------------------ KPI deltas: ratio, label and colour
def delta(cur, ref, what, kind="ratio", higher_is_better=True):
    """Three measures per KPI: the change, the line of text under the KPI, and its colour."""
    F = "KPI deltas"
    base = f"{cur} vs {what}"
    d = (f"DIVIDE ( [{cur}] - [{ref}], ABS ( [{ref}] ) )" if kind == "ratio" else f"[{cur}] - [{ref}]")
    add(F, base, d, "+0.0%;-0.0%;0.0%",
        f"Change of {cur} against {what}" + (" as a share of the earlier value." if kind == "ratio" else ", in percentage points."))
    text = ('FORMAT ( ABS ( [%s] ), "0.0%%" )' % base) if kind == "ratio" else ('FORMAT ( ABS ( [%s] ) * 100, "0.0" ) & " pts"' % base)
    good = f"[{base}] >= 0" if higher_is_better else f"[{base}] <= 0"
    add(F, f"{base} Label", f'''VAR Change = [{base}]
RETURN
    IF ( ISBLANK ( Change ), "No data", IF ( Change >= 0, "▲ ", "▼ " ) & {text} )''', None,
        f"Badge on the {cur} card: arrow and change against {what}.")
    add(F, f"{base} Colour", f'IF ( ISBLANK ( [{base}] ), "{MUTED}", IF ( {good}, "{GOOD}", "{BAD}" ) )', None,
        f"Colour of that text: green when {cur} moved the right way, red when not.")
    add(F, f"{base} Background", f'IF ( ISBLANK ( [{base}] ), "{NEUTRAL_BG}", IF ( {good}, "{GOOD_BG}", "{BAD_BG}" ) )', None,
        f"Light background of the badge, to match the text colour.")


for n in ["Net Sales", "Operating Profit", "Net Income", "Operating Expenses", "Labor Expenses"]:  # signed: a smaller cost is a plus
    delta(n, f"{n} PY", "prior year")
delta("Gross Margin %", "Gross Margin % PY", "prior year", kind="points")
delta("Opex % of Net Sales", "Opex % of Net Sales PY", "prior year", kind="points", higher_is_better=False)
for n in ["Net Sales", "Cost of Sales", "Operating Expenses", "Operating Profit"]:
    delta(f"{n} (Budget Scope)", f"{n} Budget", "budget")
for n in ["Net Sales", "Operating Profit", "Net Income"]:
    delta(f"{n} L12M", f"{n} Prior L12M", "prior 12 months")
delta("Operating Margin % L12M", "Operating Margin % Prior L12M", "prior 12 months", kind="points")
