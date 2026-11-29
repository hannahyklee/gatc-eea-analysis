-- Status of tracked new ads by days since first observed. Every cohort contributes
-- at each age it has reached.
SELECT DATE_DIFF(cd.snapshot_date, c.first_observed_date, DAY) AS age_days,
       COUNT(*) AS ads,
       ROUND(100*COUNTIF(cd.in_live_table AND DATE_DIFF(cd.snapshot_date, cd.last_shown, DAY) >= 2)/COUNT(*), 1) AS pct_stopped,
       ROUND(100*COUNTIF(NOT cd.in_live_table)/COUNT(*), 1) AS pct_left_live,
       ROUND(100*COUNTIF(cd.in_removed_table)/COUNT(*), 2) AS pct_removed
FROM `cmsc614-ads.gatc.cohort_daily` cd
JOIN `cmsc614-ads.gatc.cohort` c USING (creative_id)
WHERE c.first_observed_date > '2026-11-11'
GROUP BY 1
ORDER BY 1;
