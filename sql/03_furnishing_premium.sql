-- 03 — Furnishing premium by community
-- The real AED and % premium for furnished vs unfurnished, per community.
-- Only communities with at least 15 of EACH so the ratio is not one listing.
-- premium_pct = furnished median / unfurnished median - 1.
WITH by_furn AS (
    SELECT
        c.community_name_clean AS community,
        c.area_tier,
        f.is_furnished,
        COUNT(*)                       AS n,
        MEDIAN(f.annual_rent_aed)      AS med_rent,
        MEDIAN(f.rent_per_sqft)        AS med_rps
    FROM fact_listing f
    JOIN dim_community c USING (community_id)
    GROUP BY c.community_name_clean, c.area_tier, f.is_furnished
),
pivoted AS (
    SELECT
        community,
        area_tier,
        MAX(CASE WHEN is_furnished = 1 THEN n END)        AS n_furnished,
        MAX(CASE WHEN is_furnished = 0 THEN n END)        AS n_unfurnished,
        MAX(CASE WHEN is_furnished = 1 THEN med_rent END) AS furnished_med_rent,
        MAX(CASE WHEN is_furnished = 0 THEN med_rent END) AS unfurnished_med_rent
    FROM by_furn
    GROUP BY community, area_tier
)
SELECT
    community,
    area_tier,
    n_furnished,
    n_unfurnished,
    ROUND(furnished_med_rent)   AS furnished_med_rent,
    ROUND(unfurnished_med_rent) AS unfurnished_med_rent,
    ROUND(furnished_med_rent - unfurnished_med_rent)                       AS premium_aed,
    ROUND((furnished_med_rent / unfurnished_med_rent - 1) * 100, 1)        AS premium_pct
FROM pivoted
WHERE n_furnished >= 15 AND n_unfurnished >= 15
ORDER BY premium_pct DESC;
