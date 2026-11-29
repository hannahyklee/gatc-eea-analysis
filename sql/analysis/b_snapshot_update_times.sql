-- When Google last updated the removed and live tables before each of our snapshots.
-- (Figure: removed_table_updates)
SELECT snapshot_date,
       removed_modified,
       TIMESTAMP_DIFF(run_ts, removed_modified, HOUR) AS removed_age_hours,
       TIMESTAMP_DIFF(run_ts, live_modified, HOUR)    AS live_age_hours
FROM `cmsc614-ads.gatc.snapshot_log`
ORDER BY snapshot_date;
