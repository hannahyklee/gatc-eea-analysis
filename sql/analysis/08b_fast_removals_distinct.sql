-- Number of distinct fast-removal ads (each ad once).
SELECT COUNT(DISTINCT creative_id) AS fast_removed_ads
FROM `cmsc614-ads.gatc.removed_log`
WHERE NOT is_baseline
  AND first_shown >= '2026-11-11';
