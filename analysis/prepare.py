"""Read the finance source files, build the clean model tables in output/ and write output/checks.json.

Every number the README and powerbi/06-checks.md quote comes from this run. Standard library only.
Run from the repo root:  python analysis/prepare.py
"""
import csv
import json
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import load_config  # noqa: E402

cfg = load_config()
IN, OUT = cfg["input_dir"], cfg["output_dir"]
OUT.mkdir(exist_ok=True)
HERE = Path(__file__).resolve().parent  # analysis/
ROOT_KEY = cfg["rules"]["root_account_key"]
SECTIONS = cfg["rules"]["sections"]  # section name -> account key of its top node


def read(name):
    with open(IN / cfg["inputs"][name], encoding="ascii") as f:
        return [line.rstrip("\n").split("|") for line in f if line.strip()]


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


# ------------------------------------------------------------------ account tree
accounts = {}
for p in read("account"):
    accounts[int(p[0])] = dict(parent=int(p[1]) if p[1] else None, code=p[2], name=p[4], type=p[5], op=p[6])
kids = defaultdict(list)
for k, a in accounts.items():
    kids[a["parent"]].append(k)
OP = {"+": 1, "-": -1}


def pl_nodes(root):
    out = [root]
    for c in sorted(kids.get(root, [])):
        out += pl_nodes(c)
    return out


PL = pl_nodes(ROOT_KEY)
LEAVES = [k for k in PL if not kids.get(k)]


def path_up(k):
    p = [k]
    while accounts[p[-1]]["parent"] is not None:
        p.append(accounts[p[-1]]["parent"])
    return p  # node first, root last


def sign_to_root(k):
    s = 1
    for n in path_up(k):
        if n == ROOT_KEY:
            break
        s *= OP[accounts[n]["op"]]
    return s


SIGN = {k: sign_to_root(k) for k in PL}

# ------------------------------------------------------------------ fact: row accounting
raw = []
for p in read("fact"):
    assert len(p) == 8, p
    raw.append((int(p[0]), int(p[1]), int(p[2]), int(p[3]), int(p[4]), int(p[5]), float(p[6])))
assert [r[0] for r in raw] == list(range(1, len(raw) + 1)), "FinanceKey must run 1..n"


def klass(acct):
    if acct in SIGN:
        return "profit_and_loss"
    anc = path_up(acct)
    top = anc[-1]
    return "balance_sheet" if top == 1 else "statistical" if accounts[top]["type"] == "Statistical" else "other"


acct_class = defaultdict(int)
for r in raw:
    acct_class[klass(r[5])] += 1
assert acct_class["other"] == 0, acct_class
assert all(r[5] in LEAVES for r in raw if r[5] in SIGN), "a P&L total account carries values: roll-up would double count"


scen_names = {int(p[0]): p[1] for p in read("scenario")}

# ------------------------------------------------------------------ what the source holds besides profit and loss (not loaded)
bs_roots = {accounts[k]["name"]: k for k in kids[1]}  # children of the Balance Sheet root: Assets, Liabilities and Owners Equity
bs_rows = [r for r in raw if klass(r[5]) == "balance_sheet"]
by_date = defaultdict(lambda: [0.0, 0.0])
for r in bs_rows:
    chain = path_up(r[5])
    by_date[r[1]][0 if bs_roots["Assets"] in chain else 1] += r[6]
stat_rows = [r for r in raw if klass(r[5]) == "statistical"]
other_processes = {
    "balance_sheet": {"rows": len(bs_rows), "scenarios": sorted({scen_names[r[4]] for r in bs_rows}), "posting_dates": len({r[1] for r in bs_rows}),
                      "departments": len({r[3] for r in bs_rows}), "accounts": len({r[5] for r in bs_rows}),
                      "dates_where_assets_differ_from_liabilities_and_equity": sum(1 for a, b in by_date.values() if abs(a - b) > 0.01)},
    "statistical": {"rows": len(stat_rows), "scenarios": sorted({scen_names[r[4]] for r in stat_rows}), "posting_dates": len({r[1] for r in stat_rows}),
                    "departments": len({r[3] for r in stat_rows}), "accounts": len({r[5] for r in stat_rows})}}

# ------------------------------------------------------------------ period: posting date -> reporting month
FIRST_PREV = cfg["rules"]["first_of_month_belongs_to_previous_month"]


def month_of(datekey):
    y, m, d = datekey // 10000, datekey // 100 % 100, datekey % 100
    if FIRST_PREV and d == 1:
        last = date(y, m, 1) - timedelta(days=1)
        return date(last.year, last.month, 1)
    return date(y, m, 1)


def month_range_ok(months):
    ms = sorted(months)
    return all((b.year * 12 + b.month) - (a.year * 12 + a.month) == 1 for a, b in zip(ms, ms[1:]))


pl_rows = [r for r in raw if r[5] in SIGN]
agg = defaultdict(float)
keys_per_row = defaultdict(int)
for _, dk, org, dep, sc, ac, amt in pl_rows:
    k = (month_of(dk), org, dep, sc, ac)
    agg[k] += amt
    keys_per_row[k] += 1
collisions = sum(1 for v in keys_per_row.values() if v > 1)
actual_months = {k[0] for k in agg if k[3] == 1}
budget_months = {k[0] for k in agg if k[3] == 2}
assert month_range_ok(actual_months), "actual months are not contiguous after the mapping"
assert month_range_ok(budget_months) and len(budget_months) == 12, "budget months are not 12 contiguous months"
for sc in {r[4] for r in pl_rows}:  # totals unchanged by the merge
    before = sum(r[6] for r in pl_rows if r[4] == sc)
    after = sum(v for k, v in agg.items() if k[3] == sc)
    assert abs(before - after) < 0.01, (sc, before, after)

fact = sorted((m.isoformat(), o, d, s, a, round(v, 2), round(v * SIGN[a], 2)) for (m, o, d, s, a), v in agg.items())  # source keys

# ------------------------------------------------------------------ dimensions
# Every dimension gets a surrogate integer key (1, 2, 3 ...) assigned in presentation order, so a key can also be the sort column.
# The source keys are kept as attributes where they mean something (account code). No fact row has a missing key (checked below),
# so no Unknown member is added.
budget_accts = {k[4] for k in agg if k[3] == 2}
budget_orgs = {k[1] for k in agg if k[3] == 2}


def section_group(leaf):
    chain = path_up(leaf)  # leaf ... root
    for sec, top in SECTIONS.items():
        if top in chain:
            i = chain.index(top)
            group = chain[i - 1] if i > 0 else top  # the node just below the section top, or the top itself
            return sec, accounts[group]["name"]
    raise AssertionError(leaf)


assert len({accounts[k]["name"] for k in LEAVES}) == len(LEAVES), "account names must be unique for the sort column"
sec_key = {sec: i + 1 for i, sec in enumerate(SECTIONS)}
group_key = {}  # (section, group) -> key, in the order the groups first appear in the chart of accounts
for k in LEAVES:
    group_key.setdefault(section_group(k), len(group_key) + 1)
assert len({g for (_, g) in group_key}) == len(group_key), "a group name appears in two sections"
acct_key = {k: i + 1 for i, k in enumerate(LEAVES)}  # leaves come in chart-of-accounts order
acc_sec = {k: section_group(k)[0] for k in LEAVES}
acc_group = {k: section_group(k)[1] for k in LEAVES}
# star schema: the group and the section of an account are columns of Account, with their keys to sort them
write("dim_account.csv", ["account_key", "account_code", "account", "account_group_key", "account_group", "section_key", "section",
                          "account_type", "operator", "sign", "budgeted"],
      [[acct_key[k], accounts[k]["code"], accounts[k]["name"], group_key[section_group(k)], acc_group[k], sec_key[acc_sec[k]], acc_sec[k],
        accounts[k]["type"], accounts[k]["op"], SIGN[k], "Yes" if k in budget_accts else "No"] for k in LEAVES])

orgs = {}
for p in read("organization"):
    orgs[int(p[0])] = dict(parent=int(p[1]) if p[1] else None, name=p[3], currency=int(p[4]))


def org_up(k):
    p = [k]
    while orgs[p[-1]]["parent"] is not None:
        p.append(orgs[p[-1]]["parent"])
    return p[::-1]  # root first


used_orgs = sorted({k[1] for k in agg})
org_group_of, region_of_group = {}, {}
for k in used_orgs:
    chain = org_up(k)  # root, region, group..., self
    grp = orgs[chain[2] if len(chain) > 2 else chain[-1]]["name"]
    reg = orgs[chain[1]]["name"].replace(" Operations", "").replace("European", "Europe")
    org_group_of[k] = grp
    assert region_of_group.setdefault(grp, reg) == reg, "an organization group sits in two regions"
region_key = {r: i + 1 for i, r in enumerate(sorted(set(region_of_group.values())))}
org_group_key = {}
for k in used_orgs:
    org_group_key.setdefault(org_group_of[k], len(org_group_key) + 1)
CUR = cfg["currencies"]  # currency key -> [code, name]; the source file only holds the key
used_cur = sorted({orgs[k]["currency"] for k in used_orgs}, key=lambda c: CUR[str(c)][0])
cur_key = {c: i + 1 for i, c in enumerate(used_cur)}
org_key = {k: i + 1 for i, k in enumerate(used_orgs)}
org_name = {k: orgs[k]["name"] for k in used_orgs}
org_region = {k: region_of_group[org_group_of[k]] for k in used_orgs}
# organization group, region and currency are columns of Organization
write("dim_organization.csv", ["organization_key", "organization", "organization_group", "region", "currency_code", "currency", "budgeted"],
      [[org_key[k], orgs[k]["name"], org_group_of[k], org_region[k], *CUR[str(orgs[k]["currency"])], "Yes" if k in budget_orgs else "No"]
       for k in used_orgs])
for stale in ("dim_section.csv", "dim_account_group.csv", "dim_region.csv", "dim_organization_group.csv", "dim_currency.csv"):  # folded above
    (OUT / stale).unlink(missing_ok=True)

deps = {int(p[0]): dict(parent=int(p[1]) if p[1] else None, name=p[2]) for p in read("department")}
used_deps = sorted({k[2] for k in agg})
assert used_deps == list(range(1, len(used_deps) + 1)), "department keys must already be 1..n"
write("dim_department.csv", ["department_key", "department"], [[k, deps[k]["name"]] for k in used_deps])
used_scen = sorted({k[3] for k in agg})
assert used_scen == list(range(1, len(used_scen) + 1)), "scenario keys must already be 1..n"
write("dim_scenario.csv", ["scenario_key", "scenario"], [[k, scen_names[k]] for k in used_scen])
LINES = [("Net Sales", "line"), ("Cost of Sales", "line"), ("Gross Margin", "subtotal"), ("Operating Expenses", "line"),
         ("Operating Profit", "subtotal"), ("Other Income and Expense", "line"), ("Taxes", "line"), ("Net Income", "total")]
write("dim_statement_line.csv", ["line_order", "line", "line_kind"], [[i + 1, n, kd] for i, (n, kd) in enumerate(LINES)])

write("fact_pl.csv", ["month", "organization_key", "department_key", "scenario_key", "account_key", "amount", "signed_amount"],
      [(m, org_key[o], d, sc, acct_key[a], amt, sgn) for m, o, d, sc, a, amt, sgn in fact])

# ------------------------------------------------------------------ second proof of the sign rule: bottom-up roll-up
leaf_total = defaultdict(float)  # (scenario, account) -> amount, from the original rows
for _, dk, org, dep, sc, ac, amt in pl_rows:
    leaf_total[(sc, ac)] += amt


def rollup(node, sc):
    if not kids.get(node):
        return leaf_total.get((sc, node), 0.0)
    return sum(OP[accounts[c]["op"]] * rollup(c, sc) for c in kids[node])


for sc in used_scen:
    for node in PL:
        below = [lf for lf in LEAVES if node in path_up(lf)]
        direct = sum(leaf_total.get((sc, lf), 0.0) * SIGN[lf] * SIGN[node] for lf in below)  # sign of node is +-1, its own inverse
        assert abs(rollup(node, sc) - direct) < 0.01, (sc, node, rollup(node, sc), direct)

# ------------------------------------------------------------------ numbers for the checks file
acc_budgeted = budget_accts
dep_name = {k: deps[k]["name"] for k in used_deps}


def lines_from(rows):
    t = defaultdict(float)
    for r in rows:
        t[acc_sec[r[4]]] += r[6]
    t = {s: round(t.get(s, 0.0), 2) for s in SECTIONS}
    gm = t["Net Sales"] + t["Cost of Sales"]
    op = gm + t["Operating Expenses"]
    t.update({"Gross Margin": round(gm, 2), "Operating Profit": round(op, 2),
              "Net Income": round(op + t["Other Income and Expense"] + t["Taxes"], 2)})
    return t


rows_ = [(m, o, d, s, a, amt, sig) for m, o, d, s, a, amt, sig in fact]
actual = [r for r in rows_ if r[3] == 1]
checks = {
    "source_rows": len(raw), "row_accounting": dict(acct_class), "p_and_l_rows_loaded": len(pl_rows),
    "fact_rows": len(fact), "source_account_rows": len(accounts), "key_collisions_merged": collisions, "other_processes_in_source": other_processes,
    "tables": {"Profit and Loss": len(fact), "Account": len(LEAVES), "Organization": len(used_orgs), "Department": len(used_deps), "Scenario": len(used_scen), "Statement Line": len(LINES)},
    "scenarios": {scen_names[s]: sum(1 for r in rows_ if r[3] == s) for s in used_scen},
    "months": {"first": min(actual_months).isoformat(), "last": max(actual_months).isoformat(), "count": len(actual_months)},
    "budget_window": {"first": min(budget_months).isoformat(), "last": max(budget_months).isoformat(),
                      "organizations": sorted(org_name[o] for o in budget_orgs),
                      "accounts": len(budget_accts)},
    "actual_by_year": {y: lines_from([r for r in actual if r[0].startswith(str(y))]) for y in (2011, 2012, 2013)},
    "actual_all_months": lines_from(actual),
}
window = {m.isoformat() for m in budget_months}
scope = [r for r in rows_ if r[0] in window and r[1] in budget_orgs and r[4] in acc_budgeted]
checks["budget_window_like_for_like"] = {
    "actual_in_scope": lines_from([r for r in scope if r[3] == 1]),
    "budget": lines_from([r for r in scope if r[3] == 2]),
    "actual_in_window_outside_scope_operating_profit": round(
        lines_from([r for r in rows_ if r[3] == 1 and r[0] in window])["Operating Profit"]
        - lines_from([r for r in scope if r[3] == 1])["Operating Profit"], 2)}
assert not [r for r in rows_ if r[3] == 2 and (r[1] not in budget_orgs or r[4] not in acc_budgeted)]


def total(year, key_of, section):
    out = defaultdict(float)
    for r in actual:
        if r[0].startswith(str(year)) and acc_sec[r[4]] == section:
            out[key_of(r)] += r[6]
    return {k: round(v, 2) for k, v in sorted(out.items())}


checks["opex_by_department"] = {y: total(y, lambda r: dep_name[r[2]], "Operating Expenses") for y in (2012, 2013)}
checks["opex_by_group_2013"] = total(2013, lambda r: acc_group[r[4]], "Operating Expenses")
checks["opex_by_organization_2013"] = total(2013, lambda r: org_name[r[1]], "Operating Expenses")
checks["net_sales_by_region_2013"] = total(2013, lambda r: org_region[r[1]], "Net Sales")
checks["labor_by_year"] = {y: round(sum(r[6] for r in actual if r[0].startswith(str(y)) and acc_group[r[4]] == "Labor Expenses"), 2) for y in (2012, 2013)}
checks["date_range"] = {"start": min(actual_months).isoformat(),
                        "end": (date(max(actual_months).year + (max(actual_months).month == 12), max(actual_months).month % 12 + 1, 1)
                                - timedelta(days=1)).isoformat()}
(OUT / "checks.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
# the committed numbers file: row count per table and the headline figures, all from this run
days = (date.fromisoformat(checks["date_range"]["end"]) - date.fromisoformat(checks["date_range"]["start"])).days + 1
numbers = {"table_rows": {**checks["tables"], "Date": days}, "source_rows": checks["source_rows"], "row_accounting": checks["row_accounting"],
           "key_collisions_merged": checks["key_collisions_merged"], "other_processes_in_source": other_processes, "months": checks["months"], "budget_window": checks["budget_window"],
           "actual_by_year": checks["actual_by_year"], "budget_window_like_for_like": checks["budget_window_like_for_like"]}
(HERE.parent / "numbers.json").write_text(json.dumps(numbers, indent=2), encoding="utf-8")
print(json.dumps({k: checks[k] for k in ("source_rows", "row_accounting", "fact_rows", "key_collisions_merged", "months",
                                          "budget_window", "scenarios")}, indent=1))
print("actual_by_year", json.dumps(checks["actual_by_year"], indent=1))
print("like_for_like", json.dumps(checks["budget_window_like_for_like"], indent=1))
print("prepare OK")
