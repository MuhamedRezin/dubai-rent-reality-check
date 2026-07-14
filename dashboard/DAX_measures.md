# DAX measures — Dubai Rent Reality Check

Paste these into Power BI (Modeling → New measure) after importing
`fact_listing.csv` and `dim_community.csv` and relating them on `community_id`
(fact *→ 1 dim).

> Note: in the exported `fact_listing.csv`, `residual_pct` is already in **percent**
> (e.g. 25.9 = +25.9%), and `fair_rent_aed` / `residual_pct` are **model outputs** —
> label them as such on the report. Rents are **asking** rents.

```DAX
-- Core counts
Listings = COUNTROWS ( fact_listing )

Communities Analysed =
CALCULATE ( DISTINCTCOUNT ( fact_listing[community_id] ), fact_listing[__keep] )
-- simpler alternative if no keep-flag:
-- Communities Analysed = DISTINCTCOUNT ( fact_listing[community_id] )

-- Median rent / sqft (skew-robust headline)
Median Rent per Sqft = MEDIAN ( fact_listing[rent_per_sqft] )

Median Annual Rent = MEDIAN ( fact_listing[annual_rent_aed] )

-- Mispricing: median residual (already in %)
Median Residual % = MEDIAN ( fact_listing[residual_pct] )

-- Furnished premium (like-for-like is a model output; this is the raw slice)
Median Rent Furnished =
CALCULATE ( MEDIAN ( fact_listing[annual_rent_aed] ), fact_listing[is_furnished] = 1 )

Median Rent Unfurnished =
CALCULATE ( MEDIAN ( fact_listing[annual_rent_aed] ), fact_listing[is_furnished] = 0 )

Furnished Premium % =
DIVIDE ( [Median Rent Furnished], [Median Rent Unfurnished] ) - 1

-- Days on market
Median Days on Market = MEDIAN ( fact_listing[days_on_market] )

-- KPI helpers: most over- / under-priced community in the current filter context
Most Overpriced Community =
VAR t =
    ADDCOLUMNS (
        VALUES ( dim_community[community_name_clean] ),
        "@m", CALCULATE ( MEDIAN ( fact_listing[residual_pct] ) )
    )
RETURN
    MAXX ( TOPN ( 1, t, [@m], DESC ), dim_community[community_name_clean] )

Most Underpriced Community =
VAR t =
    ADDCOLUMNS (
        VALUES ( dim_community[community_name_clean] ),
        "@m", CALCULATE ( MEDIAN ( fact_listing[residual_pct] ) )
    )
RETURN
    MAXX ( TOPN ( 1, t, [@m], ASC ), dim_community[community_name_clean] )

-- Rank for the mispricing bar (RANKX over communities)
Overpriced Rank =
RANKX ( ALLSELECTED ( dim_community[community_name_clean] ), [Median Residual %],, DESC )
```

**Min-listings floor (≥30):** enforce it on visuals with a visual-level filter
`Listings >= 30`, or add a calculated column/flag upstream. This mirrors
`config.MIN_LISTINGS_PER_COMMUNITY` (see DECISIONS § min_listings_per_community).
