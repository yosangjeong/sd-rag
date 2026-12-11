# Operations: logs, costs, audit

## Where the logs are

Both services write one JSON object per line to stdout; ECS ships them to CloudWatch
Logs (14 days):

| Log group | What |
|---|---|
| `SdRag-App-ApiLogs...` (stack output `ApiLogGroup`) | API: requests, questions, retrieval, tool calls, answers, errors, audit |
| `SdRag-App-WorkerLogs...` (stack output `WorkerLogGroup`) | upload processing and the bulk corpus index |

**The app's log viewer.** Accounts with the log viewer are in the Cognito group
`evaluators` (the group's name in the code); for them the app shows "로그 보기", which runs fixed Logs
Insights queries (`backend/src/sdrag/api/logs_api.py`) over the API and worker logs:
recent requests, questions, answers and errors; latency and tokens per mode; agent tool
calls; errors; the audit trail; upload processing; and every step of one request, over
the last hour, 24 hours or 7 days. Nothing free-form is accepted: the preset is chosen
from the list, and the only parameters are the time window (`minutes`, kept between 1
minute and 7 days) and, for one request, its id (6-32 hex characters). Every query run in
the viewer is itself audited (an `audit` record with action `logs` and the preset). The
viewer shows Logs Insights' `@timestamp` in the browser's time zone (column "시각
(현지)"); in the console queries below, `ts` is Unix seconds.
Locally (no log groups configured) the same presets run over the API's log file
(`settings.local_log_file`). With console access, the same queries can be pasted into
CloudWatch > Logs Insights.

**Request ids.** Every record has `ts` and `event`; records of one request share
`request_id`. The id is always made by the server (12 hex characters, `api/main.py`
`request_log`): a client's `x-request-id` is ignored, even a well-formed one, since it
could join another request's trail in the log viewer. It is returned in the
`x-request-id` header of every response, and a failed streamed answer shows it in its
error message. Worker records (`ingest`) carry `doc_id` instead.

## Records (`backend/src/sdrag/common/logs.py`)

| event | fields |
|---|---|
| `request` | method, path, status, latency_ms (every request except `/health`) |
| `question` | user (hash), mode, question (masked), scope (the chosen documents, if any); stream=True from the streaming endpoint |
| `rewrite` | question, standalone: a follow-up rewritten from the conversation |
| `tool_call` | tool, input (agent mode: each search the agent ran, with its query and method) |
| `retrieval` | mode, country (KR / US / none), results (top 10 chunk and document ids) |
| `versions_added` | n: other versions of amended articles added next to the 6 answer sources |
| `answer` | mode, latency_ms, answer (text, first 2,000 characters), cost_usd_est (list prices, `common/prices.py`), llm_input_tokens, llm_output_tokens, cited, rewritten_for, unchecked_figures |
| `degraded` | step (condense, jurisdiction, translation, statute_terms, agent, rerank), error: an optional step failed and the request went on without it |
| `rerank_fallback` | candidates, stop_reason, reply (first 200 characters): the reranker gave no usable ranking, the first-stage order was kept (no request_id: find it by time next to the request's `retrieval`) |
| `error` | path, error (`path` is the URL, or a step: startup, upload, wake, ingest, worker, worker-download, ...) |
| `upload` | user, accepted / rejected counts |
| `ingest` | user, doc_id, status (done / retrying / failed); when done: chunks, lang, file_type, ocr_pages, ocr_replaced, unread_pages, parse_s, embed_s, index_s; otherwise error |
| `worker_start` | queue |
| `worker_stopping` | a worker told to stop (scale-in, a deploy) takes no new file |
| `audit` | user and action: search (documents: the ones an answer cited), view (document, chunk: a source opened), logs (preset: a log query was run) |

**Masking.** Every string field is passed through `mask()` before it is written:
e-mail addresses, Korean resident registration numbers, mobile and landline phone
numbers (also +82 and written next to Hangul, "010-1234-5678입니다"), card numbers,
AWS access keys, API keys, bearer tokens, JWTs and key=value secrets (`password=...`)
become tags (`<email>`, ...). Users appear only as a 12-character hash of their
Cognito id. Other spellings are not caught (docs/design.md, limitations, "Log masking").
Sign-in tokens are not logged. Document text is not logged as such, but some records can
repeat parts of it: the answer text (masked, the first 2,000 characters, logged so that
responses can be reviewed), an agent's search queries and a rewritten follow-up.

## Logs Insights queries

Latency and cost per mode (LLM tokens; embedding tokens, about 80 per question in basic
mode and 100 in agent mode, are not counted):

```
filter event = "answer"
| stats count() as n, avg(latency_ms) as avg_ms, pct(latency_ms, 95) as p95_ms,
        avg(llm_input_tokens) as in_tok, avg(llm_output_tokens) as out_tok,
        avg(cost_usd_est) as usd, sum(cost_usd_est) as usd_total by mode
```

One request, every step:

```
filter request_id = "<id from the x-request-id header>"
| sort ts asc
| display ts, event, mode, tool, input.query, results.0.doc_id, latency_ms, error
```

What the agent did (the viewer's preset counts by tool only):

```
filter event = "tool_call" | stats count() by tool, input.method
```

Errors:

```
filter event = "error" or status >= 500 | sort ts desc | limit 50
```

Upload throughput (files per minute and seconds per stage):

```
filter event = "ingest"
| stats count() as files, sum(chunks) as chunks, avg(parse_s), avg(embed_s), avg(index_s),
        (max(ts) - min(ts)) / 60 as minutes by status
```

Audit trail (who searched or opened which document):

```
filter event = "audit" | sort ts desc | display ts, user, action, document, documents, chunk, preset
```

## Alarm: the dead-letter queue

The worker tries a file 3 times; on the next delivery it marks the file failed. Only if
even that write fails does the message go to the dead-letter queue, and the file then
stays "processing" on the page (docs/design.md, limitations, "Worker give-up"). The CloudWatch alarm `UploadsDlqNotEmpty`
(`infra/stacks/data.py`) fires when the queue holds one message (1-minute maximum of
`ApproximateNumberOfMessagesVisible`) and mails through the SNS topic `Alarms`.

- The address is not in the repository: the deploy job passes the `aws` environment
  secret `ALARM_EMAIL` (a secret is masked in the public job log; a variable is not).
  Without it the alarm is created with no subscription and shows only in the console.
- SNS mails a confirmation link after the deploy; nothing arrives until it is opened.
- To test it: send a message to the dead-letter queue (`SdRag-Data-UploadsDlq...`, not
  the upload queue) with `aws sqs send-message`, wait for the mail, then `aws sqs
  purge-queue`.
- When it fires: read the message (`user`, `doc_id`, `filename`: `worker/sqs.py`), find the file's
  `ingest` lines in the worker log, and upload the file again; then purge the message.

## Cost per query

LLM prices are on-demand list prices for ap-southeast-2 (AWS Price List API,
2026-11-14): the service's estimate in each `answer` record uses
`backend/src/sdrag/common/prices.py`, the evaluation `eval/run_retrieval.py` `PRICES`.
Embedding tokens are not in the estimate (about 80 tokens, under $0.000002 a question). The evaluation reports the measured cost per query
for every system (`data/eval/results/retrieval-*/*/summary.md`).
