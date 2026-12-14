-- BigQuery Standard SQL; location US. Read-only.
-- Historical comparison ran 2026-11-30 against the public table last updated 2026-11-25.
-- The public comparison table is mutable; rerunning now may produce different values.

-- 3. Locate the boundary day by day. The age is measured from the public
-- table's modification date, not from the day this query is run.
WITH baseline AS (
  SELECT
    creative_page_url,
    (SELECT MAX(SAFE_CAST(r.last_shown AS DATE))
     FROM UNNEST(region_stats) AS r) AS last_shown
  FROM `cmsc614-removed-ads-514903.gatc.removed_creative_stats_20261115`
), current_public AS (
  SELECT DISTINCT creative_page_url
  FROM `bigquery-public-data.google_ads_transparency_center.removed_creative_stats`
)
SELECT
  b.last_shown,
  DATE_DIFF(DATE '2026-11-25', b.last_shown, DAY)
    AS age_at_current_update_days,
  COUNT(*) AS baseline_ads,
  COUNTIF(c.creative_page_url IS NULL) AS missing_ads,
  ROUND(100 * SAFE_DIVIDE(COUNTIF(c.creative_page_url IS NULL), COUNT(*)), 3)
    AS missing_pct
FROM baseline AS b
LEFT JOIN current_public AS c USING (creative_page_url)
WHERE b.last_shown BETWEEN DATE '2025-11-10' AND DATE '2025-12-10'
GROUP BY 1, 2
ORDER BY 1;
