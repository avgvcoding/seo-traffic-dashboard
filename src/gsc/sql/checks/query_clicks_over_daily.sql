-- Periods where the queries add up to more clicks than the daily totals.
WITH q AS (
    SELECT
        period,
        SUM(clicks) AS clicks
    FROM queries
    GROUP BY period
),

d AS (
    SELECT
        period,
        SUM(clicks) AS clicks
    FROM daily
    GROUP BY period
)

SELECT
    q.period,
    q.clicks AS query_clicks,
    d.clicks AS daily_clicks
FROM q
LEFT JOIN d
    ON q.period = d.period
WHERE q.clicks > COALESCE(d.clicks, 0);
