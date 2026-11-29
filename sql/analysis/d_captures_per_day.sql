-- Capture attempts per day (shows the days the job stopped early on HTTP 429).
SELECT capture_date, COUNT(*) AS attempts
FROM `cmsc614-ads.gatc.captures`
GROUP BY 1
ORDER BY 1;
