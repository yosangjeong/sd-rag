"""The ingestion worker. It runs as its own ECS service. It waits for a message on the
SQS queue (long polling), processes the uploaded file, and then deletes the message.

    python -m sdrag.worker.main

A message is deleted only after the job has run, and the result (done or failed) is
recorded either way. If the task dies in the middle of a job, the message becomes
visible again after its hidden time runs out, and another task retries it.

Scale-in protection: the service removes tasks ("scales in") when no message is
*waiting*. That is also true while the last message is being processed. In the
rehearsal deploy this stopped a task in the middle of a file, and the file waited 30
minutes for its retry. Now a task marks itself as protected (through the ECS agent
endpoint) while it works on a message, so scale-in waits until it is done.

Protection does not help a task that is told to stop before it took a message. In the
12/1 rehearsal, the service scaled to 0 while the task the API had just started was
still booting. The task went on taking messages anyway. It was killed in the middle of
the second file, and that file waited the full 30 minutes before it could be retried.

So now, after SIGTERM, a task takes no new message. A message it receives while
stopping is handed back at once. Also, a message is held (hidden from other tasks) for
5 minutes at a time, and the hold is renewed every minute while the job runs. A task
killed in the middle of a job therefore delays its file by at most 5 minutes, not 30.
"""

import json
import os
import signal
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import boto3

from sdrag.api.store import DynamoStore
from sdrag.common.config import settings
from sdrag.common.logs import log, user_hash
from sdrag.common.search_client import make_client
from sdrag.ingest.ocr import build_ocr
from sdrag.retrieval.embed import TitanEmbedder
from sdrag.worker.job import _remove_chunks, process

# A job runs at most this many times. The queue's maxReceiveCount is one more
# (infra/stacks/data.py). A delivery after the last try means the task died in the
# middle of the job every time. That extra delivery only records the failure.
# Without it, the record would say "processing" forever while the message sits in the
# dead-letter queue (DLQ).
MAX_TRIES = 3


# Seconds a received message stays hidden from other tasks. The hold is renewed while
# the job runs.
HOLD_S = 300
RENEW_S = 60  # seconds between renewals
# Set when the task gets SIGTERM (scale-in or a deploy). After that, take no new message.
STOPPING = threading.Event()


def _on_sigterm(signum, frame) -> None:
    """Called when ECS tells the task to stop."""
    STOPPING.set()
    log("worker_stopping")


def set_task_protection(enabled: bool) -> None:
    """Ask ECS not to stop this task while it works on a job. Outside ECS this does
    nothing."""
    agent = os.environ.get("ECS_AGENT_URI")
    if not agent:
        return
    body = {"ProtectionEnabled": enabled}
    if enabled:
        body["ExpiresInMinutes"] = 120  # protection ends by itself if never turned off
    req = urllib.request.Request(
        f"{agent}/task-protection/v1/state",
        data=json.dumps(body).encode(),
        method="PUT",
        headers={"Content-Type": "application/json"},
    )
    try:
        urllib.request.urlopen(req, timeout=5).read()  # the local ECS agent
    # If this fails, the task is just unprotected, as it was before. That is no reason
    # to drop the job.
    except OSError as e:
        log("error", path="task-protection", error=f"{type(e).__name__}: {e}")


def main() -> None:
    """Build the clients, then handle messages until the task is told to stop."""
    sqs = boto3.client("sqs", region_name=settings.aws_region)
    s3 = boto3.client("s3", region_name=settings.aws_region)
    deps = SimpleNamespace(
        store=DynamoStore(settings.table, settings.aws_region),
        client=make_client(settings.opensearch_url, settings.aws_region, 120),
        index=settings.index,
        embedder=TitanEmbedder(settings.embed_model, settings.aws_region, settings.embed_dims),
        # The OCR cache: a retry on the same task does not pay for the OCR of its pages
        # again.
        ocr=build_ocr(
            settings.ocr_model,
            settings.aws_region,
            settings.ocr_check,
            Path(tempfile.gettempdir()) / "sdrag-ocr-cache",
        ),
    )
    signal.signal(signal.SIGTERM, _on_sigterm)
    queue_name = settings.upload_queue_url.rsplit("/", 1)[-1]  # the last part of the URL
    log("worker_start", queue=queue_name)
    run(sqs, s3, deps)


def run(sqs, s3, deps) -> None:
    """Take and handle messages until SIGTERM arrives."""
    while not STOPPING.is_set():
        # wait up to 20 s for one message; once received it is hidden from others for HOLD_S
        r = sqs.receive_message(
            QueueUrl=settings.upload_queue_url,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=20,
            VisibilityTimeout=HOLD_S,
            AttributeNames=["ApproximateReceiveCount"],
        )
        for message in r.get("Messages", []):
            # The message arrived while we waited, after SIGTERM. Hand it back at once
            # so another task can take it now.
            if STOPPING.is_set():
                _retry_in(sqs, message["ReceiptHandle"], 0)
                continue
            try:
                handle(message, sqs, s3, deps)
            except Exception as e:  # noqa: BLE001 - one message must not stop the worker
                log("error", path="worker", error=f"{type(e).__name__}: {e}"[:500])
                _retry_in(sqs, message["ReceiptHandle"], 60)


def _retry_in(sqs, receipt: str, seconds: int) -> None:
    """Make the message visible again after `seconds`. (The queue counts each delivery,
    and sends the message to its DLQ after too many.)"""
    try:
        sqs.change_message_visibility(
            QueueUrl=settings.upload_queue_url,
            ReceiptHandle=receipt,
            VisibilityTimeout=seconds,
        )
    # A failure here means the handle is out of date. The message then becomes visible
    # again by itself when its hidden time runs out.
    except Exception as e:  # noqa: BLE001
        log("error", path="worker-visibility", error=f"{type(e).__name__}: {e}"[:300])


class Heartbeat:
    """While a job runs, keep its message hidden by renewing the hold every minute.

    Without this, a long scan could be handed to the other worker while this one still
    works on it. It would then be OCR'd twice, and this worker's delete would fail
    because its handle is out of date. A task killed in the middle of a job stops
    renewing, so its file is retried within HOLD_S seconds."""

    def __init__(self, sqs, receipt: str, every: int = RENEW_S, extend: int = HOLD_S) -> None:
        self.sqs = sqs
        self.receipt = receipt  # the received message's handle
        self.every = every  # seconds between renewals
        self.extend = extend  # each renewal hides the message this many seconds from now
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        # wait `every` seconds; stop.wait returns True (ending the loop) once stop is set
        while not self.stop.wait(self.every):
            _retry_in(self.sqs, self.receipt, self.extend)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc) -> None:
        self.stop.set()
        # A renewal that is still running must not land after the caller's own change.
        # If it did, a retry would wait HOLD_S (5 minutes) instead of 1 minute. So wait
        # for it to finish, however long the SQS call takes. (botocore's timeouts put
        # an upper limit on that.)
        self.thread.join()


def _give_up(deps, job: dict, error: str) -> None:
    """Give up on a file that no try could process. Its chunks are removed from the
    index (a busy index may have taken some batches). Its status becomes "failed". An
    "ingest" log line is written, as for every other outcome (worker/job.py), so the
    evaluators' upload log shows how the file ended."""
    _remove_chunks(deps, f"u-{job['doc_id']}")
    # "finished" is recorded as for every other outcome: eval/upload_bench.py uses it
    # to time the run.
    deps.store.update_document(
        job["user"], job["doc_id"], status="failed", stage="", error=error, finished=time.time()
    )
    log(
        "ingest",
        user=user_hash(job["user"]),
        doc_id=job["doc_id"],
        status="failed",
        stage="",
        error=error,
    )


def _status(deps, job: dict) -> str | None:
    """The status recorded for this job's file, or None if there is no record."""
    for d in deps.store.documents(job["user"]):
        if d.get("id") == job["doc_id"]:
            return d.get("status")
    return None


def handle(message: dict, sqs, s3, deps) -> None:
    """Process one message: download the file, run the job, then delete the message
    or schedule a retry."""
    job = json.loads(message["Body"])
    receipt = message["ReceiptHandle"]
    # how many times SQS has handed out this message, this time included
    attributes = message.get("Attributes", {})
    receives = int(attributes.get("ApproximateReceiveCount", "1"))
    # Every try died in the middle of the job (out of memory, or the task was stopped).
    if receives > MAX_TRIES:
        # Or the last try finished the file but could not delete the message: then its
        # outcome stands (done: its chunks stay; failed: its own reason stays).
        if _status(deps, job) not in ("done", "failed"):
            _give_up(deps, job, "처리 도중 작업이 멈췄습니다 (재시도 끝)")
        sqs.delete_message(QueueUrl=settings.upload_queue_url, ReceiptHandle=receipt)
        return
    last_try = receives >= MAX_TRIES
    set_task_protection(True)
    try:
        # a temporary folder for the file (deleted afterwards), and the message kept
        # hidden from other workers while the job runs
        with tempfile.TemporaryDirectory() as tmp, Heartbeat(sqs, receipt):
            path = Path(tmp) / Path(job["filename"]).name
            try:
                s3.download_file(settings.upload_bucket, job["key"], str(path))
            except Exception as e:  # noqa: BLE001 - leave the message for a retry
                # the download failed: record "retrying" and try again later
                log(
                    "error",
                    path="worker-download",
                    doc_id=job.get("doc_id"),
                    error=f"{type(e).__name__}: {e}"[:500],
                )
                # stage is cleared: a try that died in the middle may have left one set
                result = {"status": "retrying", "stage": "", "error": "파일을 내려받지 못했습니다"}
                # "retrying", not "queued": the user sees the file was tried
                deps.store.update_document(job["user"], job["doc_id"], **result)
                log("ingest", user=user_hash(job["user"]), doc_id=job["doc_id"], **result)
            else:
                result = process(job["user"], job["doc_id"], path, job["filename"], deps)
        if result["status"] == "retrying" and last_try:
            # This was the last try. Say "failed" instead of "retrying" forever, and
            # delete the message.
            reason = result.get("error") or "처리하지 못했습니다"
            _give_up(deps, job, reason + " (재시도 끝)")
            sqs.delete_message(QueueUrl=settings.upload_queue_url, ReceiptHandle=receipt)
        elif result["status"] == "retrying":  # try again in a minute
            _retry_in(sqs, receipt, 60)
        else:
            sqs.delete_message(QueueUrl=settings.upload_queue_url, ReceiptHandle=receipt)
    finally:
        set_task_protection(False)


if __name__ == "__main__":
    main()
