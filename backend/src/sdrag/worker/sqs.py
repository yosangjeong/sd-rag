"""The upload queue in AWS. The file goes to S3, a message goes to SQS, and a worker
task takes the message.

The API stays quick to answer, however many files are sent. It only stores the files
and puts messages on the queue. Worker tasks (worker/main.py) do the slow work: parse,
embed and index. More worker tasks can be started to handle more files at once.

A job that fails for a passing reason is tried again (3 tries, worker/main.py). If the
task died during every try, the file is marked failed on the next delivery. Only a
message that even that delivery could not handle reaches the dead-letter queue (DLQ).

Waking the worker: the service adds tasks based on how many messages wait in the
queue. But the alarm behind this looks at 5-minute periods. So the first file of a
batch waited 4-5 minutes for a task to start (rehearsal deploy, 2026-11-12), and the
next tasks took as long again. Now, after putting the messages on the queue, the API
raises the worker service to one task per FILES_PER_WORKER files (at most
MAX_WORKERS). It never lowers the number. The queue alarm takes it back to zero when
the queue is empty.
"""

import json
import math
from pathlib import Path

import boto3

# MAX_WORKERS is the service's maximum (infra/stacks/app.py). It is two, because in the
# rehearsal a t3.small search node refused bulk requests (429) from four workers at once.
FILES_PER_WORKER = 10
MAX_WORKERS = 2


class SqsQueue:
    """Sends uploads to the worker through S3 and SQS, and wakes the worker service."""

    def __init__(
        self, queue_url: str, bucket: str, region: str, cluster: str = "", service: str = ""
    ) -> None:
        self.url = queue_url
        self.bucket = bucket
        self.sqs = boto3.client("sqs", region_name=region)
        self.s3 = boto3.client("s3", region_name=region)
        self.ecs = boto3.client("ecs", region_name=region)
        # the worker's ECS cluster and service (if empty, the worker is not woken)
        self.cluster = cluster
        self.service = service

    def send(self, user: str, doc_id: str, path: Path, filename: str) -> None:
        """Upload the file to S3, delete the local copy, and queue a message for it."""
        key = f"uploads/{doc_id}/{filename}"
        self.s3.upload_file(str(path), self.bucket, key)
        path.unlink(missing_ok=True)
        body = {"user": user, "doc_id": doc_id, "key": key, "filename": filename}
        self.sqs.send_message(QueueUrl=self.url, MessageBody=json.dumps(body))

    def wake(self, files: int = 1) -> None:
        """Start enough worker tasks for a batch of `files` (see the top of this file)."""
        if not (self.cluster and self.service):
            return
        want = min(MAX_WORKERS, math.ceil(files / FILES_PER_WORKER))  # tasks wanted
        found = self.ecs.describe_services(cluster=self.cluster, services=[self.service])
        s = found["services"][0]
        if s["desiredCount"] < want:  # only raised here, never lowered
            self.ecs.update_service(cluster=self.cluster, service=self.service, desiredCount=want)
