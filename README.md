# Daily GATC Snapshot Pipeline and Analysis Scripts

Collects daily snapshots of the Google Ads Transparency Center (GATC) EEA tables in BigQuery. A second job captures a screenshot and the text of each new ad's GATC page while the ad is still live (see [Ad capture](#ad-capture)).

**Why snapshots are needed:** the public GATC tables are overwritten in place every day. A day we miss cannot be recovered, so the job must run every day.

## Data source

Public BigQuery dataset `bigquery-public-data.google_ads_transparency_center`:

| Table | What it holds | Size on 2026-11-11 |
|---|---|---|
| `creative_stats` | One record per live ad: advertiser details, format, topic, audience selection, regions and dates shown, and a link to the ad's GATC page | ~164M rows, ~131 GB |
| `removed_creative_stats` | One record per removed ad: removal reason, violation category, automated vs. human review, regions and dates shown, and a link to the ad's GATC page | ~12.4M rows, ~10 GB |

These tables contain records about ads, not the ads themselves. The ad creative (text, image, video) is not in the tables, so we capture it separately from the GATC ad pages for live ads.

Notes from the schema:
- `removed_creative_stats` has **no `creative_id` column**. The ID is parsed from `creative_page_url` (`/creative/<ID>`).
- Dates (`first_shown`, `last_shown`) are stored as strings and parsed with `SAFE.PARSE_DATE('%Y-%m-%d', ...)`.
- Removal details live in the `disapproval` array (`removal_reason`, `violation_category`, `use_of_automated_means`, `removal_location`, `decision_type`).
- Observed refresh times on 2026-11-11: `removed_creative_stats` at ~12:05 UTC, `creative_stats` at ~18:05 UTC (about six hours apart). The `snapshot_log` table records the actual times every day so we can check this.

## Our tables (dataset `gatc`, US region)

| Table | One row per | Purpose |
|---|---|---|
| `snapshot_log` | daily run | When the job ran and when the two public tables were last modified |
| `removed_log` | removed-ad record ever seen | First day we saw the record in the removed table (`first_seen_removed_date`), plus first/last shown dates, `disapproval`, audience fields |
| `cohort` | live-ad record first shown on/after the study start date | Advertiser, format, topic and audience-selection fields, saved the first day we see it |
| `cohort_daily` | cohort record per day | Whether the ad is still in the live table, its latest `last_shown`, and whether it has appeared in `removed_log` |
| `captures` | capture attempt | Result of capturing an ad's GATC page: status (`ok`, `partial`, `error`), where the files are, and any error. Created by `sql/captures_setup.sql` |

## The daily job

- **Script:** `sql/gatc_daily_snapshot.sql`, saved as a BigQuery scheduled query.
- **Schedule:** daily at **20:00 UTC** (3 pm ET), after both source tables have refreshed.
- **Project:** `cmsc614-ads`
- **Steps:**
  1. Parse today's `removed_creative_stats` and add ads not yet in `removed_log`.
  2. Scan `creative_stats` once for ads first shown on/after the cohort start date.
  3. Add new ads to `cohort`.
  4. Write today's `cohort_daily` rows (replacing any earlier run from the same day).
  5. Write `snapshot_log` (last, so a failed run is not recorded as complete).
- **Re-running:** safe on the same day. Inserts skip ads already stored and per-day rows are replaced.

### First-time setup (done)

1. Run `sql/gatc_setup.sql` once, with the query location set to US.
2. Run `sql/gatc_daily_snapshot.sql` once by hand. This is **day 0**: everything already in `removed_creative_stats` is stored with `is_baseline = TRUE` and is not treated as a new removal.
3. Run the checks below, then save the daily script as a scheduled query. Leave the destination table blank.

### Sanity checks

```sql
-- Cohort exists and creative IDs parsed correctly (expect null_ids = 0)
SELECT COUNT(*) AS n, COUNTIF(creative_id IS NULL) AS null_ids FROM gatc.cohort;

-- Baseline loaded (expect roughly the size of removed_creative_stats on day 0)
SELECT is_baseline, COUNT(*) AS n FROM gatc.removed_log GROUP BY 1;

-- Confirm each day's run happened and the source tables refreshed
SELECT * FROM gatc.snapshot_log ORDER BY snapshot_date;
```

If the cohort is empty, the likely cause is the date string format. If many IDs are null, the likely cause is the URL format.

## Ad capture

The BigQuery tables only hold records about ads, and a removed ad can no longer be viewed on GATC. So a second job opens the GATC page of each new cohort ad while it is live and saves what it shows.

- **What it saves:** a full-page screenshot and the rendered text of the ad's page (first variation only), in the private bucket `gs://cmsc614-ads-captures`, plus one row per attempt in `gatc.captures`.
- **Which ads:** a random sample of **100 image and text ads per day** (the cohort gets tens of thousands of new ads a day, so capturing all is not feasible). The sample is reproducible: the 100 lowest hashes of `creative_id` among that day's eligible ads. **Video ads are not captured for now**: their player did not render in the automated browser during testing. Videos were the majority of the cohort on day 0 (44 of 52 ads), which is a known gap.
- **What it is for:** lifecycle analysis uses BigQuery for all cohort ads. Captures add ad content for a sample, as additional evidence for separating scams from other policy violations.
- **Code:** `capture/` (`capture.py`, `Dockerfile`, `requirements.txt`). Setup table: `sql/captures_setup.sql`.
- **How it runs:** a Cloud Run job (`capture-job`) triggered daily by Cloud Scheduler (`capture-daily`) at 20:30 UTC, after the BigQuery snapshot. The first run took about 30 minutes; a majority of captures were `ok`, with a meaningful share of `error`/`partial`. It can also be run by hand from Cloud Shell.
- **Details:** usage, options, output format, status meanings, deployment steps and limitations are in [`capture/README.md`](capture/README.md).
