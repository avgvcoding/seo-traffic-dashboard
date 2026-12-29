-- Rows with more clicks than impressions.
SELECT
    source,
    period,
    item
FROM all_rows
WHERE clicks > impressions
