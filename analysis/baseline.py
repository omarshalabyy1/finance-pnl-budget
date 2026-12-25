"""Headline numbers of the profit-and-loss model, computed from the clean tables in output/ by joining them back to one flat list.

The numbers were captured once before the model was normalized and saved in powerbi/baseline.json. After every rebuild this script
recomputes them from the current tables and fails if one differs, so a redesign cannot change a figure.

    python analysis/baseline.py          # compare output/ with powerbi/baseline.json
    python analysis/baseline.py --print  # print the headline numbers only

Standard library only. `flat_rows()` reads the normalized layout; `headline(rows)` is layout-independent.
"""
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
BASELINE = ROOT / "powerbi" / "baseline.json"
SECTIONS = ["Net Sales", "Cost of Sales", "Operating Expenses", "Other Income and Expense", "Taxes"]
FIELDS = ("month", "organization", "region", "department", "scenario", "section", "group", "account", "amount", "signed")


def read(name):
    with open(OUT / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def flat_rows():
    """One tuple per fact row with every attribute resolved by name (FIELDS order)."""
    account = {r["account_key"]: (r["account"], r["account_group"], r["section"]) for r in read("dim_account.csv")}
    org = {r["organization_key"]: (r["organization"], r["region"]) for r in read("dim_organization.csv")}
    dept = {r["department_key"]: r["department"] for r in read("dim_department.csv")}
    scen = {r["scenario_key"]: r["scenario"] for r in read("dim_scenario.csv")}
    rows = []
    for r in read("fact_pl.csv"):
        a, g, s = account[r["account_key"]]
        o, rg = org[r["organization_key"]]
        rows.append((r["month"], o, rg, dept[r["department_key"]], scen[r["scenario_key"]], s, g, a, float(r["amount"]), float(r["signed_amount"])))
    return rows


def statement(rows):
    t = defaultdict(float)
    for r in rows:
        t[r[5]] += r[9]
    t = {s: round(t.get(s, 0.0), 2) for s in SECTIONS}
    gm = t["Net Sales"] + t["Cost of Sales"]
    op = gm + t["Operating Expenses"]
    t.update({"Gross Margin": round(gm, 2), "Operating Profit": round(op, 2),
              "Net Income": round(op + t["Other Income and Expense"] + t["Taxes"], 2)})
    return t


def by(rows, key, section, year, scenario="Actual"):
    out = defaultdict(float)
    for r in rows:
        if r[4] == scenario and r[5] == section and r[0].startswith(year):
            out[key(r)] += r[9]
    return {k: round(v, 2) for k, v in sorted(out.items())}


def headline(rows):
    fingerprint = hashlib.sha256("\n".join(sorted("|".join(str(x) for x in r) for r in rows)).encode()).hexdigest()
    return {
        "fact_rows": len(rows),
        "fact_fingerprint_sha256": fingerprint,
        "statement_actual_all_months": statement([r for r in rows if r[4] == "Actual"]),
        "statement_budget_all_months": statement([r for r in rows if r[4] == "Budget"]),
        "statement_actual_by_year": {y: statement([r for r in rows if r[4] == "Actual" and r[0].startswith(y)]) for y in ("2011", "2012", "2013")},
        "net_sales_by_region_2013": by(rows, lambda r: r[2], "Net Sales", "2013"),
        "net_sales_by_organization_2013": by(rows, lambda r: r[1], "Net Sales", "2013"),
        "opex_by_department_2013": by(rows, lambda r: r[3], "Operating Expenses", "2013"),
        "opex_by_department_2012": by(rows, lambda r: r[3], "Operating Expenses", "2012"),
        "opex_by_group_2013": by(rows, lambda r: r[6], "Operating Expenses", "2013"),
        "opex_by_organization_2013": by(rows, lambda r: r[1], "Operating Expenses", "2013"),
        "budget_net_sales_by_organization": by(rows, lambda r: r[1], "Net Sales", "20", "Budget"),
    }


if __name__ == "__main__":
    now = headline(flat_rows())
    now["budget_window_like_for_like"] = json.loads((OUT / "checks.json").read_text(encoding="utf-8"))["budget_window_like_for_like"]
    if "--print" in sys.argv:
        print(json.dumps(now, indent=1))
        sys.exit(0)
    before = json.loads(BASELINE.read_text(encoding="utf-8"))
    before = {k: v for k, v in before.items() if k in now}  # old_table_rows documents the layout before the redesign
    bad = [k for k in before if before[k] != now.get(k)]
    for k in bad:
        print("DIFFERENT:", k, "\n  before", before[k], "\n  now   ", now.get(k))
    print(f"baseline check: {len(before) - len(bad)} of {len(before)} headline groups identical")
    sys.exit(1 if bad else 0)
