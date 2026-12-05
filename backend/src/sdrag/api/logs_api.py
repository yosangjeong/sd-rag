"""Log viewer for evaluators. It runs fixed CloudWatch Logs Insights queries only;
users cannot write their own queries.

The brief asks that evaluators can check the logs. They have no access to our AWS
project, so the app runs the queries for members of the "evaluators" group. Only the
preset queries below can run. The parameters are a request id (hex only) and `minutes`:
a query covers that many last minutes of the API and worker log groups. The records are
already masked when they are written (common/logs.py), and users appear as hashes.

Locally, no log groups are configured. The same presets then run over the JSON lines
in settings.local_log_file.
"""

import json
import re
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path

import boto3

from sdrag.common.config import settings

# Each preset's name and its Logs Insights query. Each query is one long string,
# written over several lines.
PRESETS = {
    "recent": (
        "fields @timestamp, event, request_id, mode, status, path, latency_ms, question, error"
        " | filter event in ['request', 'question', 'answer', 'error'] | sort @timestamp desc | limit 100"
    ),
    "latency_cost": (
        "filter event = 'answer' | stats count() as n, avg(latency_ms) as avg_ms,"
        " pct(latency_ms, 95) as p95_ms, avg(llm_input_tokens) as input_tokens,"
        " avg(llm_output_tokens) as output_tokens by mode"
    ),
    "tool_calls": "filter event = 'tool_call' | stats count() as n by tool",
    "errors": (
        "fields @timestamp, request_id, doc_id, path, status, error"
        " | filter event = 'error' or status >= 500 | sort @timestamp desc | limit 50"
    ),
    "audit": (
        "fields @timestamp, user, action, preset, document, documents, chunk"
        " | filter event = 'audit' | sort @timestamp desc | limit 100"
    ),
    "ingest": (
        "fields @timestamp, doc_id, status, chunks, file_type, lang, ocr_pages, ocr_replaced, unread_pages,"
        " parse_s, embed_s, index_s, error"
        " | filter event = 'ingest' | sort @timestamp desc | limit 100"
    ),
    "request": (
        "fields @timestamp, event, mode, tool, input.query, input.method, results.0.doc_id, latency_ms, error"
        " | filter request_id = '{request_id}' | sort @timestamp asc"
    ),
}
RE_REQUEST_ID = re.compile(r"^[0-9a-f]{6,32}$")


def query(preset: str, minutes: int = 60, request_id: str = "") -> list[dict]:
    """Run one preset query and return its rows."""
    if preset not in PRESETS:
        raise ValueError("unknown preset")
    if preset == "request" and not RE_REQUEST_ID.match(request_id):
        raise ValueError("request id must be hex")
    minutes = max(1, min(minutes, 7 * 24 * 60))  # kept between 1 minute and 7 days
    if not settings.log_groups:
        return _local(preset, minutes, request_id)
    logs = boto3.client("logs", region_name=settings.aws_region)
    end = int(time.time())
    query_string = PRESETS[preset].format(request_id=request_id)
    q = logs.start_query(
        logGroupNames=settings.log_groups.split(","),
        startTime=end - 60 * minutes,
        endTime=end,
        queryString=query_string,
        limit=200,
    )
    # the query runs on AWS: ask for its results until it has finished
    for _ in range(60):  # with this little data, a query finishes in seconds
        r = logs.get_query_results(queryId=q["queryId"])
        if r["status"] in ("Complete", "Failed", "Cancelled", "Timeout"):
            break
        time.sleep(0.5)
    if r["status"] != "Complete":  # report an error, not an empty result
        raise RuntimeError(f"log query {r['status'].lower()}")
    # each result row is a list of {"field", "value"}: turn it into one dict
    rows = []
    for row in r.get("results", []):
        record = {}
        for f in row:
            if f["field"] != "@ptr":  # an internal pointer, not a log field
                record[f["field"]] = f["value"]
        rows.append(record)
    return rows


def _local(preset: str, minutes: int, request_id: str) -> list[dict]:
    """The presets run over the local log file (the API's printed output is redirected
    to it)."""
    path = Path(settings.local_log_file)
    since = time.time() - 60 * minutes
    if path.exists():
        lines = path.read_text("utf-8").splitlines()
    else:
        lines = []
    recs = []  # the log records of the last `minutes`
    for line in lines:
        if line.startswith("{"):  # a JSON log line (other output is skipped)
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if r.get("ts", 0) >= since:
                recs.append(r)

    # the presets that only pick records: each one's test for a record
    def is_recent(r):
        return r["event"] in ("request", "question", "answer", "error")

    def is_error(r):
        return r["event"] == "error" or r.get("status", 0) >= 500

    def is_audit(r):
        return r["event"] == "audit"

    def is_ingest(r):
        return r["event"] == "ingest"

    def is_this_request(r):
        return r.get("request_id") == request_id

    pick = {
        "recent": is_recent,
        "errors": is_error,
        "audit": is_audit,
        "ingest": is_ingest,
        "request": is_this_request,
    }
    if preset in pick:
        out = []
        for r in recs:
            if pick[preset](r):
                out.append(r)
        if preset == "request":
            return out  # one request's steps, oldest first
        # the newest 100, newest first (in AWS the "errors" query stops at 50)
        return out[::-1][:100]

    if preset == "tool_calls":
        tools = Counter()  # how many times each tool was called
        for r in recs:
            if r["event"] == "tool_call":
                tools[r["tool"]] += 1
        rows = []
        for k, v in tools.items():
            rows.append({"tool": k, "n": v})
        return rows

    # "latency_cost": answers grouped by mode
    by = defaultdict(list)
    for r in recs:
        if r["event"] == "answer":
            by[r["mode"]].append(r)
    rows = []
    for m, rs in by.items():
        latencies = sorted(r["latency_ms"] for r in rs)
        # The 95th percentile, computed as Insights' pct(latency_ms, 95) does: sort the
        # values and take the one at position ceil(0.95 * n) ("nearest rank").
        rank = -(-95 * len(rs) // 100)  # ceil(0.95 * n), in whole numbers
        p95 = latencies[rank - 1]  # every mode has at least one answer, so rank >= 1
        rows.append(
            {
                "mode": m,
                "n": len(rs),
                "avg_ms": round(statistics.mean(latencies)),
                "p95_ms": p95,
                "input_tokens": round(statistics.mean(r["llm_input_tokens"] for r in rs)),
                "output_tokens": round(statistics.mean(r["llm_output_tokens"] for r in rs)),
            }
        )
    return rows
