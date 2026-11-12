# Ad Capture Job

Saves a screenshot and the rendered text of the GATC ad-details page for each new ad in our cohort, while the ad is still live. The BigQuery tables only hold records about ads (advertiser, format, dates, removal reason), not the ad itself, and removed ads can no longer be viewed on GATC. This job is the only way we get the ad content for ads that are later removed. It implements the ad-content capture in M2, Section 2.1.1.

**Status:** manual runs from Cloud Shell. The daily automation (Cloud Run job + Cloud Scheduler, below) is not deployed until someone marks it done here. **Video ads are not captured for now** (see below); image and text ads are.

## What it does

For each image or text ad in `gatc.cohort` with `first_observed_date` equal to the target date (default: today, UTC):

1. Opens the ad's `creative_page_url` in headless Chromium (Playwright).
2. Waits for the ad details to appear ("Last shown"), reloading once if not.
3. Waits for the ad creative itself to appear inside the page's embedded frames.
4. Saves a full-page screenshot and the rendered text to the Cloud Storage bucket.
5. Logs one row per ad to `gatc.captures`.

Only ads that do not yet have an `ok` capture are processed, so re-running is safe.

### What it deliberately does not do

- **Only the first variation.** If an ad has several variations ("1 of 2 variations"), only the first is captured. The total is logged in `variations_expected`.
- **Video ads are skipped by default.** In testing, the video player did not render in the headless browser: the page loaded, but the video area stayed a gray box with a progress bar and no thumbnail, so there was nothing to capture. Videos are the large majority of our day 0 cohort (44 of 52 ads), so this is a real gap. To include them anyway (for experiments), use `--formats IMAGE,TEXT,VIDEO`. Ideas to try later: real Chrome (`--channel chrome`), longer waits, or fetching the thumbnail URL directly if the page exposes one (`videos[].poster` in `text.json`). If videos are captured, the capture is a screenshot of the thumbnail, never a download or playback, unless `--video-seek` is passed (off by default).
- **No interaction with the ad or the page.** Nothing is clicked. The script loads the GATC page only and never follows the ad's destination (M2, Section 3). Popups are closed.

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
| `--sample-pct` | 100 | Deterministic sample by creative ID |
| `--formats` | `IMAGE,TEXT` | Comma-separated ad formats to capture. Videos are excluded by default; add `VIDEO` to include them |
| `--settle` | 2.5 | Seconds to wait after the page loads |
| `--render-timeout` | 20 | Seconds to wait for the ad details (reloads once) |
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

## Daily automation (to be deployed)

Plan: a **Cloud Run job** built from this folder, triggered by **Cloud Scheduler** at **20:30 UTC**, after the BigQuery snapshot at 20:00 UTC has added the day's new ads to the cohort. The default `--date` (today, UTC) then matches that day's `first_observed_date`.

The commands below have not been run. Run them in Cloud Shell from this folder, and update the status line at the top once done.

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

# 4. Build and deploy the job
gcloud run jobs deploy capture-job --source . --region us-central1 \
  --service-account $SA --memory 2Gi --cpu 1 \
  --task-timeout 3600 --max-retries 1 \
  --args="--bucket=cmsc614-ads-captures"

# 5. Test it once
gcloud run jobs execute capture-job --region us-central1 --wait

# 6. Let the scheduler run it daily at 20:30 UTC
gcloud run jobs add-iam-policy-binding capture-job --region us-central1 \
  --member "serviceAccount:$SA" --role roles/run.invoker
gcloud scheduler jobs create http capture-daily \
  --location us-central1 --schedule "30 20 * * *" --time-zone "UTC" \
  --uri "https://us-central1-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/cmsc614-ads/jobs/capture-job:run" \
  --http-method POST --oauth-service-account-email $SA
```

Notes:
- `--max-retries 1` is safe because a re-run skips ads that already have an `ok` capture.
- `bigquery.dataEditor` at project level is broader than needed. It can be narrowed to the `gatc` dataset in the console (Share on the dataset).
- If the capture only renders reliably with real Chrome (`--channel chrome`), add `RUN playwright install --with-deps chrome` to the `Dockerfile` and add `--channel=chrome` to `--args`.
- Cloud Run runs from different IP addresses than Cloud Shell. Check the first scheduled run's statuses in `gatc.captures` before trusting it.

## Checking the daily run

```sql
-- How did each day go?
SELECT capture_date, status, COUNT(*) AS n
FROM gatc.captures GROUP BY 1, 2 ORDER BY 1, 2;

-- Image/text ads in the cohort with no usable capture yet (videos are skipped by default)
SELECT c.first_observed_date, c.ad_format_type, COUNT(*) AS ads_without_ok_capture
FROM gatc.cohort c
LEFT JOIN (SELECT DISTINCT creative_id FROM gatc.captures WHERE status = 'ok') k USING (creative_id)
WHERE k.creative_id IS NULL AND c.ad_format_type IN ('IMAGE', 'TEXT')
GROUP BY 1, 2 ORDER BY 1, 2;

-- Why did captures fail?
SELECT status, error, COUNT(*) AS n FROM gatc.captures
WHERE status != 'ok' GROUP BY 1, 2 ORDER BY n DESC;
```

Run history for the job itself: Cloud Run → Jobs → `capture-job` → Executions (logs per run).

## Known limitations

- **Automated browsers do not always render like a normal browser.** In testing, headless Chromium sometimes loaded the page without the ad creative, which is why the job checks for the creative and uses `partial`. Videos failed this way consistently, which is why they are skipped for now. Real Chrome (`--channel chrome`) and longer waits are the first things to try.
- **Region.** The page chooses a location from where the browser runs (the page shows a chip such as "Shown in the United States"). Our ads are EEA ads, and the page says information may vary by location. `TODO: check whether captures from the job match what an EEA viewer sees.`
- **Removed ads cannot be recaptured.** If an ad is removed before it is captured successfully, its content is lost. That is why the job runs daily and retries `partial` and `error` ads.
- **First variation only.** Ads with several variations are captured once, as the page first shows them.
- **Possible blocking.** The job slows down between ads and stops after 5 consecutive failures, which may mean Google is blocking the requests. Check `status` and `diagnostics` before restarting it.

## Privacy

Screenshots and text can contain advertiser names (some are individuals), phone numbers, email addresses and other identifying details. Keep the bucket private to the team, never commit captures to the repo, and mask personal information before sharing or publishing any results (M2, Section 3).
