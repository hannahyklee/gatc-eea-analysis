-- Sample of successful page captures for the content analysis.
-- Ads captured by Nov 21 (at least a week to stop), status as of the Nov 28 snapshot.
-- Up to 75 'stopped' and 75 'serving' ads, deterministic random order.
-- Output: capture_coding/data/sample.csv (creative_id, gcs_prefix, ad_format_type, grp)
WITH latest AS (
  SELECT creative_id,
         ARRAY_AGG(STRUCT(snapshot_date, in_live_table, last_shown)
                   ORDER BY snapshot_date DESC LIMIT 1)[OFFSET(0)] AS s
  FROM `cmsc614-ads.gatc.cohort_daily`
  WHERE snapshot_date <= '2026-11-28'
  GROUP BY creative_id),
labeled AS (
  SELECT c.creative_id, c.gcs_prefix, c.ad_format_type,
         IF(NOT s.in_live_table OR DATE_DIFF(s.snapshot_date, s.last_shown, DAY) >= 2,
            'stopped', 'serving') AS grp
  FROM `cmsc614-ads.gatc.captures` c JOIN latest USING (creative_id)
  WHERE c.status = 'ok'
    AND c.capture_date <= '2026-11-21')
SELECT creative_id, gcs_prefix, ad_format_type, grp
FROM labeled
QUALIFY ROW_NUMBER() OVER (PARTITION BY grp ORDER BY FARM_FINGERPRINT(creative_id)) <= 75
ORDER BY grp, creative_id;
