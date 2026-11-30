# Operations: logs, costs, audit

## Where the logs are

Both services write one JSON object per line to stdout; ECS ships them to CloudWatch
Logs (14 days):

| Log group | What |
|---|---|
| `SdRag-App-ApiLogs...` (stack output `ApiLogGroup`) | API: requests, questions, retrieval, tool calls, answers, errors, audit |
| `SdRag-App-WorkerLogs...` (stack output `WorkerLogGroup`) | upload processing and the bulk corpus index |

**Evaluators: the app's log viewer.** Evaluator accounts are in the Cognito group
`evaluators`; for them the app shows "로그 보기 (평가자)", which runs fixed Logs
Insights queries (`backend/src/sdrag/api/logs_api.py`) over the API and worker logs:
recent requests, questions, answers and errors; latency and tokens per mode; agent tool
calls; errors; the audit trail; upload processing; and every step of one request, over
the last hour, 24 hours or 7 days. Nothing free-form is accepted: the preset is chosen
from the list, and the request id, the only parameter, must be 6-32 hex characters.
Opening the viewer is itself audited (an `audit` record with action `logs` and the preset).
Locally (no log groups configured) the same presets run over the API's log file
(`settings.local_log_file`). With console access, the same queries can be pasted into
CloudWatch > Logs Insights.

**Request ids.** Every record has `ts` and `event`; records of one request share
`request_id`. The id is always made by the server (12 hex characters, `api/main.py`
`request_log`): a client's `x-request-id` is ignored, even a well-formed one, since it
could join another request's trail in the evaluators' log view. It is returned in the
`x-request-id` header of every response, and a failed streamed answer shows it in its
error message. Worker records (`ingest`) carry `doc_id` instead.

## Records (`backend/src/sdrag/common/logs.py`)

| event | fields |
|---|---|
| `request` | method, path, status, latency_ms (every request except `/health`) |
| `question` | user (hash), mode, question (masked) |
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
| `audit` | user and action: search (documents: the ones an answer cited), view (document, chunk: a source opened), logs (preset: an evaluator ran a log query) |

**Masking.** Every string field is passed through `mask()` before it is written:
e-mail addresses, Korean resident registration numbers, mobile and landline phone
numbers (also +82 and written next to Hangul, "010-1234-5678입니다"), card numbers,
AWS access keys, API keys, bearer tokens, JWTs and key=value secrets (`password=...`)
become tags (`<email>`, ...). Users appear only as a 12-character hash of their
Cognito id. Tokens and document text are not logged (an agent's search query can quote an uploaded document); the answer text is (masked),
since the brief asks for responses.

## Logs Insights queries

Latency and cost per mode (LLM tokens; embedding tokens are ~20 per question):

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

A message reaches the upload queue's dead-letter queue only when even the worker's last
delivery could not record the failure (docs/design.md, limitations); that file stays
"processing" on the page. The CloudWatch alarm `UploadsDlqNotEmpty`
(`infra/stacks/data.py`) fires when the queue holds one message (1-minute maximum of
`ApproximateNumberOfMessagesVisible`) and mails through the SNS topic `Alarms`.

- The address is not in the repository: the deploy job passes the `aws` environment
  secret `ALARM_EMAIL` (a secret is masked in the public job log; a variable is not).
  Without it the alarm is created with no subscription and shows only in the console.
- SNS mails a confirmation link after the deploy; nothing arrives until it is opened.
- To test it: send a message to the queue (`aws sqs send-message`), wait for the mail,
  then `aws sqs purge-queue`.
- When it fires: read the message (`user`, `doc_id`, `filename`: `worker/sqs.py`), find the file's
  `ingest` lines in the worker log, and upload the file again; then purge the message.

## Cost per query

LLM prices are US list prices on demand (Sydney may be somewhat higher): the service's
estimate in each `answer` record uses `backend/src/sdrag/common/prices.py`, the
evaluation `eval/run_retrieval.py` `PRICES`. Embedding tokens are not in the estimate
(about $0.00001 a question). The evaluation reports the measured cost per query
for every system (`data/eval/results/retrieval-*/*/summary.md`).
