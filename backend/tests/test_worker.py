"""worker/main.handle: what happens to the message and the record after a job."""

from types import SimpleNamespace
from unittest import mock

from sdrag.api.store import MemoryStore
from sdrag.worker import main as w


class Sqs:
    def __init__(self) -> None:
        self.deleted, self.later = [], []

    def delete_message(self, QueueUrl, ReceiptHandle):
        self.deleted.append(ReceiptHandle)

    def change_message_visibility(self, QueueUrl, ReceiptHandle, VisibilityTimeout):
        self.later.append(VisibilityTimeout)


def _run(receives: int, result: dict | None, status: str = "processing"):
    store = MemoryStore()
    store.put_document("u1", {"id": "d1", "status": status, "stage": "parsing"})
    deps = SimpleNamespace(store=store, client=mock.Mock(), index="i")
    sqs, s3 = Sqs(), mock.Mock()
    m = {"Body": '{"user": "u1", "doc_id": "d1", "filename": "a.pdf", "key": "k"}',
         "ReceiptHandle": "r", "Attributes": {"ApproximateReceiveCount": str(receives)}}  # fmt: skip
    with mock.patch.object(w, "process", return_value=result) as process, \
         mock.patch.object(w, "set_task_protection"):  # fmt: skip
        w.handle(m, sqs, s3, deps)
    doc = next(d for d in store.documents("u1") if d["id"] == "d1")
    doc["removed"] = [c.kwargs["body"]["query"] for c in deps.client.delete_by_query.call_args_list]
    return doc, sqs, process


def test_done_deletes_the_message():
    doc, sqs, _ = _run(1, {"status": "done"})
    assert sqs.deleted == ["r"] and doc["removed"] == []


def test_a_passing_failure_is_tried_again_in_a_minute():
    _, sqs, _ = _run(1, {"status": "retrying", "error": "x"})
    assert sqs.deleted == [] and sqs.later == [60]


def test_the_last_try_marks_failed_and_deletes():
    doc, sqs, _ = _run(w.MAX_TRIES, {"status": "retrying", "error": "바쁨"})
    assert doc["status"] == "failed" and doc["error"].endswith("(재시도 끝)")
    assert sqs.deleted == ["r"]
    # what a busy index took before it refused is removed, and no stage is left
    assert doc["removed"] == [{"term": {"doc_id": "u-d1"}}] and doc["stage"] == ""


def test_a_delivery_after_every_try_died_marks_failed_without_running():
    doc, sqs, process = _run(w.MAX_TRIES + 1, None)
    process.assert_not_called()
    assert doc["status"] == "failed" and "멈췄습니다" in doc["error"]
    assert sqs.deleted == ["r"] and doc["removed"] == [{"term": {"doc_id": "u-d1"}}]


def test_a_late_delivery_of_a_file_already_done_keeps_it():
    # the last try finished the file but its delete_message failed, so SQS sent it again
    doc, sqs, process = _run(w.MAX_TRIES + 1, None, status="done")
    process.assert_not_called()
    assert doc["status"] == "done" and doc["removed"] == []  # chunks kept
    assert sqs.deleted == ["r"]
    # a file that failed for its own reason keeps that reason
    doc, sqs, _ = _run(w.MAX_TRIES + 1, None, status="failed")
    assert doc["status"] == "failed" and "멈췄습니다" not in doc.get("error", "")


def test_a_final_failure_writes_the_ingest_line_like_every_outcome():
    from sdrag.worker import job  # give_up, which writes the line, is in job.py

    for receives, result in (
        (w.MAX_TRIES, {"status": "retrying", "error": "바쁨"}),
        (w.MAX_TRIES + 1, None),
    ):
        with mock.patch.object(job, "log") as log:
            _run(receives, result)
        ingest = [c.kwargs for c in log.call_args_list if c.args == ("ingest",)]
        assert len(ingest) == 1 and ingest[0]["status"] == "failed" and ingest[0]["doc_id"] == "d1"


class Indices:
    """Just enough of client.indices: an index that is missing, ours, or one OpenSearch
    made by itself from a write (dynamic mapping: the vector as plain floats)."""

    def __init__(self, state: str, create_fails: bool = False) -> None:
        self.state, self.create_fails, self.created = state, create_fails, []

    def exists(self, index):
        return self.state != "missing"

    def create(self, index, body):
        if self.create_fails:  # the nori package still associating after a deploy
            raise RuntimeError("failed to find analyzer [nori]")
        self.created.append(body["mappings"]["properties"]["embedding"]["type"])
        self.state = "ours"

    def get_mapping(self, index):
        kind = "knn_vector" if self.state == "ours" else "float"
        return {index: {"mappings": {"properties": {"embedding": {"type": kind}}}}}


def _process(tmp_path, indices: Indices):
    from docx import Document

    from sdrag.worker import job

    path = tmp_path / "a.docx"
    d = Document()
    d.add_paragraph("제1조(목적) 이 법은 근로조건의 기준을 정한다.")
    d.save(path)
    store = MemoryStore()
    store.put_document("u1", {"id": "d1", "status": "queued"})
    embedded = []
    embedder = SimpleNamespace(
        embed=lambda texts: embedded.append(len(texts)) or [[0.1] * 4 for _ in texts]
    )
    deps = SimpleNamespace(store=store, client=mock.Mock(indices=indices), index="i",
                           embedder=embedder, ocr=None)  # fmt: skip
    with mock.patch.object(job, "bulk_index") as bulk:
        result = job.process("u1", "d1", path, "a.docx", deps)
    return result, bulk.call_count, embedded


def test_the_worker_creates_a_missing_index_with_its_mapping_before_writing(tmp_path):
    # a write to a missing index made OpenSearch create it with guessed mappings
    indices = Indices("missing")
    result, writes, _ = _process(tmp_path, indices)
    assert result["status"] == "done" and writes == 1 and indices.created == ["knn_vector"]


def test_the_worker_waits_while_the_index_cannot_take_chunks(tmp_path):
    for indices in (Indices("dynamic"), Indices("missing", create_fails=True)):
        result, writes, embedded = _process(tmp_path, indices)
        assert result["status"] == "retrying" and writes == 0
        assert embedded == []  # checked before the paid steps, not after


class PollSqs(Sqs):
    """Hands out the given batches, then sets STOPPING (the test's SIGTERM)."""

    def __init__(self, batches, stop_after: int) -> None:
        super().__init__()
        self.batches, self.stop_after, self.polls = list(batches), stop_after, []

    def receive_message(self, **kw):
        self.polls.append(kw)
        if len(self.polls) >= self.stop_after:
            w.STOPPING.set()
        return {"Messages": self.batches.pop(0) if self.batches else []}


def _poll(batches, stop_after):
    w.STOPPING.clear()
    sqs = PollSqs(batches, stop_after)
    try:
        with mock.patch.object(w, "handle") as handle:
            w.run(sqs, mock.Mock(), SimpleNamespace())
    finally:
        w.STOPPING.clear()
    return sqs, handle


def test_a_received_message_is_held_minutes_not_the_queue_timeout():
    sqs, handle = _poll([[{"ReceiptHandle": "r1"}]], stop_after=2)
    assert sqs.polls[0]["VisibilityTimeout"] == w.HOLD_S == 300
    assert handle.call_count == 1


def test_after_sigterm_the_worker_takes_no_new_message():
    sqs, handle = _poll([[{"ReceiptHandle": "r1"}], [{"ReceiptHandle": "r2"}]], stop_after=1)
    # the message that arrived during the poll is handed back at once, not processed
    handle.assert_not_called()
    assert sqs.later == [0]
    assert len(sqs.polls) == 1


def test_the_heartbeat_renews_within_the_hold():
    hb = w.Heartbeat(Sqs(), "r")
    assert hb.every < hb.extend == w.HOLD_S


def test_the_local_queue_tries_again_then_marks_the_file_failed(tmp_path):
    # Locally there is no SQS to deliver the file again: it stayed "retrying" for ever.
    from sdrag.worker import job

    store = MemoryStore()
    store.put_document("u1", {"id": "d1", "status": "queued"})
    deps = SimpleNamespace(store=store, client=mock.Mock(), index="i")
    path = tmp_path / "a.pdf"
    path.write_bytes(b"%PDF")
    q = job.LocalQueue(deps, workers=1, retry_s=0)
    busy = {"status": "retrying", "stage": "", "error": "검색 서버가 바쁩니다"}

    def first_busy(user, doc_id, p, name, d):
        if process.call_count < 2:
            d.store.update_document(user, doc_id, **busy)
            return busy
        d.store.update_document(user, doc_id, status="done")
        return {"status": "done"}

    with mock.patch.object(job, "process", side_effect=first_busy) as process:
        q.send("u1", "d1", path, "a.pdf")
        q.pool.shutdown(wait=True)
    assert process.call_count == 2 and store.documents("u1")[0]["status"] == "done"
    assert not path.exists()  # the local copy is deleted, as SqsQueue does

    path.write_bytes(b"%PDF")
    q = job.LocalQueue(deps, workers=1, retry_s=0)
    with mock.patch.object(job, "process", return_value=busy) as process:
        q.send("u1", "d1", path, "a.pdf")
        q.pool.shutdown(wait=True)
    doc = store.documents("u1")[0]
    assert process.call_count == job.LOCAL_TRIES
    assert doc["status"] == "failed" and doc["error"].endswith("(재시도 끝)")

    # process itself raises (the store, before its own try): tried again, then failed
    path.write_bytes(b"%PDF")
    store.put_document("u1", {"id": "d1", "status": "queued"})
    q = job.LocalQueue(deps, workers=1, retry_s=0)
    with mock.patch.object(job, "process", side_effect=RuntimeError("store down")) as process:
        q.send("u1", "d1", path, "a.pdf")
        q.pool.shutdown(wait=True)
    assert process.call_count == job.LOCAL_TRIES
    assert store.documents("u1")[0]["status"] == "failed"
