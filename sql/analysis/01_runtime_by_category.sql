-- Run time by violation category, reliable window (ads first shown Nov 2025 - Jul 2026).
-- The ALL row counts each ad once.
WITH base AS (
  SELECT observed_run_days AS run_days, violation_categories
  FROM `cmsc614-removed-ads-514903.gatc_analysis.ad_lifecycle_20261115`
  WHERE valid_duration AND NOT left_censored
    AND first_shown BETWEEN '2025-11-01' AND '2026-07-31')
SELECT IFNULL(vc, 'ALL') AS violation_category,
       COUNT(*) AS ads,
       APPROX_QUANTILES(run_days, 100)[OFFSET(50)] AS median_days,
       ROUND(100*COUNTIF(run_days <= 7)/COUNT(*), 1)  AS pct_le_7,
       ROUND(100*COUNTIF(run_days <= 30)/COUNT(*), 1) AS pct_le_30
FROM base, UNNEST(ARRAY_CONCAT(violation_categories, [CAST(NULL AS STRING)])) AS vc
GROUP BY vc
ORDER BY ads DESC;
