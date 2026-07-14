-- 01 — Rent-per-sqft league table (descriptive baseline, NOT the headline)
-- Median rent/sqft by community. Rents are right-skewed, so we use the MEDIAN,
-- not the mean. This orients the reader; the mispricing story (04) is the point.
--
-- min listings floor = 30  (see DECISIONS.md § min_listings_per_community)
SELECT
    c.community_name_clean                              AS community,
    c.area_tier,
    COUNT(*)                                            AS n_listings,
    ROUND(MEDIAN(f.rent_per_sqft), 1)                   AS median_rent_per_sqft,
    ROUND(MEDIAN(f.annual_rent_aed))                    AS median_annual_rent_aed,
    ROUND(QUANTILE_CONT(f.rent_per_sqft, 0.25), 1)      AS p25_rent_per_sqft,
    ROUND(QUANTILE_CONT(f.rent_per_sqft, 0.75), 1)      AS p75_rent_per_sqft
FROM fact_listing f
JOIN dim_community c USING (community_id)
GROUP BY c.community_name_clean, c.area_tier
HAVING COUNT(*) >= 30
ORDER BY median_rent_per_sqft DESC;
