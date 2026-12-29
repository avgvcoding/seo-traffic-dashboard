-- Days followed, within a period, by the same day again or by a later day than the next one.
SELECT
    period,
    date,
    next_date
FROM (
    SELECT
        period,
        date,
        LEAD(date) OVER (PARTITION BY period ORDER BY date) AS next_date
    FROM daily
)
WHERE JULIANDAY(next_date) - JULIANDAY(date) <> 1;
