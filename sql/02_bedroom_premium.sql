-- 02 — Bedroom premium
-- What does each additional bedroom do to rent? Two views:
--   * median annual rent by bed count (rises with beds — you get more)
--   * median rent PER SQFT by bed count (typically FALLS — economies of scale:
--     a 3BR is bigger, but you pay less per square foot than a studio/1BR)
-- The area-CONTROLLED bedroom effect (+~22% per bed holding size fixed) comes
-- from the fair-rent model coefficient; this SQL shows the raw market picture
-- that motivates it. Studios are Beds = 0.
SELECT
    f.bedrooms,
    COUNT(*)                                  AS n_listings,
    ROUND(MEDIAN(f.area_sqft))                AS median_area_sqft,
    ROUND(MEDIAN(f.annual_rent_aed))          AS median_annual_rent_aed,
    ROUND(MEDIAN(f.rent_per_sqft), 1)         AS median_rent_per_sqft
FROM fact_listing f
GROUP BY f.bedrooms
HAVING COUNT(*) >= 30      -- ignore very rare bed counts (9-12 BR)
ORDER BY f.bedrooms;
