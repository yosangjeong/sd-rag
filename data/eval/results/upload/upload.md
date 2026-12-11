# Upload throughput (`eval/upload_bench.py`)

All corpus files in one multipart request to `POST /api/documents` (one account: the API
takes at most 100 files per user per day, so the 70 corpus files fit), then polling
`/api/documents` until nothing is queued, processing or retrying. Wall time is from the
request to the last file's finish; scanned pages are OCR'd for real (the worker has no
cache). The page itself sends 10 files per request; the bench sends them all at once.

**Re-measured on the final deployment (12/4)**, the same way as run 5 (70 files, one
regular account without the log viewer), into `upload-aws.json` (the "final" row); the 12/1 rehearsal runs only a
quick check (`--limit 3`, not saved). Runs 1-5 below stay as the development record.

| Run | Where | Files | Done | Wall | Files/min | OCR pages | Notes |
|---|---|---|---|---|---|---|---|
| 1 | local, 4 threads, OpenSearch in Docker | 53 (36 MB) | 53 | 154 s | 20.7 | 34 | `upload-local.json` |
| 2 | AWS, worker 0 -> 3 tasks on the queue alarm, t3.medium.search | 53 | 53 | 429 s | 7.4 | 34 | first file done at 287 s: the 5-minute queue alarm |
| 3 | AWS, + API wakes the worker | 53 | 53 (52 at 333 s) | 2,197 s | - | 34 | scale-in stopped the task holding the last file; it came back after the 30-min visibility timeout |
| 4 | AWS, + scale-in protection, up to 4 tasks, t3.small.search | 70 (66 MB) | 63 | 517 s | 7.3 | 78 | 7 failed with 429 / 502 from the search node: four bulk writers at once; `upload-aws.json` until 12/4 |
| 5 | AWS (2026-11-26 rehearsal, deployed by CI/CD), + bulk retries, redelivery, at most 2 workers, through CloudFront | 70 (66 MB) | **70** | 830 s | 5.1 | 78 | 0 failed; `upload-rehearsal-2026-11-26.json` |
| final | AWS, final deployment (12/4), one account, through CloudFront | 70 (66 MB) | **70** | 733 s | 5.7 | 78 | 0 failed; `upload-aws.json` |

After run 4: bulk writes retry with backoff, busy failures are redelivered after a
minute (dead-letter queue after 3), at most two workers (`docs/decisions.md`,
deployment rehearsal). Run 5 (second rehearsal) confirms it: all 70 done, none failed, at
the cost of time (two writers instead of four: 830 s).

Per file (median): parse 0.36 s, embed 0.55 s in run 4; parse 0.40 s, embed 0.62 s in run 5.
The slowest files are scans (OCR at about 14 s a page, 4 pages at a time per worker; run 5's
slowest, us-cfr24-100.pdf, 130 s).

Since run 5 the bench also waits for files marked `retrying`, fails on an HTTP error
instead of reading an error body, stops after `--deadline-min` (45 by default) and lists the
files `not_finished`.
