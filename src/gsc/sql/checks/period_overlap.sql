-- The current period must start after the previous one ends (else overlapping or swapped).
SELECT
    c.first_date,
    p.last_date
FROM (
    SELECT MIN(date) AS first_date
    FROM daily
    WHERE period = 'current'
) AS c,
    (
        SELECT MAX(date) AS last_date
        FROM daily
        WHERE period = 'previous'
    ) AS p
WHERE c.first_date <= p.last_date;
