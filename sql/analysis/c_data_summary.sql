-- Summary counts for Table 1 (data used in this study).
SELECT 'snapshot days' AS item,
       CAST(COUNT(DISTINCT snapshot_date) AS STRING) AS value,
       CONCAT(CAST(MIN(snapshot_date) AS STRING), ' to ', CAST(MAX(snapshot_date) AS STRING)) AS dates
FROM `cmsc614-ads.gatc.cohort_daily`
UNION ALL
SELECT 'newly listed removed ads', CAST(COUNT(DISTINCT creative_id) AS STRING),
       CONCAT(CAST(MIN(first_seen_removed_date) AS STRING), ' to ', CAST(MAX(first_seen_removed_date) AS STRING))
FROM `cmsc614-ads.gatc.removed_log` WHERE NOT is_baseline
UNION ALL
SELECT 'cohort ads', CAST(COUNT(*) AS STRING),
       CONCAT(CAST(MIN(first_observed_date) AS STRING), ' to ', CAST(MAX(first_observed_date) AS STRING))
FROM `cmsc614-ads.gatc.cohort`
UNION ALL
SELECT CONCAT('captures: ', status), CAST(COUNT(*) AS STRING),
       CONCAT(CAST(MIN(capture_date) AS STRING), ' to ', CAST(MAX(capture_date) AS STRING))
FROM `cmsc614-ads.gatc.captures` GROUP BY status;
