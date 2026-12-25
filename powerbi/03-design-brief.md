# 3. Design brief

Follows `powerbi-dashboard/references/look.md` and the reference designs in `powerbi-dashboard/references/designs/` (Sales Performance navy and teal, Sparklink clean SaaS; the blue-accent family). Lessons from `lessons.md` applied: page-navigation buttons instead of the native navigator, drawn card backgrounds with transparent visuals on top, interpolated lines, text boxes taller than their text, question titles.

**Layout (1280 x 720).** Dark sidebar 200 px (brand mark, five page buttons 160 x 38 px, active page a filled accent pill, a two-line note at the bottom), content from x 216. Header title at y 8 and Dropdown slicers at y 10. KPI row: four cards at y 88, 112 px high. Body: two rows of white rounded cards with a soft shadow, 16 px gutters.

**Charts by question.** Statement table for lines against last year; columns for months; horizontal bars for rankings (value labels at the bar end); smooth lines with the prior year dashed for trends; variance bars sorted worst first. No pies, no dual axes, no stock photos.

**KPI cards.** The new Card visual: value, a reference line (prior year or budget) and a change badge, green or red from a measure, with an arrow so colour is never the only signal. Icon tile top right, drawn in the background: trending-up, percent, gauge, piggy-bank, target, receipt, wallet, building, users, calendar.

**Cover.** A dark page. Left: brand mark, the title, one line of purpose and a "How to read" card with three notes. Right: four numbered navigation cards in a 2 x 2 grid, each with an icon, the page name, what it answers and an arrow; a transparent button sits over each card.

**Colour.** One accent (#2563EB from the fallback palette, 5.17 contrast on white), a dark navy sidebar, greys, green and red only for good and bad. Theme in `theme.json`.

**Avoid (look.md section 8).** More than five KPI cards, several highlighted elements, gridline-heavy charts, bars that do not start at zero, default Power BI look.
