-- Ads at each run time (1-60 days) by violation category, reliable window.
SELECT observed_run_days AS run_days,
       vc AS violation_category,
       COUNT(*) AS ads
FROM `cmsc614-removed-ads-514903.gatc_analysis.ad_lifecycle_20261115`, UNNEST(violation_categories) AS vc
WHERE valid_duration AND NOT left_censored
  AND first_shown BETWEEN '2025-11-01' AND '2026-07-31'
  AND observed_run_days <= 60
GROUP BY 1, 2
ORDER BY 1, 2;
