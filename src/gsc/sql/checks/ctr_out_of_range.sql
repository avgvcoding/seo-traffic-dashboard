-- Rows with a CTR outside 0 to 1.
SELECT
    source,
    period,
    item
FROM all_rows
WHERE ctr < 0 OR ctr > 1
