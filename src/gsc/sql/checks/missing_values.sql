-- Rows with an empty or NULL value.
SELECT
    source,
    period,
    item
FROM all_rows
WHERE
    COALESCE(item, '') = ''
    OR clicks IS NULL OR impressions IS NULL OR ctr IS NULL OR position IS NULL
