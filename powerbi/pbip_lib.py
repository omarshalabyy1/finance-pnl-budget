"""Helpers shared by the PBIP builders: TMDL model files, PBIR visuals, drawn page backgrounds.

Nothing here knows about the data; build_pbip.py passes the table, measure and page specs in.
"""
import json
import re
import shutil
import uuid
from pathlib import Path

S = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
PLATFORM = "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json"


def guid(seed):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "finance-pack/" + seed))


def write(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(obj if isinstance(obj, str) else json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


# ------------------------------------------------------------------ TMDL (semantic model)

def q(name):
    return "'" + name.replace("'", "''") + "'" if re.search(r"[^A-Za-z0-9_]", name) else name


def tmdl_column(table, c):
    n = c["name"]
    out = [f"\t/// {c['desc']}"] if c.get("desc") else []
    out.append(f"\tcolumn {q(n)}")
    out.append(f"\t\tdataType: {c['dtype']}")
    if c.get("key"):
        out.append("\t\tisKey")
    if c.get("hidden"):
        out.append("\t\tisHidden")
    if c.get("fmt"):
        out.append(f"\t\tformatString: {c['fmt']}")
    if c.get("folder"):
        out.append(f"\t\tdisplayFolder: {c['folder']}")
    out.append(f"\t\tlineageTag: {guid(table + '.' + n)}")
    if c.get("sort_by"):
        out.append(f"\t\tsortByColumn: {q(c['sort_by'])}")
    out.append(f"\t\tsummarizeBy: {c.get('summarize', 'none')}")
    if c.get("calc"):
        out += ["\t\tisNameInferred", f"\t\tsourceColumn: [{n}]"]
    else:
        out.append(f"\t\tsourceColumn: {n}")  # the name after the Power Query rename, as Power BI Desktop writes it
    return "\n".join(out) + "\n"


def tmdl_measure(table, m):
    out = [f"\t/// {m['desc']}", f"\tmeasure {q(m['name'])} ="]
    out += ["\t\t\t" + line for line in m["expr"].strip("\n").split("\n")]
    if m.get("fmt"):
        out.append(f"\t\tformatString: {m['fmt']}")
    out += [f"\t\tdisplayFolder: {m['folder']}", f"\t\tlineageTag: {guid(table + '.m.' + m['name'])}"]
    return "\n".join(out) + "\n"


def tmdl_table(t):
    name = t["name"]
    out = [f"/// {t['desc']}"] if t.get("desc") else []
    out += [f"table {q(name)}", f"\tlineageTag: {guid(name)}"]
    if t.get("hidden"):
        out.append("\tisHidden")
    if t.get("category"):
        out.append(f"\tdataCategory: {t['category']}")
    out.append("")
    for c in t["columns"]:
        out.append(tmdl_column(name, c))
    for m in t.get("measures", []):
        out.append(tmdl_measure(name, m))
    if t["kind"] == "calculated":
        out += [f"\tpartition {q(name)} = calculated", "\t\tmode: import", "\t\tsource ="]
        out += ["\t\t\t\t" + line for line in t["dax"].strip("\n").split("\n")]
    else:
        out += [f"\tpartition {q(name)} = m", "\t\tmode: import", "\t\tsource ="]
        out += ["\t\t\t\t" + line for line in t["m"].strip("\n").split("\n")]
    return "\n".join(out) + "\n"


def m_csv(file, columns):
    """Power Query for a clean CSV from the output folder: connect, type, rename. No logic."""
    types = ", ".join(f'{{"{c["source"]}", {c["m_type"]}}}' for c in columns if "source" in c)
    renames = ", ".join(f'{{"{c["source"]}", "{c["name"]}"}}' for c in columns if c.get("source") and c["source"] != c["name"])
    lines = ["let",
             f'    Source = Csv.Document(File.Contents(OutputFolder & "{file}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
             "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
             f'    Typed = Table.TransformColumnTypes(Promoted, {{{types}}}, "en-US")' + ("," if renames else "")]
    if renames:
        lines.append(f"    Renamed = Table.RenameColumns(Typed, {{{renames}}})")
    lines += ["in", "    Renamed" if renames else "    Typed"]
    return "\n".join(lines)


def write_model(sem_dir, name, tables, relationships, output_folder):
    d = Path(sem_dir) / "definition"
    if d.is_dir():
        shutil.rmtree(d)
    write(Path(sem_dir) / ".platform", {"$schema": PLATFORM, "metadata": {"type": "SemanticModel", "displayName": name},
                                        "config": {"version": "2.0", "logicalId": guid("model/" + name)}})
    write(Path(sem_dir) / "definition.pbism", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0", "settings": {}})
    write(d / "database.tmdl", f"database {q(name)}\n\tcompatibilityLevel: 1601\n")
    order = ["OutputFolder"] + [t["name"] for t in tables]
    model = ["model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tdiscourageImplicitMeasures",
             "\tsourceQueryCulture: en-US", "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
             "annotation __PBI_TimeIntelligenceEnabled = 0", f"annotation PBI_QueryOrder = {json.dumps(order)}", ""]
    model += [f"ref table {q(t['name'])}" for t in tables] + ["ref expression OutputFolder", ""]
    write(d / "model.tmdl", "\n".join(model))
    write(d / "expressions.tmdl",
          f'expression OutputFolder = "{output_folder}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n'
          f"\tlineageTag: {guid('expr/OutputFolder')}\n\n\tannotation PBI_ResultType = Text\n")
    rel = []
    for i, (f_t, f_c, t_t, t_c) in enumerate(relationships):
        rel += [f"relationship {guid(f'rel/{i}/{f_t}.{f_c}')}", f"\tfromColumn: {q(f_t)}.{q(f_c)}", f"\ttoColumn: {q(t_t)}.{q(t_c)}", ""]
    write(d / "relationships.tmdl", "\n".join(rel))
    for t in tables:
        write(d / "tables" / f"{t['name']}.tmdl", tmdl_table(t))


# ------------------------------------------------------------------ PBIR visuals

def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def colour(hexv):
    return {"solid": {"color": lit(f"'{hexv}'")}}


def s(text):
    return lit("'" + text.replace("'", "''") + "'")


def column(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def measure(prop, entity="_Measures"):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def proj(field, display=None):
    kind = "Column" if "Column" in field else "Measure"
    p = {"field": field, "queryRef": f"{field[kind]['Expression']['SourceRef']['Entity']}.{field[kind]['Property']}",
         "nativeQueryRef": field[kind]["Property"]}
    if display:
        p["displayName"] = display
    return p


def position(x, y, w, h, z):
    return {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}


def container(name, x, y, w, h, z, visual, filters=None):
    assert len(name) <= 50, name
    v = {"$schema": f"{S}/visualContainer/2.0.0/schema.json", "name": name, "position": position(x, y, w, h, z), "visual": visual}
    if filters:
        v["filterConfig"] = {"filters": filters}
    return v


def bare(title=None, alt=None, navy="#0F2A3D"):
    """Transparent container: the drawn card behind it supplies background, rounding and shadow."""
    vc = {"background": [{"properties": {"show": lit("false")}}], "border": [{"properties": {"show": lit("false")}}],
          "dropShadow": [{"properties": {"show": lit("false")}}], "visualHeader": [{"properties": {"show": lit("false")}}]}
    if title:
        vc["title"] = [{"properties": {"show": lit("true"), "text": s(title), "alignment": s("left"), "fontColor": colour(navy),
                                       "fontSize": lit("12D"), "fontFamily": s("Segoe UI Semibold")}}]
    else:
        vc["title"] = [{"properties": {"show": lit("false")}}]
    if alt:
        vc["general"] = [{"properties": {"altText": s(alt)}}]
    return vc


def pill(edge="#E3E8EE"):
    return {"title": [{"properties": {"show": lit("false")}}],
            "background": [{"properties": {"show": lit("true"), "color": colour("#FFFFFF"), "transparency": lit("0D")}}],
            "border": [{"properties": {"show": lit("true"), "color": colour(edge), "radius": lit("12D"), "width": lit("1D")}}],
            "dropShadow": [{"properties": {"show": lit("true"), "preset": s("Center"), "angle": lit("0L"), "shadowDistance": lit("0L"),
                                           "shadowBlur": lit("8L"), "shadowSpread": lit("0L"), "transparency": lit("92L")}}]}


class Style:
    def __init__(self, brand):
        self.navy, self.muted, self.accent, self.soft = brand["text"], brand["muted"], brand["accent"], brand["soft"]
        self.dark, self.page, self.good, self.bad = brand["dark"], brand["page"], brand["good"], brand["bad"]
        self.edge = "#E3E8EE"


def textbox(st, name, text, x, y, w, h, z, size, bold, col):
    run = {"value": text, "textStyle": {"fontSize": size, "color": col, "fontFamily": "Segoe UI"}}
    if bold:
        run["textStyle"]["fontWeight"] = "bold"
    return container(name, x, y, w, h, z, {"visualType": "textbox",
                                           "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [run]}]}}]},
                                           "visualContainerObjects": bare(navy=st.navy), "drillFilterOtherVisuals": True})


def slicer(st, name, entity, prop, header, x, y, w, z, single=False, pick=None, sync=None, h=64):
    objects = {"data": [{"properties": {"mode": s("Dropdown")}}],
               "header": [{"properties": {"show": lit("true"), "text": s(header), "textSize": lit("9D"), "fontColor": colour(st.muted)}}],
               "items": [{"properties": {"textSize": lit("10D"), "fontColor": colour(st.navy)}}],
               "selection": [{"properties": {"singleSelect": lit("true" if single else "false"),
                                             "selectAllCheckboxEnabled": lit("false" if single else "true")}}]}
    if pick:
        objects["general"] = [{"properties": {"filter": {"filter": pick}}}]
    v = {"visualType": "slicer", "query": {"queryState": {"Values": {"projections": [proj(column(entity, prop))]}}},
         "objects": objects, "visualContainerObjects": pill(st.edge), "drillFilterOtherVisuals": True}
    if sync:
        v["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
    return container(name, x, y, w, h, z, v)


def in_filter(entity, prop, literals):
    return {"Version": 2, "From": [{"Name": "x", "Entity": entity, "Type": 0}],
            "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "x"}}, "Property": prop}}],
                                            "Values": [[{"Literal": {"Value": v}}] for v in literals]}}}]}


def _expr_measure(prop, entity="_Measures"):
    return {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}}


def kpi_card(st, name, main, title, ref, ref_title, base, x, y, w, h, z, units=None, decimals=None):
    """New Card visual: value, a reference line (prior year or budget) and a coloured change badge (shape from the pbir-report-builder template)."""
    meta, fid = f"_Measures.{main}", "ref-" + name
    sel_wild = {"data": [{"dataViewWildcard": {"matchingOption": 0}}], "metadata": meta, "id": fid}
    off = lambda: [{"properties": {"show": lit("false")}, "selector": {"id": "default"}}]
    value = {"properties": {"labelPrecision": lit(f"{decimals if decimals is not None else 1}L")}, "selector": {"metadata": meta}}
    if units:
        value["properties"]["labelDisplayUnits"] = lit(units)
    objects = {
        "outline": off(), "divider": off(),
        "fillCustom": [{"properties": {"show": lit("false")}}],
        "label": [{"properties": {"matchValueAlignment": lit("true"), "show": lit("false")}, "selector": {"id": "default"}}],
        "smallMultiplesHeader": [{"properties": {"backgroundShow": lit("false")}, "selector": {"id": "default"}}],
        "layout": [{"properties": {"paddingUniform": lit("6L")}, "selector": {"id": "default"}}],
        "padding": [{"properties": {"paddingUniform": lit("0L")}, "selector": {"id": "default"}}],
        "referenceLabel": [
            {"properties": {"backgroundShow": lit("false"), "paddingUniform": lit("2L")}, "selector": {"id": "default"}},
            {"properties": {"value": _expr_measure(ref)}, "selector": {**sel_wild, "order": 0}}],
        "referenceLabelDetail": [
            {"properties": {"show": lit("true")}, "selector": {"metadata": meta, "id": fid}},
            {"properties": {"detailValue": _expr_measure(f"{base} Label"),
                            "detailFontColor": {"solid": {"color": _expr_measure(f"{base} Colour")}},
                            "detailBackgroundColor": {"solid": {"color": _expr_measure(f"{base} Background")}}}, "selector": sel_wild}],
        "referenceLabelTitle": [{"properties": {"show": lit("true"), "titleContentType": s("custom"), "titleText": s(ref_title)},
                                 "selector": {"metadata": meta, "id": fid}}],
        "referenceLabelValue": [{"properties": {"valuePrecision": lit(f"{decimals if decimals is not None else 1}L")},
                                 "selector": {"metadata": meta, "id": fid}}],
        "value": [value]}
    vc = bare(title, title, st.navy)
    return container(name, x, y, w, h, z, {
        "visualType": "cardVisual",
        "query": {"queryState": {"Data": {"projections": [proj(measure(main))]},
                                 "ReferenceLabels": {"projections": [proj(measure(f"{base} Label"))]}}},
        "objects": objects, "visualContainerObjects": vc, "drillFilterOtherVisuals": True})


def top_n(name, entity, prop, n, by, direction=2):
    """Visual filter: only the n values of a column with the largest measure."""
    ref = lambda kind, src, prop_: {kind: {"Expression": {"SourceRef": {"Source": src}}, "Property": prop_}}
    sub = {"Version": 2, "From": [{"Name": "e", "Entity": entity, "Type": 0}, {"Name": "m", "Entity": "_Measures", "Type": 0}],
           "Select": [{**ref("Column", "e", prop), "Name": "field"}],
           "OrderBy": [{"Direction": direction, "Expression": ref("Measure", "m", by)}], "Top": n}
    return {"name": name, "field": column(entity, prop), "type": "TopN",
            "filter": {"Version": 2, "From": [{"Name": "subquery", "Expression": {"Subquery": {"Query": sub}}, "Type": 2},
                                              {"Name": "e", "Entity": entity, "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [ref("Column", "e", prop)],
                                                       "Table": {"SourceRef": {"Source": "subquery"}}}}}]}}


def axes(categorical=False):
    cat = {"showAxisTitle": lit("false")}
    if categorical:
        cat["axisType"] = s("Categorical")
    return {"categoryAxis": [{"properties": cat}], "valueAxis": [{"properties": {"showAxisTitle": lit("false")}}]}


def data_labels(show=False, units=None, decimals=None):
    if not show:
        return [{"properties": {"show": lit("false")}}]
    p = {"show": lit("true")}
    if units:
        p["labelDisplayUnits"] = lit(units)
    if decimals is not None:
        p["labelPrecision"] = lit(f"{decimals}L")
    return [{"properties": p}]


def chart(st, name, vtype, x, y, w, h, z, title, category, values, sort_by=None, descending=True, labels=None, colours=None,
          dashed=(), legend=False, filters=None, alt=None, horizontal_sort_field=None):
    """Bar, column or line chart: category column, one or more measures, question title."""
    obj = {**axes(categorical=vtype == "lineChart"), "labels": labels or data_labels(False),
           "legend": [{"properties": {"show": lit("true" if legend else "false"), "position": s("Top")}}]}
    if colours:
        obj["dataPoint"] = [{"properties": {"fill": colour(c)}, "selector": {"metadata": f"_Measures.{m}"}} for m, c in zip(values, colours)]
    if vtype == "lineChart":
        obj["lineStyles"] = [{"properties": {"lineChartType": s("smooth"), "strokeWidth": lit("2D")}}] + [
            {"properties": {"lineStyle": s("dashed"), "strokeWidth": lit("2D")}, "selector": {"metadata": f"_Measures.{m}"}} for m in dashed]
    sort_field = sort_by if sort_by else (category if vtype == "lineChart" else measure(values[0]))
    direction = "Ascending" if vtype == "lineChart" else ("Descending" if descending else "Ascending")
    v = {"visualType": vtype,
         "query": {"queryState": {"Category": {"projections": [proj(category)]}, "Y": {"projections": [proj(measure(m)) for m in values]}},
                   "sortDefinition": {"sort": [{"field": sort_field, "direction": direction}], "isDefaultSort": False}},
         "objects": obj, "visualContainerObjects": bare(title, alt or title, st.navy), "drillFilterOtherVisuals": True}
    return container(name, x, y, w, h, z, v, filters)


def matrix(st, name, x, y, w, h, z, title, rows, values, vtype="pivotTable", filters=None, sort_measure=None, bold_totals=False,
           columns=None, sort_field=None, descending=True):
    qs = {"Rows": {"projections": [proj(r) for r in rows]},
          "Values": {"projections": [proj(measure(m), d) for m, d in values]}}
    if columns:
        qs["Columns"] = {"projections": [proj(c) for c in columns]}
    if vtype == "tableEx":
        qs = {"Values": {"projections": [proj(r) for r in rows] + [proj(measure(m), d) for m, d in values]}}
    v = {"visualType": vtype, "query": {"queryState": qs},
         "objects": {k: [{"properties": {"fontSize": lit("9D")}}] for k in ("values", "columnHeaders", "rowHeaders") if not (vtype == "tableEx" and k == "rowHeaders")},
         "visualContainerObjects": bare(title, title, st.navy), "drillFilterOtherVisuals": True}
    if sort_measure or sort_field:
        v["query"]["sortDefinition"] = {"sort": [{"field": sort_field or measure(sort_measure), "direction": "Descending" if descending else "Ascending"}],
                                        "isDefaultSort": False}
    if vtype == "pivotTable":
        v["objects"]["total"] = [{"properties": {"totals": lit("true" if bold_totals else "false")}}]
    return container(name, x, y, w, h, z, v, filters)


def nav_button(st, name, target, x, y, w, h, z, alt, label=None, text_margin=44, active=False):
    """Transparent page-navigation button (visualLink PageNavigation); the label sits on the drawn sidebar."""
    o = {k: [{"properties": {"show": lit("false")}}] for k in ("fill", "outline", "shadow", "glow")}
    o["icon"] = [{"properties": {"shapeType": s("blank")}}]
    o["text"] = [{"properties": {"show": lit("true")}}, {"properties": {
        "text": s(label), "fontColor": colour("#FFFFFF" if active else "#B7C7D3"), "fontSize": lit("11D"), "fontFamily": s("Segoe UI"),
        "bold": lit("false"), "horizontalAlignment": s("left"), "leftMargin": lit(f"{text_margin}L")},
        "selector": {"id": "default"}}] if label else [{"properties": {"show": lit("false")}}]
    vc = bare(alt=alt, navy=st.navy)
    vc["visualLink"] = [{"properties": {"show": lit("true"), "type": s("PageNavigation"), "navigationSection": s(target),
                                        "showDefaultTooltip": lit("false")}}]
    return container(name, x, y, w, h, z, {"visualType": "actionButton", "objects": o, "visualContainerObjects": vc,
                                           "drillFilterOtherVisuals": True})


# ------------------------------------------------------------------ drawn backgrounds

def page_background(png_name, outspace="#E9EDF1"):
    return {"background": [{"properties": {
        "image": {"image": {"name": s(png_name), "url": {"expr": {"ResourcePackageItem": {
            "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": png_name}}}, "scaling": s("Fit")}},
        "transparency": lit("0D")}}],
        "outspace": [{"properties": {"color": colour(outspace), "transparency": lit("0D")}}]}
