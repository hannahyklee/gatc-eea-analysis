-- Executed in BigQuery on 2026-12-01, location US.
-- Direct standardization to the first-shown-month mix of all eligible ads.
WITH population AS (
  SELECT
    creative_page_url,
    DATE_TRUNC(first_shown, MONTH) AS start_month,
    observed_run_days
  FROM `cmsc614-removed-ads-514903.gatc_analysis.ad_lifecycle_20261115`
  WHERE first_shown BETWEEN DATE '2025-11-01' AND DATE '2026-07-31'
    AND valid_duration
    AND NOT left_censored
), weights AS (
  SELECT start_month, COUNT(*) AS all_ads
  FROM population
  GROUP BY 1
), reasons AS (
  SELECT DISTINCT
    creative_page_url,
    d.removal_reason AS reason
  FROM `cmsc614-removed-ads-514903.gatc.removed_creative_stats_20261115`,
    UNNEST(disapproval) AS d
  WHERE d.removal_reason IN (
    'Account suspension', 'Misrepresentation', 'Abusing the ad network'
  )
), monthly AS (
  SELECT
    r.reason,
    p.start_month,
    COUNT(*) AS ads,
    COUNTIF(p.observed_run_days <= 7) AS short7,
    COUNTIF(p.observed_run_days <= 30) AS short30
  FROM population AS p
  JOIN reasons AS r USING (creative_page_url)
  GROUP BY 1, 2
)
SELECT
  m.reason,
  SUM(m.ads) AS ads,
  COUNT(*) AS months,
  ROUND(100 * SAFE_DIVIDE(SUM(m.short7), SUM(m.ads)), 2) AS crude_7_pct,
  ROUND(100 * SUM(SAFE_DIVIDE(m.short7, m.ads) * w.all_ads)
    / SUM(w.all_ads), 2) AS standardized_7_pct,
  ROUND(100 * SAFE_DIVIDE(SUM(m.short30), SUM(m.ads)), 2) AS crude_30_pct,
  ROUND(100 * SUM(SAFE_DIVIDE(m.short30, m.ads) * w.all_ads)
    / SUM(w.all_ads), 2) AS standardized_30_pct
FROM monthly AS m
JOIN weights AS w USING (start_month)
GROUP BY 1
ORDER BY 1;
