-- BigQuery Standard SQL; location US. Read-only.
-- Historical comparison ran 2026-11-30 against the public table last updated 2026-11-25.
-- The public comparison table is mutable; rerunning now may produce different values.

-- 2. Compare IDs by age in 30-day bins at the baseline date.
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
  30 * DIV(DATE_DIFF(DATE '2026-11-15', b.last_shown, DAY), 30)
    AS age_bin_start_days,
  COUNT(*) AS baseline_ads,
  COUNTIF(c.creative_page_url IS NULL) AS missing_ads,
  ROUND(100 * SAFE_DIVIDE(COUNTIF(c.creative_page_url IS NULL), COUNT(*)), 3)
    AS missing_pct
FROM baseline AS b
LEFT JOIN current_public AS c USING (creative_page_url)
WHERE b.last_shown IS NOT NULL
  AND DATE_DIFF(DATE '2026-11-15', b.last_shown, DAY) BETWEEN 180 AND 540
GROUP BY 1
ORDER BY 1;
