-- No NOT NULL or UNIQUE constraints: bad rows must load so the checks can report them.
CREATE TABLE daily (
    period TEXT, date TEXT, clicks INTEGER, impressions INTEGER, ctr REAL, position REAL
);
CREATE TABLE queries (
    period TEXT, query TEXT, clicks INTEGER, impressions INTEGER, ctr REAL, position REAL
);
CREATE TABLE pages (
    period TEXT, page TEXT, clicks INTEGER, impressions INTEGER, ctr REAL, position REAL
);
-- The three tables as one, so each row check is written once. item is the date, query or page.
CREATE VIEW all_rows AS
SELECT
    'daily' AS source,
    rowid AS row_id,
    period,
    date AS item,
    clicks,
    impressions,
    ctr,
    position
FROM daily
UNION ALL
SELECT
    'queries' AS source,
    rowid AS row_id,
    period,
    query AS item,
    clicks,
    impressions,
    ctr,
    position
FROM queries
UNION ALL
SELECT
    'pages' AS source,
    rowid AS row_id,
    period,
    page AS item,
    clicks,
    impressions,
    ctr,
    position
FROM pages;
