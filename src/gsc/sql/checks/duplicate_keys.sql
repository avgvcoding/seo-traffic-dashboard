-- Rows whose date, query or page appears more than once in a period.
SELECT
    source,
    period,
    item
FROM (
    SELECT
        source,
        period,
        item,
        COUNT(*) OVER (PARTITION BY source, period, item) AS copies
    FROM all_rows
)
WHERE copies > 1;
