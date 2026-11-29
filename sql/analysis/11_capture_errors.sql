-- Why page captures failed.
SELECT error, COUNT(*) AS n
FROM `cmsc614-ads.gatc.captures`
WHERE status = 'error'
GROUP BY 1
ORDER BY n DESC;
