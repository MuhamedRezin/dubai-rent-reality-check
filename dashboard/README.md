# Dashboard — single page: "Dubai Rent Reality Check"

A Power BI–ready star schema is exported here by `python -m src.build_dashboard`:

- `fact_listing.csv` — 29,959 rows (grain: one listing). `fair_rent_aed` and
  `residual_pct` are **model outputs**; `residual_pct` is in **percent**.
- `dim_community.csv` — 119 communities with `emirate` and `area_tier`.

Relationship: `fact_listing[community_id]` *→ 1* `dim_community[community_id]`.
Measures: [`DAX_measures.md`](DAX_measures.md). The `.pbix` binary can't be
generated from code, so this CSV+DAX pair is the reproducible artefact; the
matplotlib PNGs in [`../charts/`](../charts) are the equivalent visuals.

## Page layout (single page)

**Title bar:** "Dubai Rent Reality Check — where asking rent leaves the
fundamentals" + caveat subtitle *"Asking rents (Bayut, Apr-2024), not contract
rents. Fair rent is modelled."*

**KPI card row (5):**
1. Listings analysed — `[Listings]`
2. Communities covered — `[Communities Analysed]`
3. Median rent/sqft — `[Median Rent per Sqft]`
4. Most over-priced community — `[Most Overpriced Community]`
5. Most under-priced community — `[Most Underpriced Community]`

**Main visual — mispricing bar chart** (the money shot): community on the axis,
`[Median Residual %]` as value, sorted; diverging colour (positive red /
negative blue) via a conditional-formatting rule on the measure. Visual-level
filter `Listings >= 30`.

**Community table:** community, area_tier, `[Median Rent per Sqft]`,
`[Median Residual %]`, `[Listings]`, `[Median Days on Market]` — sortable.

**Slicers (one row, top):** property type (`prop_type`), bedrooms, furnished
(`is_furnished`), area tier (`area_tier`).

**Design:** medians everywhere (rents are skewed); label `fair_rent_aed` and
`residual_pct` as *modelled*; keep the asking-rent caveat visible on the page.
DAX used: `MEDIAN`, `DIVIDE`, `RANKX`, `TOPN`.
