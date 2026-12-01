# Ad Capture Job

Saves a screenshot and the rendered text of the GATC ad-details page for each new ad in our cohort, while the ad is still live. 

## What it does

For each image or text ad in `gatc.cohort` with `first_observed_date` equal to the target date (default: today, UTC):

1. Opens the ad's `creative_page_url` in headless Chromium (Playwright).
2. Waits for the ad details to appear ("Last shown"), reloading once if not.
3. Waits for the ad creative itself to appear inside the page's embedded frames.
4. Saves a full-page screenshot and the rendered text to the Cloud Storage bucket.
5. Logs one row per ad to `gatc.captures`.

Only ads that do not yet have an `ok` capture are processed, so re-running is safe.

## Sampling

The cohort gets tens of thousands of new ads a day (41,123 on 2026-11-12), far more than can be captured. The daily job captures a **random sample of 100 image and text ads per day** (`--daily-sample=100`). The sample is the 100 ads with the lowest hash of `creative_id` among that day's eligible ads, so it is reproducible and uniform, and it does not depend on which captures succeed.

## Output

### Cloud Storage (`gs://cmsc614-ads-captures`)

```
captures/<first_observed_date>/<creative_id>/
  screenshot.jpg     # full-page screenshot
  text.json          # rendered text and diagnostics (below)
  failed.jpg         # only if the page never rendered
  diagnostics.json   # only if the page never rendered
```

`text.json` contains:
- `frames`: the visible text of the page and each embedded frame (`url`, `text`). The ad's headline and copy are usually in here.
- `videos`: for each `<video>` found, its `poster` URL, duration and state.
- `diagnostics`: the page's HTTP status, console errors, failed network requests, HTTP error responses, whether the creative rendered (`creative_rendered`) and what each frame contained (`creative_frames`).

### BigQuery (`gatc.captures`, created by `sql/captures_setup.sql`)

| Column | Meaning |
|---|---|
| `creative_id`, `ad_format_type` | Which ad, and its format |
| `capture_ts`, `capture_date` | When the capture ran (UTC) |
| `status` | `ok`, `partial` or `error` (below) |
| `error` | Error message for non-`ok` rows |
| `variations_expected`, `variations_captured` | Variations the page reports vs. captured (always 1) |
| `gcs_prefix` | Where the files are |
| `screenshot_sha256` | Hash of the screenshot |

### Status values

| Status | Meaning | Retried by the next run? |
|---|---|---|
| `ok` | Page and creative both rendered | No |
| `partial` | Page rendered but the ad creative did not (gray box, missing thumbnail). The screenshot is still saved | Yes |
| `error` | Page failed to load or render, or another error | Yes |

Check `status` before using a screenshot in analysis. A `partial` screenshot is not a usable capture.

## Running it by hand (Cloud Shell)

One-time setup:

```
gcloud config set project cmsc614-ads
pip install playwright==1.49.0 google-cloud-bigquery google-cloud-storage
python3 -m playwright install --with-deps chromium
```

(Use `python3 -m playwright ...` if `playwright` is not found: pip puts commands in `~/.local/bin`, which may not be on the PATH.)

Real capture for a day's cohort:

```
python3 capture.py --bucket cmsc614-ads-captures --date 2026-11-11
```

Day 0 (the baseline cohort dated 2026-11-11) can be captured this way, but it will be captured later than the ads first appeared, so some may already be removed.

### Options

| Option | Default | Purpose |
|---|---|---|
| `--bucket` | required | Private bucket for captures |
| `--project` | `cmsc614-ads` | GCP project |
| `--date` | today (UTC) | Which `first_observed_date` to capture |
| `--limit` | all | Max number of ads |
| `--daily-sample` | no cap | Fix the day's sample to N ads: the N eligible ads with the lowest hash of `creative_id` (a uniform random draw). Chosen before skipping already-captured ads, so a re-run retries failures from the same N. The daily job uses 100 |
| `--sample-pct` | 100 | Deterministic percentage sample by creative ID (alternative to `--daily-sample`) |
| `--formats` | `IMAGE,TEXT` | Comma-separated ad formats to capture. Videos are excluded by default; add `VIDEO` to include them |
| `--settle` | 2.5 | Seconds to wait after the page loads |
| `--render-timeout` | 20 | Seconds to wait for the ad details (reloads once) |
| `--region` | `anywhere` | Value for the page's `?region=` parameter (`anywhere`, or an EEA country code such as `DE`). Empty string uses the URL exactly as stored. See the region note under "Known limitations" |
| `--creative-timeout` | 15 | Seconds to wait for the ad creative itself |
| `--channel` | bundled Chromium | Use installed browser, e.g. `chrome` |
| `--video-seek` | off | Seek N seconds into videos before the screenshot |
| `--min-delay`, `--max-delay` | 3, 6 | Random delay between ads (rate limit) |
| `--recapture` | off | Include ads that already have an `ok` capture |
| `--out-prefix` | `captures` | Folder in the bucket (use `test_...` for experiments) |
| `--no-log` | off | Do not write to `gatc.captures` (for experiments) |

### Experiments

Always use a test prefix and `--no-log`, so experiments do not touch real data or make real ads look captured:

```
python3 capture.py --bucket cmsc614-ads-captures --date 2026-11-11 \
  --formats VIDEO --limit 5 --recapture --out-prefix test_video --no-log
```

Ads are listed in a fixed order, so the same `--limit` picks the same ads each time, which makes it easy to compare settings. Delete `test_*` folders in the bucket when done.

## Daily automation

A **Cloud Run job** built from this folder, triggered by **Cloud Scheduler** at **20:30 UTC**, after the BigQuery snapshot at 20:00 UTC has added the day's new ads to the cohort. The default `--date` (today, UTC) then matches that day's `first_observed_date`.

These are the commands used to set it up (already done; keep them for reference or to rebuild). Run them in Cloud Shell from this folder.

```
# 1. Enable services
gcloud services enable run.googleapis.com cloudbuild.googleapis.com \
  artifactregistry.googleapis.com cloudscheduler.googleapis.com

# 2. Service account for the job
gcloud iam service-accounts create capture-sa --display-name "GATC capture job"
SA=capture-sa@cmsc614-ads.iam.gserviceaccount.com

# 3. Permissions: run queries, read cohort and write captures, write files
gcloud projects add-iam-policy-binding cmsc614-ads \
  --member "serviceAccount:$SA" --role roles/bigquery.jobUser
gcloud projects add-iam-policy-binding cmsc614-ads \
  --member "serviceAccount:$SA" --role roles/bigquery.dataEditor
gcloud storage buckets add-iam-policy-binding gs://cmsc614-ads-captures \
  --member "serviceAccount:$SA" --role roles/storage.objectAdmin

# 3b. Permissions for the build. Newer projects need these on the default
# compute service account, or the source deploy fails with a 403 on
# storage.objects.get. Replace PROJECT_NUMBER (gcloud projects describe cmsc614-ads).
CB=PROJECT_NUMBER-compute@developer.gserviceaccount.com
for ROLE in roles/run.builder roles/storage.objectViewer \
    roles/artifactregistry.writer roles/logging.logWriter; do
  gcloud projects add-iam-policy-binding cmsc614-ads \
    --member "serviceAccount:$CB" --role $ROLE --condition=None
done

# 4. Build and deploy the job
gcloud run jobs deploy capture-job --source . --region us-central1 \
  --service-account $SA --memory 2Gi --cpu 1 \
  --task-timeout 7200 --max-retries 1 \
  --args="--bucket=cmsc614-ads-captures,--daily-sample=100"

# 5. Test it once
gcloud run jobs execute capture-job --region us-central1 --wait

# 6. Let the scheduler run it daily at 20:30 UTC
gcloud run jobs add-iam-policy-binding capture-job --region us-central1 \
  --member "serviceAccount:$SA" --role roles/run.invoker
gcloud scheduler jobs create http capture-daily \
  --location us-central1 --schedule "30 20 * * *" --time-zone "UTC" \
  --uri "https://run.googleapis.com/v2/projects/cmsc614-ads/locations/us-central1/jobs/capture-job:run" \
  --http-method POST --oauth-service-account-email $SA
```

Notes:
- `--max-retries 1` is safe because a re-run skips ads that already have an `ok` capture and retries only the failures from the same day's fixed sample.
- Capturing 100 ads took about 30 minutes on Cloud Run. The task timeout is set generously (the deploy above uses 7200 seconds; it can be changed with `gcloud run jobs update capture-job --region us-central1 --task-timeout ...`). Rows are written to `gatc.captures` only at the end of a run, so a run killed by the timeout leaves files in the bucket but no log rows.
- Optional: a second scheduler entry later the same UTC day (for example 23:00) would retry that day's `partial` and `error` ads. Create it like `capture-daily` with a different name and schedule.
- `bigquery.dataEditor` at project level is broader than needed. It can be narrowed to the `gatc` dataset in the console (Share on the dataset).
- If the capture only renders reliably with real Chrome (`--channel chrome`), add `RUN playwright install --with-deps chrome` to the `Dockerfile` and add `--channel=chrome` to `--args`.
- Cloud Run runs from different IP addresses than Cloud Shell, so results can differ. Check each day's statuses in `gatc.captures`.
- `gatc.captures` is append-only: test runs and retries add rows for the same ad. For analysis, use the latest attempt per ad (see below). Test rows can be removed with a `DELETE` by `capture_ts`.
- To pause: `gcloud scheduler jobs pause capture-daily --location us-central1`.

## Checking the daily run

```sql
-- Final status per ad (latest attempt wins)
SELECT capture_date, status, COUNT(*) AS n FROM (
  SELECT capture_date, creative_id,
         ARRAY_AGG(status ORDER BY capture_ts DESC LIMIT 1)[OFFSET(0)] AS status
  FROM gatc.captures GROUP BY 1, 2)
GROUP BY 1, 2 ORDER BY 1 DESC, 2;
```

```sql
-- How did each day go?
SELECT capture_date, status, COUNT(*) AS n
FROM gatc.captures GROUP BY 1, 2 ORDER BY 1, 2;

-- Sampled ads that were captured ok vs. not, per day (the sample is 100 a day)
SELECT capture_date, COUNT(DISTINCT IF(status = 'ok', creative_id, NULL)) AS ads_ok,
       COUNT(DISTINCT creative_id) AS ads_attempted
FROM gatc.captures GROUP BY 1 ORDER BY 1;

-- Why did captures fail?
SELECT status, error, COUNT(*) AS n FROM gatc.captures
WHERE status != 'ok' GROUP BY 1, 2 ORDER BY n DESC;
```

Run history for the job itself: Cloud Run → Jobs → `capture-job` → Executions (logs per run).

## Known limitations

- **Automated browsers do not always render like a normal browser.** In testing, headless Chromium sometimes loaded the page without the ad creative, which is why the job checks for the creative and uses `partial`. Videos failed this way consistently, which is why they are skipped for now. Real Chrome (`--channel chrome`) and longer waits are the first things to try.
- **Some ads fail with "an ad with this ID was not found in your region".** In testing from Cloud Shell, a share of ads failed this way. The job detects the message and fails that ad immediately (error `ad not found in region ...`) instead of waiting and reloading. Not yet understood. Ruled out: the number of variations (ads with several variations captured fine). Tried: `--region anywhere` (now the default) did not fix it for some ads; `--region ""` uses the stored URL unchanged. Still to check: whether the ads are newly added and not yet viewable on GATC (compare the cohort of a day ago with the newest one), whether the failures share `regions` or `first_shown` values in `gatc.cohort`, and whether an EEA country code (`--region DE`) works. The page also says information may vary by location, so captures may differ from what an EEA viewer sees.
- **Removed ads cannot be recaptured.** If an ad is removed before it is captured successfully, its content is lost. That is why the job runs daily and retries `partial` and `error` ads.
- **First variation only.** Ads with several variations are captured once, as the page first shows them.
- **Possible blocking.** The job slows down between ads and stops after 5 consecutive failures, which may mean Google is blocking the requests. Check `status` and `diagnostics` before restarting it.

## Privacy

Screenshots and text can contain advertiser names (some are individuals), phone numbers, email addresses and other identifying details. Captures are not committed to this repo and are kept private until they pass manual inspection.
