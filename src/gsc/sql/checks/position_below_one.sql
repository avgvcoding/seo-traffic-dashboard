-- Rows that were shown but have a position better than first.
SELECT
    source,
    period,
    item
FROM all_rows
WHERE impressions > 0 AND position < 1
