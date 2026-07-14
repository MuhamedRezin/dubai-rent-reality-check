-- 04 — Community mispricing  (THE HEADLINE)
-- Each listing carries fair_rent_aed (modelled from physical fundamentals only,
-- community deliberately excluded) and residual_pct = (actual - fair) / fair.
-- Aggregate the residual by community: a positive median means the community
-- consistently asks ABOVE what the bricks justify (a location premium /
-- "overpriced"); negative means BELOW ("hidden value").
--
-- We report the median (skew-robust), the spread (p25..p75), the listing count,
-- and a RANK from most-overpriced (1) to most-underpriced.
-- min listings floor = 30 (see DECISIONS.md § min_listings_per_community).
--
-- NB: residual_pct is a MODEL OUTPUT. A positive residual is a location premium,
-- which may reflect real amenities the physical model can't see (beachfront,
-- views, prestige) — not necessarily "mispricing." See the memo's caveats.
SELECT
    c.community_name_clean                                   AS community,
    c.area_tier,
    COUNT(*)                                                 AS n_listings,
    ROUND(MEDIAN(f.residual_pct) * 100, 1)                   AS median_residual_pct,
    ROUND(QUANTILE_CONT(f.residual_pct, 0.25) * 100, 1)      AS p25_residual_pct,
    ROUND(QUANTILE_CONT(f.residual_pct, 0.75) * 100, 1)      AS p75_residual_pct,
    ROUND(MEDIAN(f.annual_rent_aed))                         AS median_annual_rent_aed,
    ROUND(MEDIAN(f.rent_per_sqft), 1)                        AS median_rent_per_sqft,
    RANK() OVER (ORDER BY MEDIAN(f.residual_pct) DESC)       AS overpriced_rank
FROM fact_listing f
JOIN dim_community c USING (community_id)
GROUP BY c.community_name_clean, c.area_tier
HAVING COUNT(*) >= 30
ORDER BY median_residual_pct DESC;
