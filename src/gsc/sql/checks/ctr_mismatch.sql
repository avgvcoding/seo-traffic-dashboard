-- Rows whose CTR differs from clicks / impressions by more than 0.001,
-- or is not 0 without impressions (division by 0 is NULL, so it needs its own test).
SELECT
    source,
    period,
    item
FROM all_rows
WHERE
    ABS(ctr - CAST(clicks AS REAL) / impressions) > 0.001
    OR (impressions = 0 AND ctr <> 0)
