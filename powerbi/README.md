# Power BI build pack

Open `pnl-budget.pbip` in Power BI Desktop. The project is written by `build_pbip.py`; edit the specs, then rebuild, rather than editing the generated JSON by hand.

| File | What it holds |
|---|---|
| `00-brief.md`, `00-page-plan.md` | audience, questions, KPIs, page plan |
| `01-power-query.md` | the Power Query for each table (generated) |
| `02-model.md` | grain, relationships, hierarchies, second-fact check, columns with descriptions (generated) |
| `03-measures.dax` | all 121 measures with descriptions (generated from `measures.py`) |
| `03-design-brief.md`, `theme.json`, `brand/brand.json` | look and palette |
| `04-pages.md` | the visuals on each page and their fields (generated) |
| `06-checks.md` | the numbers every card and table must show (generated from the data) |
| `build_pbip.py`, `pbip_lib.py`, `measures.py`, `pil_render.py`, `diagram.py` | the builder, the background drawing (Pillow) and the model diagram |
| `baseline.json` | headline figures captured before the model was normalized; `python analysis/baseline.py` compares the current tables with it |
| `icons/` | Lucide icons used in the backgrounds (ISC licence) |
| `pnl-budget.pbip`, `.Report`, `.SemanticModel` | the project; the background PNG files are in `pnl-budget.Report/StaticResources/RegisteredResources/` |

## First open

1. Open `pnl-budget.pbip`. If asked, allow the CSV files in `output/` to be read.
2. Check the parameter `OutputFolder` (Transform data) holds the full path of `output\`, with a closing backslash. Refresh.
3. Compare each page with `06-checks.md`.

## To change something

| To change | Edit |
|---|---|
| a measure | `measures.py`, then `python powerbi/build_pbip.py` |
| a colour | `brand/brand.json`, then rebuild (theme and backgrounds follow) |
| the default year | `config/project.json` (`report.default_year`) |
| a visual's position | the page block in `build_pbip.py` |
| the data rules (sign, months, sections) | `analysis/prepare.py` and `config/project.json` |

## Design choices

Dark sidebar and white rounded cards drawn into each page background; visuals sit on the cards without their own box. One accent colour (#2563EB), greys, green and red only for good and bad. Interpolated lines, the prior year dashed. Every chart title is a question. Costs are negative so subtotals add; bars of cost use a positive cost measure.
