-- Tracked ads that left the live table, how many came back, and how many were removed.
WITH s AS (
  SELECT creative_id, in_live_table, in_removed_table,
         LAG(in_live_table) OVER (PARTITION BY creative_id ORDER BY snapshot_date) AS prev_live
  FROM `cmsc614-ads.gatc.cohort_daily`)
SELECT COUNT(DISTINCT IF(NOT in_live_table, creative_id, NULL)) AS ever_left,
       COUNT(DISTINCT IF(in_live_table AND prev_live = FALSE, creative_id, NULL)) AS came_back,
       COUNT(DISTINCT IF(in_removed_table, creative_id, NULL)) AS ever_removed
FROM s;
