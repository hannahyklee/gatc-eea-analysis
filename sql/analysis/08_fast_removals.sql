-- Ads first shown after tracking began that were already listed as removed,
-- and whether they ever entered our cohort. Counts are per (ad, reason).
SELECT c.creative_id IS NOT NULL AS in_cohort, d.removal_reason,
       COUNT(DISTINCT r.creative_id) AS ads,
       APPROX_QUANTILES(DATE_DIFF(r.last_shown, r.first_shown, DAY) + 1, 100)[OFFSET(50)] AS median_run,
       APPROX_QUANTILES(DATE_DIFF(r.first_seen_removed_date, r.first_shown, DAY), 100)[OFFSET(50)] AS median_days_to_listing
FROM `cmsc614-ads.gatc.removed_log` r, UNNEST(r.disapproval) d
LEFT JOIN `cmsc614-ads.gatc.cohort` c USING (creative_id)
WHERE NOT r.is_baseline AND r.first_shown >= '2026-11-11'
GROUP BY 1, 2
ORDER BY ads DESC;
