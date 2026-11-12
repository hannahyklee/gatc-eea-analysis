-- gatc_daily_snapshot.sql
-- Daily snapshot of the Google Ads Transparency Center (EEA) tables.
-- Run once by hand (day 0 / baseline), then save the same text as a BigQuery scheduled query.
-- Safe to re-run on the same day: inserts are anti-joined and per-day rows are replaced.
-- NOT TESTED against your project: the first manual run is the test.

DECLARE snap_date    DATE DEFAULT CURRENT_DATE('UTC');
DECLARE cohort_start DATE DEFAULT DATE '2026-11-11';   -- ads first shown on/after this date join the cohort
DECLARE is_first_run BOOL DEFAULT NOT EXISTS (
  SELECT 1 FROM gatc.snapshot_log WHERE snapshot_date < snap_date
);

-- 1. REMOVED ADS --------------------------------------------------------------
-- removed_creative_stats has NO creative_id column, so the ID is parsed from the page URL.
CREATE TEMP TABLE removed_now AS
SELECT
  REGEXP_EXTRACT(r.creative_page_url, r'/creative/([^/?#]+)') AS creative_id,
  r.creative_page_url,
  (SELECT MIN(SAFE.PARSE_DATE('%Y-%m-%d', rs.first_shown)) FROM UNNEST(r.region_stats) rs) AS first_shown,
  (SELECT MAX(SAFE.PARSE_DATE('%Y-%m-%d', rs.last_shown))  FROM UNNEST(r.region_stats) rs) AS last_shown,
  r.disapproval,
  r.audience_selection_approach_info
FROM `bigquery-public-data.google_ads_transparency_center.removed_creative_stats` r
WHERE r.creative_page_url IS NOT NULL
QUALIFY ROW_NUMBER() OVER (PARTITION BY creative_id ORDER BY creative_page_url) = 1;

INSERT INTO gatc.removed_log
SELECT
  n.creative_id,
  n.creative_page_url,
  snap_date,
  is_first_run,
  n.first_shown,
  n.last_shown,
  n.disapproval,
  n.audience_selection_approach_info
FROM removed_now n
LEFT JOIN gatc.removed_log l ON l.creative_id = n.creative_id
WHERE l.creative_id IS NULL;

-- 2. LIVE ADS: ONE SCAN OF creative_stats --------------------------------------
-- Only first_shown / last_shown / region_code are read from region_stats, so the big
-- times_shown and surface_serving_stats columns are not scanned (columnar billing).
CREATE TEMP TABLE live_new AS
WITH parsed AS (
  SELECT
    c.creative_id,
    c.creative_page_url,
    c.advertiser_id,
    c.advertiser_disclosed_name,
    c.advertiser_legal_name,
    c.advertiser_location,
    c.advertiser_verification_status,
    c.ad_format_type,
    c.ad_funded_by,
    c.topic,
    c.is_funded_by_google_ad_grants,
    c.audience_selection_approach_info,
    (SELECT MIN(SAFE.PARSE_DATE('%Y-%m-%d', rs.first_shown)) FROM UNNEST(c.region_stats) rs) AS first_shown,
    (SELECT MAX(SAFE.PARSE_DATE('%Y-%m-%d', rs.last_shown))  FROM UNNEST(c.region_stats) rs) AS last_shown,
    ARRAY(SELECT rs.region_code FROM UNNEST(c.region_stats) rs) AS regions
  FROM `bigquery-public-data.google_ads_transparency_center.creative_stats` c
)
SELECT *
FROM parsed
WHERE first_shown >= cohort_start
QUALIFY ROW_NUMBER() OVER (PARTITION BY creative_id ORDER BY last_shown DESC) = 1;

-- 3. COHORT: add ads we have not seen before ------------------------------------
INSERT INTO gatc.cohort
SELECT
  n.creative_id,
  n.creative_page_url,
  snap_date,
  n.first_shown,
  n.regions,
  n.advertiser_id,
  n.advertiser_disclosed_name,
  n.advertiser_legal_name,
  n.advertiser_location,
  n.advertiser_verification_status,
  n.ad_format_type,
  n.ad_funded_by,
  n.topic,
  n.is_funded_by_google_ad_grants,
  n.audience_selection_approach_info
FROM live_new n
LEFT JOIN gatc.cohort co ON co.creative_id = n.creative_id
WHERE co.creative_id IS NULL;

-- 4. COHORT_DAILY: today's state for every cohort ad ----------------------------
DELETE FROM gatc.cohort_daily WHERE snapshot_date = snap_date;

INSERT INTO gatc.cohort_daily
SELECT
  snap_date,
  co.creative_id,
  l.creative_id IS NOT NULL  AS in_live_table,
  l.last_shown,
  rl.creative_id IS NOT NULL AS in_removed_table
FROM gatc.cohort co
LEFT JOIN live_new l          ON l.creative_id  = co.creative_id
LEFT JOIN gatc.removed_log rl ON rl.creative_id = co.creative_id;

-- 5. SNAPSHOT LOG (last, so a failed run is not recorded as complete) -----------
DELETE FROM gatc.snapshot_log WHERE snapshot_date = snap_date;

INSERT INTO gatc.snapshot_log
SELECT
  snap_date,
  CURRENT_TIMESTAMP(),
  MAX(IF(table_id = 'creative_stats',         TIMESTAMP_MILLIS(last_modified_time), NULL)),
  MAX(IF(table_id = 'removed_creative_stats', TIMESTAMP_MILLIS(last_modified_time), NULL)),
  MAX(IF(table_id = 'creative_stats',         row_count, NULL)),
  MAX(IF(table_id = 'removed_creative_stats', row_count, NULL))
FROM `bigquery-public-data.google_ads_transparency_center.__TABLES__`
WHERE table_id IN ('creative_stats', 'removed_creative_stats');