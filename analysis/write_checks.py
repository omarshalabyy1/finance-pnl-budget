"""Write powerbi/06-checks.md: what every card and table must show, computed from output/checks.json (never typed by hand).

Run from the repo root after analysis/prepare.py:  python analysis/write_checks.py
"""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))
import baseline as bl  # noqa: E402
c = json.loads((ROOT / "output" / "checks.json").read_text(encoding="utf-8"))
Y = c["actual_by_year"]
cur, prev = Y["2013"], Y["2012"]


def m(x):
    return f"{x / 1e6:,.1f}M" if abs(x) >= 1e6 else f"{x / 1e3:,.0f}K"


def pct(x):
    return f"{x * 100:.1f}%"


def money(x):
    return f"{x:,.2f}"


def change(a, b):
    return (a - b) / abs(b)


def badge(d):
    return ("▲ " if d >= 0 else "▼ ") + pct(abs(d))


def pts(a, b):
    d = a - b
    return ("▲ " if d >= 0 else "▼ ") + f"{abs(d) * 100:.1f} pts"


gm, gm_py = cur["Gross Margin"] / cur["Net Sales"], prev["Gross Margin"] / prev["Net Sales"]
opex_pct, opex_pct_py = -cur["Operating Expenses"] / cur["Net Sales"], -prev["Operating Expenses"] / prev["Net Sales"]
om, om_py = cur["Operating Profit"] / cur["Net Sales"], prev["Operating Profit"] / prev["Net Sales"]
lab, lab_py = c["labor_by_year"]["2013"], c["labor_by_year"]["2012"]
A, B = c["budget_window_like_for_like"]["actual_in_scope"], c["budget_window_like_for_like"]["budget"]
bw = c["budget_window"]
lines = ["# 6. Checks", "",
         "The numbers each page must show. Every value below is computed by `analysis/write_checks.py` from `output/checks.json`,",
         "which `analysis/prepare.py` writes from the source files. If a card shows anything else, the build is wrong.", "",
         "Slicers as the report opens: Year 2013 on Profit & loss and Departments, everything else cleared. Amounts are shown as stored in",
         "the source, costs are negative, and no currency conversion is applied.", "",
         "## Row counts (Data view)", "", "| # | Table | Rows |", "|---|---|---|"]
rows = {**c["tables"], "Date": (date.fromisoformat(c["date_range"]["end"]) - date.fromisoformat(c["date_range"]["start"])).days + 1}
for i, (t, n) in enumerate(rows.items(), 1):
    lines.append(f"| C{i} | `{t}` | {n:,} |")
lines += ["", f"`Date` is a calculated table, one row per day from {c['date_range']['start']} to {c['date_range']['end']}. `_Measures` holds the measures and no rows.", "",
          "Source rows: " + f"{c['source_rows']:,} in `FactFinance`: {c['row_accounting']['profit_and_loss']:,} profit and loss, "
          f"{c['row_accounting']['balance_sheet']:,} balance sheet, {c['row_accounting']['statistical']:,} statistical. Only the profit and loss rows are loaded; "
          f"{c['key_collisions_merged']} rows share a key after the period mapping and are summed, which leaves {c['fact_rows']:,} fact rows.", ""]
n = len(rows) + 1


def table(title, header, rows):
    global n
    out = ["", f"## {title}", "", "| # | " + " | ".join(header) + " |", "|---|" + "---|" * len(header)]
    for r in rows:
        out.append(f"| C{n} | " + " | ".join(r) + " |")
        n += 1
    return out


lines += table("Profit & loss (Year 2013, all regions)", ["Visual", "Must show", "Exact value"], [
    ["Net sales card", f"{m(cur['Net Sales'])}, prior year {m(prev['Net Sales'])}, {badge(change(cur['Net Sales'], prev['Net Sales']))}", money(cur["Net Sales"])],
    ["Gross margin card", f"{pct(gm)}, prior year {pct(gm_py)}, {pts(gm, gm_py)}", money(cur["Gross Margin"])],
    ["Operating profit card", f"{m(cur['Operating Profit'])}, prior year {m(prev['Operating Profit'])}, "
                              f"{badge(change(cur['Operating Profit'], prev['Operating Profit']))}", money(cur["Operating Profit"])],
    ["Net income card", f"{m(cur['Net Income'])}, prior year {m(prev['Net Income'])}, {badge(change(cur['Net Income'], prev['Net Income']))}",
     money(cur["Net Income"])]])
lines += table("Profit & loss statement table (Year 2013)", ["Line", "Actual", "Prior year", "Change"], [
    [k, money(cur[k]), money(prev[k]), f"{change(cur[k], prev[k]) * 100:+.1f}%"] for k in
    ["Net Sales", "Cost of Sales", "Gross Margin", "Operating Expenses", "Operating Profit", "Other Income and Expense", "Taxes", "Net Income"]])
lines += table("Net sales by region (Year 2013)", ["Region", "Net sales"], [[k, money(v)] for k, v in c["net_sales_by_region_2013"].items()])
lines += table("Budget against actual (no year slicer; budget scope)", ["Card", "Actual", "Budget", "Badge"], [
    [k, money(A[k]), money(B[k]), badge(change(A[k], B[k]))] for k in ["Net Sales", "Cost of Sales", "Operating Expenses", "Operating Profit"]])
lines += ["", f"Budget scope: {bw['first']} to {bw['last']} (12 months), divisions {', '.join(bw['organizations'])}, {bw['accounts']} accounts.",
          f"Actual operating profit in those months outside the budgeted accounts and divisions (left out of the comparison): "
          f"{money(c['budget_window_like_for_like']['actual_in_window_outside_scope_operating_profit'])}."]
lines += table("Departments (Year 2013)", ["Visual", "Must show", "Exact value"], [
    ["Operating expenses card", f"{m(cur['Operating Expenses'])}, prior year {m(prev['Operating Expenses'])}, "
                                f"{badge(change(cur['Operating Expenses'], prev['Operating Expenses']))}", money(cur["Operating Expenses"])],
    ["Labor expenses card", f"{m(lab)}, prior year {m(lab_py)}, {badge(change(lab, lab_py))}", money(lab)],
    ["Opex % of sales card", f"{pct(opex_pct)}, prior year {pct(opex_pct_py)}, {pts(opex_pct, opex_pct_py)} (lower is better)", ""],
    ["Net sales card", f"{m(cur['Net Sales'])}", money(cur["Net Sales"])]])
dep13, dep12 = c["opex_by_department"]["2013"], c["opex_by_department"]["2012"]
lines += table("Operating cost by department (Year 2013, shown as positive cost)", ["Department", "Cost", "Prior year", "Change"], [
    [k, money(-dep13[k]), money(-dep12[k]), f"{(dep13[k] - dep12[k]) / dep12[k] * 100:+.1f}%"] for k in dep13])
lines += table("Operating cost by account group and division (Year 2013)", ["Group or division", "Cost"], [
    [k, money(-v)] for k, v in {**c["opex_by_group_2013"], **c["opex_by_organization_2013"]}.items()])
lines += table("Trend (no slicers; last 12 months = 2013)", ["Card", "Must show", "Exact value"], [
    ["Net sales, 12 months", f"{m(cur['Net Sales'])}, prior 12 months {m(prev['Net Sales'])}, {badge(change(cur['Net Sales'], prev['Net Sales']))}", money(cur["Net Sales"])],
    ["Op. profit, 12 months", f"{m(cur['Operating Profit'])}, prior {m(prev['Operating Profit'])}, "
                              f"{badge(change(cur['Operating Profit'], prev['Operating Profit']))}", money(cur["Operating Profit"])],
    ["Net income, 12 months", f"{m(cur['Net Income'])}, prior {m(prev['Net Income'])}, {badge(change(cur['Net Income'], prev['Net Income']))}", money(cur["Net Income"])],
    ["Op. margin, 12 months", f"{pct(om)}, prior {pct(om_py)}, {pts(om, om_py)}", ""]])
before = json.loads((ROOT / "powerbi" / "baseline.json").read_text(encoding="utf-8"))
now = bl.headline(bl.flat_rows())  # recomputed by joining the normalized tables back together
same = {k: before[k] == now[k] for k in now}
lines += ["", "## Baseline before the redesign against now", "",
          "`powerbi/baseline.json` was captured from the tables as they were before the model was normalized (8 tables, flat account and organization columns). "
          "`analysis/baseline.py` recomputes the same figures from the current tables by joining Account and Organization "
          "back onto the fact. It exits with an error if any figure differs.", "",
          "| Figure | Before | Now | Same |", "|---|---|---|---|"]
for name in ["Net Sales", "Cost of Sales", "Gross Margin", "Operating Expenses", "Operating Profit", "Other Income and Expense", "Taxes", "Net Income"]:
    b_, n_ = before["statement_actual_all_months"][name], now["statement_actual_all_months"][name]
    lines.append(f"| Actual, all months: {name} | {money(b_)} | {money(n_)} | {'yes' if b_ == n_ else 'NO'} |")
for name in ["Net Sales", "Operating Profit", "Net Income"]:
    b_, n_ = before["statement_budget_all_months"][name], now["statement_budget_all_months"][name]
    lines.append(f"| Budget, all months: {name} | {money(b_)} | {money(n_)} | {'yes' if b_ == n_ else 'NO'} |")
for yr in ("2012", "2013"):
    b_, n_ = before["statement_actual_by_year"][yr]["Net Income"], now["statement_actual_by_year"][yr]["Net Income"]
    lines.append(f"| Actual {yr}: Net Income | {money(b_)} | {money(n_)} | {'yes' if b_ == n_ else 'NO'} |")
for key_, label in [("opex_by_department_2013", "department"), ("net_sales_by_organization_2013", "organization"), ("net_sales_by_region_2013", "region"),
                    ("opex_by_group_2013", "account group")]:
    lines.append(f"| {len(before[key_])} {label} totals, 2013 | {sum(before[key_].values()):,.2f} (sum) | {sum(now[key_].values()):,.2f} (sum) | {'yes' if same[key_] else 'NO'} |")
lines.append(f"| Fact rows | {before['fact_rows']:,} | {now['fact_rows']:,} | {'yes' if same['fact_rows'] else 'NO'} |")
lines.append(f"| Fingerprint of every fact row with all names resolved (SHA-256) | `{before['fact_fingerprint_sha256'][:16]}...` | `{now['fact_fingerprint_sha256'][:16]}...` | "
             f"{'yes' if same['fact_fingerprint_sha256'] else 'NO'} |")
lines += ["", f"All {len(now)} headline groups identical: **{'yes' if all(same.values()) else 'NO'}**. Table rows before: "
          + ", ".join(f"{k} {v:,}" for k, v in before["old_table_rows"].items()) + ".", ""]
assert all(same.values()), [k for k, v in same.items() if not v]
lines += ["", "## If a number is off", "", "| Symptom | Likely cause |", "|---|---|",
          "| Every amount is zero or blank | `OutputFolder` points to the wrong folder: set it to the full path of `output\\`, then Refresh |",
          "| Net sales are double what is shown above | the Scenario filter is missing from a measure, so Actual and Budget are added together |",
          "| Budget variance is far too large | the budget-scope filters on `Budgeted` or `In Budget Window` were removed from a measure |",
          "| Prior year is blank | `Date` is not marked as the date table, or the Year slicer is not on one year |",
          "| Months are missing or doubled | `'Profit and Loss'[Month]` was typed as text; it must be a date |", ""]
(ROOT / "powerbi" / "06-checks.md").write_text("\n".join(lines), encoding="utf-8")
print("wrote powerbi/06-checks.md,", n - 1, "check rows")
