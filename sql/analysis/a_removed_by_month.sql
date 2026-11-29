-- Removed ads by month first shown (our first snapshot of the removed table).
-- Evidence for the coverage break and the reliable window (Figure: retention_window).
SELECT FORMAT_DATE('%Y-%m', first_shown) AS first_month,
       COUNT(DISTINCT creative_id) AS ads,
       MIN(last_shown) AS min_last_shown,
       APPROX_QUANTILES(DATE_DIFF(last_shown, first_shown, DAY) + 1, 100)[OFFSET(50)] AS median_run
FROM `cmsc614-ads.gatc.removed_log`
WHERE is_baseline
GROUP BY 1
ORDER BY 1;
