-- 05 — Days on market vs mispricing  (independent corroboration)
-- Hypothesis: overpriced listings sit on the market longer. days_on_market is
-- derived from a totally different field (listing age) than the rent model, so
-- if it agrees with the residual it is real corroboration, not circularity.
--
-- Two cuts:
--   A) overall correlation between residual_pct and days_on_market
--   B) median days_on_market by residual band (under/fair/over-priced)
-- If overpriced listings do NOT sit longer, we report that honestly.

-- A) correlation (single row)
SELECT
    'correlation'                              AS metric,
    ROUND(CORR(f.residual_pct, f.days_on_market), 3) AS residual_vs_dom_corr,
    COUNT(*)                                   AS n
FROM fact_listing f

UNION ALL

-- B) median days on market by residual band
SELECT
    CASE
        WHEN f.residual_pct >  0.10 THEN 'band_3_overpriced_gt_+10%'
        WHEN f.residual_pct < -0.10 THEN 'band_1_underpriced_lt_-10%'
        ELSE                             'band_2_near_fair_+-10%'
    END                                        AS metric,
    ROUND(MEDIAN(f.days_on_market), 1)         AS residual_vs_dom_corr,  -- reused col: median DoM
    COUNT(*)                                   AS n
FROM fact_listing f
GROUP BY 1
ORDER BY metric;
