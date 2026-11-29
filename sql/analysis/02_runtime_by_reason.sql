-- Run time by removal reason, full table and reliable window.
-- Reasons come from the raw frozen table, joined on creative_page_url.
WITH base AS (
  SELECT creative_page_url, observed_run_days AS run_days, first_shown
  FROM `cmsc614-removed-ads-514903.gatc_analysis.ad_lifecycle_20261115`
  WHERE valid_duration AND NOT left_censored),
reasons AS (
  SELECT DISTINCT creative_page_url, d.removal_reason
  FROM `cmsc614-removed-ads-514903.gatc.removed_creative_stats_20261115`, UNNEST(disapproval) AS d),
both AS (
  SELECT 'full' AS sample, * FROM base
  UNION ALL
  SELECT 'window', * FROM base WHERE first_shown BETWEEN '2025-11-01' AND '2026-07-31')
SELECT sample, r.removal_reason,
       COUNT(*) AS ads,
       APPROX_QUANTILES(run_days, 100)[OFFSET(50)] AS median_days,
       ROUND(100*COUNTIF(run_days <= 7)/COUNT(*), 1)  AS pct_le_7,
       ROUND(100*COUNTIF(run_days <= 30)/COUNT(*), 1) AS pct_le_30
FROM both JOIN reasons r USING (creative_page_url)
GROUP BY 1, 2 HAVING ads >= 1000
ORDER BY removal_reason, sample;
