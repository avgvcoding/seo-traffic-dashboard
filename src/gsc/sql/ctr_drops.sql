-- SQL version of gsc.drops.ctr_drops. :source is 'pages' or 'queries'.
SELECT
    c.item,
    c.impressions,
    p.ctr AS prev_ctr,
    c.ctr,
    c.position - p.position AS position_change,
    (p.ctr - c.ctr) * c.impressions AS clicks_lost
FROM all_rows AS c
INNER JOIN all_rows AS p ON c.source = p.source AND c.item = p.item AND p.period = 'previous'
WHERE
    c.source = :source
    AND c.period = 'current'
    AND c.impressions >= :min_impressions
    AND p.impressions >= :min_impressions
    AND c.ctr < p.ctr
ORDER BY clicks_lost DESC, c.row_id ASC;
