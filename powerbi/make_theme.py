"""Stage S4 of the hub: brand.json -> Power BI theme JSON, deterministically.

Usage:  python make_theme.py <brand.json> <out theme.json> [--name "ClientTheme"]
Colours come from the brand palette; type sizes and container styles are Omar's (look.md): Segoe UI, 28 pt callout,
12 pt titles, page colour from brand.json, status colours as colour-blind-aware good/bad/neutral.
"""
import json, pathlib, sys


def main(brand, out, name="OmarTheme"):
    b = json.load(open(brand, encoding="utf-8"))

    def solid(c):
        return {"solid": {"color": c}}

    theme = {
        "name": name,
        "dataColors": b["data_colors"] + [b["good"], b["bad"]][: max(0, 8 - len(b["data_colors"]))],
        "background": "#FFFFFF", "foreground": b["text"], "tableAccent": b["accent"],
        "good": b["good"], "neutral": b["neutral"], "bad": b["bad"],
        "maximum": b["accent"], "center": "#E8EEF2", "minimum": "#C9D3DC", "null": "#C9D3DC",
        "textClasses": {
            "callout": {"fontSize": 28, "fontFace": "Segoe UI Semibold", "color": b["text"]},
            "title": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": b["text"]},
            "header": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": b["text"]},
            "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": b["muted"]}},
        "visualStyles": {
            "*": {"*": {
                "background": [{"show": True, "color": solid("#FFFFFF"), "transparency": 0}],
                "border": [{"show": True, "color": solid("#E3E8EE"), "radius": 12}],
                "dropShadow": [{"show": False}],
                "title": [{"show": False, "fontColor": solid(b["text"]), "fontSize": 12, "fontFamily": "Segoe UI Semibold", "alignment": "left"}],
                "visualHeader": [{"show": False}]}},
            "page": {"*": {"background": [{"color": solid(b["page"]), "transparency": 0}]}}}}
    pathlib.Path(out).write_text(json.dumps(theme, indent=2), encoding="utf-8")
    print("theme written:", out, "accent", b["accent"])


if __name__ == "__main__":
    a = sys.argv[1:]
    nm = "OmarTheme"
    if "--name" in a:
        nm = a[a.index("--name") + 1]
        a = [x for x in a if x not in ("--name", nm)]
    main(a[0], a[1], nm)
