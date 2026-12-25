"""Star-schema diagram and Model-view layout, both drawn from the TABLES and REL lists of build_pbip.py.

write_diagram() writes docs/star-schema.drawio.svg: an SVG that GitHub shows as an image, with the draw.io source in its `content`
attribute so app.diagrams.net can edit it. Visible shapes and draw.io cells come from the same cell list.
write_layout() writes diagramLayout.json so Power BI Desktop opens Model view with the fact in the middle and the dimensions around it.
"""
import html
import json
from pathlib import Path

from PIL import ImageFont

from pbip_lib import guid

W, G, FACT_W, HEAD, ROW = 250, 70, 480, 36, 20
PAL = {"Fact": ("#DAE8FC", "#6C8EBF"), "Dimension": ("#D5E8D4", "#82B366"), "Disconnected axis": ("#F5F5F5", "#666666"),
       "Measures": ("#E1D5E7", "#9673A6")}
INK, MUTED, LINE = "#0B1220", "#475569", "#475569"
TYPES = {"int64": "int", "string": "text", "dateTime": "date", "double": "decimal", "boolean": "bool"}
FONT = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 13)

# top-left corner of every table; the row of the fact is the middle row
X = {"Account": 680, "Profit and Loss": 1000, "Organization": 1550}
MID_Y, TOP_Y, LOW_Y = 500, 100, 750


def _cols(t):
    return t["columns"]


def _height(t):
    return HEAD + ROW * len(_cols(t)) + 8


def _pos(t):
    n, h = t["name"], _height(t)
    if n in X:
        return X[n], MID_Y - h // 2
    cx = X["Profit and Loss"] + FACT_W // 2
    return {"Date": (cx - W // 2, TOP_Y), "Scenario": (X["Profit and Loss"] + 10, LOW_Y), "Department": (X["Profit and Loss"] + 10 + W + 10, LOW_Y),
            "Statement Line": (40, LOW_Y), "_Measures": (360, LOW_Y)}[n]


def _width(t):
    return FACT_W if t["name"] == "Profit and Loss" else W


def write_diagram(tables, rels, rows, out):
    by = {t["name"]: t for t in tables}
    fk = {(f_t, f_c) for f_t, f_c, _, _ in rels}
    cells, svg = [], []
    for i, t in enumerate(tables):
        x, y = _pos(t)
        w, h = _width(t), _height(t)
        fill, stroke = PAL[t["role"]]
        dash = "dashed=1;" if t["role"] == "Disconnected axis" else ""
        n_rows = rows.get(t["name"])
        head = html.escape(t["name"]) + (f' <font style="font-size:11px;font-weight:normal">{n_rows:,} rows</font>' if n_rows else "")
        tid = f"t{i}"
        cells.append(f'<mxCell id="{tid}" value="{html.escape(head, quote=True)}" style="swimlane;fontStyle=1;startSize={HEAD};fillColor={fill};strokeColor={stroke};{dash}'
                     f'fontColor={INK};fontFamily=Segoe UI;fontSize=14;html=1;collapsible=0;" vertex="1" parent="1">'
                     f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.5"'
                   + (' stroke-dasharray="6 4"' if dash else "") + "/>"
                   f'<path d="M{x} {y + HEAD}V{y + 6}a6 6 0 0 1 6 -6H{x + w - 6}a6 6 0 0 1 6 6V{y + HEAD}Z" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
                   f'<text x="{x + 10}" y="{y + 23}" font-family="Segoe UI" font-size="14" font-weight="bold" fill="{INK}">{html.escape(t["name"])}</text>')
        if n_rows:
            tw = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14).getlength(t["name"])
            svg.append(f'<text x="{x + 10 + tw + 8}" y="{y + 23}" font-family="Segoe UI" font-size="11" fill="{MUTED}">{n_rows:,} rows</text>')
        for j, c in enumerate(_cols(t)):
            if t["name"] == "_Measures":
                label, kind, typ = f"{len(tables[-1].get('measures', []))} measures", "", ""
            else:
                kind = "PK" if c.get("key") else "FK" if (t["name"], c["name"]) in fk else ""
                label, typ = c["name"], TYPES[c["dtype"]]
            ry = y + HEAD + ROW * j + 4
            hid = c.get("hidden") and t["name"] != "_Measures"
            colour = MUTED if hid else INK
            assert 36 + FONT.getlength(label) + FONT.getlength(typ) + 16 < w, (t["name"], label)
            style = "italic" if hid else "normal"
            svg.append(f'<text x="{x + 8}" y="{ry + 14}" font-family="Segoe UI" font-size="11" font-weight="bold" fill="{stroke}">{kind}</text>'
                       f'<text x="{x + 36}" y="{ry + 14}" font-family="Segoe UI" font-size="13" font-style="{style}" fill="{colour}">{html.escape(label)}</text>'
                       f'<text x="{x + w - 8}" y="{ry + 14}" font-family="Segoe UI" font-size="12" text-anchor="end" fill="{MUTED}">{typ}</text>')
            cells.append(f'<mxCell id="{tid}r{j}.n" value="{html.escape((kind + "  " if kind else "") + label)}" style="text;align=left;verticalAlign=middle;'
                         f'fontFamily=Segoe UI;fontSize=13;fontColor={colour};fontStyle={2 if hid else 0};html=1;spacingLeft=6;" vertex="1" parent="{tid}">'
                         f'<mxGeometry x="0" y="{HEAD + ROW * j + 4}" width="{w - 60}" height="{ROW}" as="geometry"/></mxCell>')
            cells.append(f'<mxCell id="{tid}r{j}.t" value="{typ}" style="text;align=right;verticalAlign=middle;fontFamily=Segoe UI;fontSize=12;'
                         f'fontColor={MUTED};html=1;spacingRight=6;" vertex="1" parent="{tid}">'
                         f'<mxGeometry x="{w - 60}" y="{HEAD + ROW * j + 4}" width="60" height="{ROW}" as="geometry"/></mxCell>')
    ids = {t["name"]: f"t{i}" for i, t in enumerate(tables)}
    for k, (f_t, _, t_t, _) in enumerate(rels):
        (fx, fy), (tx, ty) = _pos(by[f_t]), _pos(by[t_t])
        fw, fh, tw_, th = _width(by[f_t]), _height(by[f_t]), _width(by[t_t]), _height(by[t_t])
        if abs((fy + fh / 2) - (ty + th / 2)) < 1:  # same row: straight horizontal line, side to side
            left = fx < tx
            x1, x2 = (fx + fw, tx) if left else (fx, tx + tw_)
            y1 = y2 = fy + fh / 2
            ex, ey, nx, ny = (1, .5, 0, .5) if left else (0, .5, 1, .5)
        else:  # vertical line between a top or bottom edge and the facing edge
            cx = (max(fx, tx) + min(fx + fw, tx + tw_)) / 2  # middle of the overlap of the two boxes
            x1 = x2 = cx
            down = ty > fy
            y1, y2 = (fy + fh, ty) if down else (fy, ty + th)
            ex, ey, nx, ny = (cx - fx) / fw, 1 if down else 0, (cx - tx) / tw_, 0 if down else 1
        cells.append(f'<mxCell id="e{k}" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;startArrow=ERmany;endArrow=ERmandOne;startFill=0;endFill=0;'
                     f'strokeColor={LINE};strokeWidth=1.5;exitX={ex};exitY={ey};entryX={nx};entryY={ny};exitPerimeter=0;entryPerimeter=0;'
                     f'exitDx=0;exitDy=0;entryDx=0;entryDy=0;" edge="1" parent="1" source="{ids[f_t]}" target="{ids[t_t]}">'
                     f'<mxGeometry relative="1" as="geometry"/></mxCell>')
        # crow's foot at the many end (start), bar at the one end (end)
        horiz = y1 == y2
        sgn = (1 if x2 > x1 else -1) if horiz else (1 if y2 > y1 else -1)
        svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{LINE}" stroke-width="1.5"/>')
        if horiz:
            svg.append(f'<path d="M{x1 + sgn * 12} {y1}L{x1} {y1 - 7}M{x1 + sgn * 12} {y1}L{x1} {y1 + 7}M{x1 + sgn * 12} {y1}L{x1} {y1}" stroke="{LINE}" stroke-width="1.5" fill="none"/>'
                       f'<path d="M{x2 - sgn * 10} {y2 - 7}V{y2 + 7}M{x2 - sgn * 15} {y2 - 7}V{y2 + 7}" stroke="{LINE}" stroke-width="1.5"/>')
        else:
            svg.append(f'<path d="M{x1} {y1 + sgn * 12}L{x1 - 7} {y1}M{x1} {y1 + sgn * 12}L{x1 + 7} {y1}M{x1} {y1 + sgn * 12}L{x1} {y1}" stroke="{LINE}" stroke-width="1.5" fill="none"/>'
                       f'<path d="M{x2 - 7} {y2 - sgn * 10}H{x2 + 7}M{x2 - 7} {y2 - sgn * 15}H{x2 + 7}" stroke="{LINE}" stroke-width="1.5"/>')
    width, height = X["Organization"] + W + 40, LOW_Y + 150
    title = "Star Schema (semantic model)"
    key = ("Blue = fact, green = dimension, grey dashed = disconnected axis, purple = measures. Crow's foot = many, bar = one. "
           "Italic grey = hidden column.")
    cells.append(f'<mxCell id="title" value="{html.escape(title)}" style="text;fontSize=26;fontStyle=1;fontFamily=Segoe UI;fontColor={INK};html=1;align=left;" '
                 f'vertex="1" parent="1"><mxGeometry x="40" y="14" width="900" height="36" as="geometry"/></mxCell>')
    cells.append(f'<mxCell id="key" value="{html.escape(key)}" style="text;fontSize=13;fontFamily=Segoe UI;fontColor={MUTED};html=1;align=left;" '
                 f'vertex="1" parent="1"><mxGeometry x="40" y="52" width="2000" height="24" as="geometry"/></mxCell>')
    mx = (f'<mxfile host="app.diagrams.net"><diagram name="Star schema" id="star"><mxGraphModel dx="0" dy="0" grid="0" gridSize="10" guides="1" '
          f'tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1" pageWidth="{width}" pageHeight="{height}" math="0" shadow="0">'
          f'<root><mxCell id="0"/><mxCell id="1" parent="0"/>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>')
    top = 0
    out_svg = (f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="{width}" height="{height - top}" viewBox="0 {top} {width} {height - top}" '
               f'content="{html.escape(mx, quote=True)}"><rect x="0" y="{top}" width="{width}" height="{height - top}" fill="#FFFFFF"/>'
               f'<text x="40" y="40" font-family="Segoe UI" font-size="26" font-weight="bold" fill="{INK}">{html.escape(title)}</text>'
               f'<text x="40" y="68" font-family="Segoe UI" font-size="13" fill="{MUTED}">{html.escape(key)}</text>{"".join(svg)}</svg>')
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(out_svg, encoding="utf-8")


def write_layout(tables, out):
    """Model view: same arrangement as the diagram (fact in the middle, dimensions around it), stretched to Desktop's box sizes."""
    nodes = []
    for i, t in enumerate(tables):
        x, y = _pos(t)
        nodes.append({"location": {"x": round(x * 0.92, 1), "y": round(y * 1.5, 1)}, "nodeIndex": t["name"], "nodeLineageTag": guid(t["name"]),
                      "size": {"height": 64 + 26 * len(_cols(t)), "width": 234}, "zIndex": i + 1})
    layout = {"version": "1.1.0", "diagrams": [{"ordinal": 0, "scrollPosition": {"x": 0, "y": 0}, "nodes": nodes, "name": "All tables", "zoomValue": 50,
                                                  "pinKeyFieldsToTop": False, "showExtraHeaderInfo": False, "hideKeyFieldsWhenCollapsed": False,
                                                  "tablesLocked": False}],
              "selectedDiagram": "All tables", "defaultDiagram": "All tables"}
    Path(out).write_text(json.dumps(layout, indent=2), encoding="utf-8")
