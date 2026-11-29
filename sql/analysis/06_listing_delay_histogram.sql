-- Newly listed ads at each listing delay (0-180 days) by violation category.
WITH x AS (
  SELECT DISTINCT creative_id,
         DATE_DIFF(first_seen_removed_date, last_shown, DAY) AS delay,
         d.violation_category
  FROM `cmsc614-ads.gatc.removed_log`, UNNEST(disapproval) d
  WHERE NOT is_baseline)
SELECT delay, violation_category, COUNT(*) AS ads
FROM x
WHERE delay BETWEEN 0 AND 180
GROUP BY 1, 2
ORDER BY 1, 2;
