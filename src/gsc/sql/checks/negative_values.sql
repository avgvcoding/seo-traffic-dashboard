-- Rows with negative clicks or impressions.
SELECT
    source,
    period,
    item
FROM all_rows
WHERE clicks < 0 OR impressions < 0
