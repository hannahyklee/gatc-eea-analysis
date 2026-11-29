-- Run time by violation category and use of automated means, reliable window.
-- Each ad is assigned to one group: automated only, not automated only, or both
-- (its removal was recorded differently in different regions).
WITH base AS (
  SELECT creative_page_url, observed_run_days AS run_days, violation_categories
  FROM `cmsc614-removed-ads-514903.gatc_analysis.ad_lifecycle_20261115`
  WHERE valid_duration AND NOT left_censored
    AND first_shown BETWEEN '2025-11-01' AND '2026-07-31'),
auto AS (
  SELECT creative_page_url,
         CASE WHEN LOGICAL_AND(d.use_of_automated_means) THEN 'automated only'
              WHEN NOT LOGICAL_OR(d.use_of_automated_means) THEN 'not automated only'
              ELSE 'both' END AS review
  FROM `cmsc614-removed-ads-514903.gatc.removed_creative_stats_20261115`, UNNEST(disapproval) AS d
  GROUP BY creative_page_url)
SELECT vc AS violation_category, a.review,
       COUNT(*) AS ads,
       APPROX_QUANTILES(run_days, 100)[OFFSET(50)] AS median_days,
       ROUND(100*COUNTIF(run_days <= 7)/COUNT(*), 1)  AS pct_le_7,
       ROUND(100*COUNTIF(run_days <= 30)/COUNT(*), 1) AS pct_le_30
FROM base JOIN auto a USING (creative_page_url),
     UNNEST(violation_categories) AS vc
GROUP BY 1, 2
ORDER BY 1, 2;
