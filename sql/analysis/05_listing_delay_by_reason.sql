-- Listing delay (days from last shown to the first day we saw the ad in the removed
-- table) for ads newly listed during collection, by category and removal reason.
WITH x AS (
  SELECT DISTINCT creative_id,
         DATE_DIFF(first_seen_removed_date, last_shown, DAY) AS delay,
         d.violation_category, d.removal_reason
  FROM `cmsc614-ads.gatc.removed_log`, UNNEST(disapproval) d
  WHERE NOT is_baseline)
SELECT violation_category, removal_reason,
       COUNT(*) AS ads,
       APPROX_QUANTILES(delay, 100)[OFFSET(50)] AS median_delay,
       ROUND(100*COUNTIF(delay <= 7)/COUNT(*), 1) AS pct_le_7,
       ROUND(100*COUNTIF(delay BETWEEN 30 AND 32)/COUNT(*), 1) AS pct_30_32
FROM x
GROUP BY 1, 2 HAVING ads >= 500
ORDER BY ads DESC;
