-- Run in BigQuery Studio with project cmsc614-ads and location US.
-- Read-only query; it does not create or modify a table.
-- Frozen analysis cutoff: 2026-11-28, matching the paper's snapshot period.
-- Each ad appears once in Overall. Ads with multiple removal reasons appear
-- once in each applicable reason row, so reason counts can sum above Overall.

WITH target_ads AS (
  SELECT
    r.creative_id,
    r.first_shown,
    r.last_shown,
    r.first_seen_removed_date,
    ARRAY(
      SELECT DISTINCT d.removal_reason
      FROM UNNEST(r.disapproval) AS d
      WHERE d.removal_reason IS NOT NULL
      ORDER BY d.removal_reason
    ) AS removal_reasons
  FROM `cmsc614-ads.gatc.removed_log` AS r
  WHERE r.is_baseline = FALSE
    AND r.first_shown >= DATE '2026-11-11'
    AND r.first_seen_removed_date <= DATE '2026-11-28'
    AND NOT EXISTS (
      SELECT 1
      FROM `cmsc614-ads.gatc.cohort` AS c
      WHERE c.creative_id = r.creative_id
        AND c.first_observed_date <= DATE '2026-11-28'
    )
),
per_ad AS (
  SELECT
    creative_id,
    removal_reasons,
    IF(
      first_shown IS NOT NULL AND last_shown >= first_shown,
      DATE_DIFF(last_shown, first_shown, DAY) + 1,
      NULL
    ) AS observed_run_days,
    IF(
      first_seen_removed_date IS NOT NULL AND last_shown IS NOT NULL,
      DATE_DIFF(first_seen_removed_date, last_shown, DAY),
      NULL
    ) AS listing_delay_days
  FROM target_ads
),
labeled AS (
  SELECT
    'Overall' AS removal_reason,
    creative_id,
    observed_run_days,
    listing_delay_days
  FROM per_ad

  UNION ALL

  SELECT
    reason AS removal_reason,
    creative_id,
    observed_run_days,
    listing_delay_days
  FROM per_ad,
  UNNEST(
    IF(
      ARRAY_LENGTH(removal_reasons) = 0,
      ['No reason recorded'],
      removal_reasons
    )
  ) AS reason
),
summary AS (
  SELECT DISTINCT
    removal_reason,
    COUNT(*) OVER (PARTITION BY removal_reason) AS ad_count,
    COUNT(observed_run_days) OVER (PARTITION BY removal_reason) AS valid_run_count,
    COUNT(listing_delay_days) OVER (PARTITION BY removal_reason) AS valid_delay_count,
    PERCENTILE_CONT(CAST(observed_run_days AS FLOAT64), 0.25)
      OVER (PARTITION BY removal_reason) AS run_q1_days,
    PERCENTILE_CONT(CAST(observed_run_days AS FLOAT64), 0.50)
      OVER (PARTITION BY removal_reason) AS run_median_days,
    PERCENTILE_CONT(CAST(observed_run_days AS FLOAT64), 0.75)
      OVER (PARTITION BY removal_reason) AS run_q3_days,
    PERCENTILE_CONT(CAST(listing_delay_days AS FLOAT64), 0.25)
      OVER (PARTITION BY removal_reason) AS delay_q1_days,
    PERCENTILE_CONT(CAST(listing_delay_days AS FLOAT64), 0.50)
      OVER (PARTITION BY removal_reason) AS delay_median_days,
    PERCENTILE_CONT(CAST(listing_delay_days AS FLOAT64), 0.75)
      OVER (PARTITION BY removal_reason) AS delay_q3_days
  FROM labeled
),
delay_bins AS (
  SELECT
    removal_reason,
    CASE
      WHEN listing_delay_days IS NULL THEN 'Missing'
      WHEN listing_delay_days < 0 THEN 'Negative'
      WHEN listing_delay_days = 0 THEN '0 days'
      WHEN listing_delay_days <= 7 THEN '1-7 days'
      WHEN listing_delay_days <= 30 THEN '8-30 days'
      WHEN listing_delay_days <= 60 THEN '31-60 days'
      WHEN listing_delay_days <= 90 THEN '61-90 days'
      ELSE '91+ days'
    END AS delay_bin,
    COUNT(*) AS delay_bin_count
  FROM labeled
  GROUP BY 1, 2
)
SELECT
  s.removal_reason,
  s.ad_count,
  s.valid_run_count,
  ROUND(s.run_q1_days, 2) AS run_q1_days,
  ROUND(s.run_median_days, 2) AS run_median_days,
  ROUND(s.run_q3_days, 2) AS run_q3_days,
  s.valid_delay_count,
  ROUND(s.delay_q1_days, 2) AS delay_q1_days,
  ROUND(s.delay_median_days, 2) AS delay_median_days,
  ROUND(s.delay_q3_days, 2) AS delay_q3_days,
  b.delay_bin,
  b.delay_bin_count,
  ROUND(100 * SAFE_DIVIDE(b.delay_bin_count, s.ad_count), 2)
    AS delay_bin_percentage
FROM summary AS s
JOIN delay_bins AS b USING (removal_reason)
ORDER BY
  IF(s.removal_reason = 'Overall', 0, 1),
  s.ad_count DESC,
  s.removal_reason,
  CASE b.delay_bin
    WHEN 'Negative' THEN 0
    WHEN '0 days' THEN 1
    WHEN '1-7 days' THEN 2
    WHEN '8-30 days' THEN 3
    WHEN '31-60 days' THEN 4
    WHEN '61-90 days' THEN 5
    WHEN '91+ days' THEN 6
    ELSE 7
  END;
