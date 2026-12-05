"""Ingest one uploaded file. The steps are: parse it (with OCR for scanned pages),
cut it into chunks, embed the chunks, and add them to the search index.

These are the same steps as the corpus pipeline (ingest/pipeline.py), but for one
user's file. Its chunks are indexed with owner = the user, so only that user can
search them. The document's status moves from queued to processing, and then to done,
failed or retrying (tried again later). The time of each stage is recorded, because the
brief asks for ingestion throughput and duration.

Queues: in AWS, the API sends one SQS message per file, and the worker service
(worker/main.py) waits for messages on the queue. Locally there is no queue URL, so
the API runs the job in a thread pool instead. Either way, the job is ``process``.
"""

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sdrag.common.config import settings
from sdrag.common.logs import log, user_hash
from sdrag.common.text import is_korean
from sdrag.ingest.chunk import chunk_structure, embed_input
from sdrag.ingest.corpus import DocInfo
from sdrag.ingest.parse import UnreadableFile, parse, sniff_format
from sdrag.retrieval.index import IndexNotReady, bulk_index, ensure_index, to_source

ALLOWED = {".pdf", ".docx", ".hwpx"}


def _transient(e: Exception) -> bool:
    """True when the error is a passing one (a busy or unreachable service), so that
    another try later may work."""
    from botocore.exceptions import ClientError, HTTPClientError
    from botocore.exceptions import ConnectionError as BotoConnectionError
    from opensearchpy import ConnectionError as SearchConnectionError
    from opensearchpy import TransportError
    from opensearchpy.helpers import BulkIndexError

    from sdrag.ingest.ocr import TRANSIENT_CODES, OcrError
    from sdrag.retrieval.index import RETRYABLE

    # The service could not be reached, or timed out, even after botocore's own retries
    # (Titan, DynamoDB, S3). BedrockVisionOcr and TextractOcr already count these as
    # passing errors too.
    if isinstance(e, SearchConnectionError | BotoConnectionError | HTTPClientError):
        return True
    # The index is not ready: for some minutes after a fresh deploy (the nori plugin),
    # or until someone fixes it.
    if isinstance(e, IndexNotReady):
        return True
    if isinstance(e, OcrError):
        return e.transient
    # Some chunks were refused. It is a passing error only if every refusal was a 429
    # ("too busy") from the search node.
    if isinstance(e, BulkIndexError):
        for x in e.errors:
            # Each error looks like {"<action>": {details}}. Take the details of its one
            # action.
            details = next(iter(x.values()), {})
            if details.get("status") != 429:
                return False
        return True
    if isinstance(e, TransportError):
        return e.status_code in RETRYABLE
    if isinstance(e, ClientError):
        code = e.response.get("Error", {}).get("Code")
        return code in (
            *TRANSIENT_CODES,
            "ProvisionedThroughputExceededException",  # DynamoDB
            "RequestLimitExceeded",
            "SlowDown",  # S3
        )
    return False


def _shown(e: Exception) -> str:
    """The error message the user sees. UnreadableFile messages are already written for
    the user. A damaged or password-protected file gets its own message too. Any other
    error is shown only by its type; the details go to the log only."""
    import zipfile

    if isinstance(e, UnreadableFile):
        return str(e)
    if isinstance(e, zipfile.BadZipFile):
        return "파일이 손상되었거나 암호가 걸려 있어 열 수 없습니다"
    return f"처리 중 오류 ({type(e).__name__})"


def index_id(doc_id: str) -> str:
    """An upload's id in the search index. "u-" keeps it apart from the corpus ids."""
    return f"u-{doc_id}"


def remove_chunks(deps, index_doc_id: str, keep: list[str] | None = None) -> None:
    """Delete a document's chunks from the index, except the chunk ids in `keep`.
    `index_doc_id` is the document's id in the index ("u-<id>" for an upload), not the
    plain id that the store uses."""
    query: dict = {"term": {"doc_id": index_doc_id}}
    if keep:
        # this document's chunks, but not the ones in `keep`
        query = {"bool": {"filter": [query], "must_not": [{"ids": {"values": keep}}]}}
    try:
        deps.client.delete_by_query(
            index=deps.index, body={"query": query}, refresh=True, conflicts="proceed"
        )
    # A failure here is only logged: the job's own failure is already being reported.
    except Exception as e:  # noqa: BLE001
        log(
            "error",
            path="ingest-cleanup",
            doc_id=index_doc_id,
            error=f"{type(e).__name__}: {e}"[:300],
        )


def detect_lang(text: str) -> str:
    """The language of an upload ("ko" or "en"), judged from its first 20,000
    characters (common/text.is_korean)."""
    return "ko" if is_korean(text[:20000]) else "en"


def process(user: str, doc_id: str, path: Path, filename: str, deps) -> dict:
    """Run the whole job for one uploaded file, and return its result.

    deps is an object with: store, client (OpenSearch), index, embedder and ocr."""
    # not_queued=False: the API marks a file whose send failed, but a send that timed
    # out may still have reached the queue; a file a worker runs counts after all
    deps.store.update_document(user, doc_id, status="processing", stage="parsing", not_queued=False)
    t0 = time.perf_counter()

    # Show OCR progress in the document's status, every 5 pages and at the last page.
    def ocr_progress(done: int, total: int) -> None:
        if done == total or done % 5 == 0:
            deps.store.update_document(user, doc_id, stage=f"OCR {done}/{total}")

    try:
        # Check the index first. For some minutes after a fresh deploy it cannot take
        # chunks. A retry then should not pay for the OCR and the embeddings again.
        ensure_index(deps.client, deps.index, settings.embed_dims)
        parsed = parse(path, ocr=deps.ocr, progress=ocr_progress)
        t1 = time.perf_counter()
        full = "\n".join(b.text for b in parsed.blocks)  # the whole text, for its language
        # A PDF is reported as a scan when at least half of its pages needed OCR.
        pages = set()  # the page numbers that have text (DOCX/HWPX blocks have none)
        for b in parsed.blocks:
            if b.page:
                pages.add(b.page)
        ocr_page_set = set(parsed.ocr_pages)  # parse lists each OCR'd page once
        if ocr_page_set and 2 * len(ocr_page_set) >= max(1, len(pages)):
            file_type = "scan"
        else:
            file_type = sniff_format(path)  # "pdf", "docx" or "hwpx"
        meta = DocInfo(index_id(doc_id), detect_lang(full), filename, file_type, ("upload",), path)
        chunks = chunk_structure(parsed, meta.id)
        if not chunks:
            raise UnreadableFile(
                "문서에서 글자를 찾지 못했습니다 (빈 문서이거나 읽을 수 없는 이미지)"
            )
        deps.store.update_document(user, doc_id, stage=f"embedding {len(chunks)} chunks")
        texts = [embed_input(c, meta.title) for c in chunks]  # what each vector is made from
        vectors = deps.embedder.embed(texts)
        t2 = time.perf_counter()
        deps.store.update_document(user, doc_id, stage="indexing")
        # One index record per chunk: its text, its vector and the document's details.
        sources = []
        for c, v in zip(chunks, vectors, strict=True):
            sources.append(to_source(meta, c, v, ocr_page_set, owner=user))
        bulk_index(deps.client, deps.index, sources)
        # An earlier try of this file may have indexed more chunks, because its OCR read
        # a page differently. Delete those extra ones, or they would stay searchable
        # next to this result.
        remove_chunks(deps, meta.id, keep=[c.id for c in chunks])
        t3 = time.perf_counter()
        result = {
            "status": "done",
            "stage": "",
            "doc": meta.id,
            "chunks": len(chunks),
            # pages where OCR failed or found no text
            "unread_pages": len(parsed.needs_ocr_pages),
            "lang": meta.lang,
            "file_type": file_type,
            "ocr_pages": len(ocr_page_set),
            "ocr_replaced": len(parsed.ocr_replaced_pages),
            "parse_s": round(t1 - t0, 2),
            "embed_s": round(t2 - t1, 2),
            "index_s": round(t3 - t2, 2),
            "finished": time.time(),
        }
    except Exception as e:  # noqa: BLE001 - a bad file must not stop the worker
        # A busy or unreachable service is worth another try (the queue delivers the
        # message again). A file that cannot be parsed is not.
        transient = _transient(e)
        # UnreadableFile messages are written for the user. Any other error is shown by
        # its type only, with the details in the log.
        shown = _shown(e)
        log("error", path="ingest", doc_id=doc_id, error=f"{type(e).__name__}: {e}"[:1000])
        # Chunks already indexed must not stay searchable. (On a retry they stay: the
        # next try replaces them.)
        if transient:
            status = "retrying"
        else:
            remove_chunks(deps, index_id(doc_id))
            status = "failed"
        result = {
            "status": status,
            "stage": "",
            "error": shown[:300],
            "finished": time.time(),
        }
    record_result(deps, user, doc_id, result)
    return result


def record_result(deps, user: str, doc_id: str, result: dict) -> None:
    """Store a try's result in the document's record, and write its "ingest" log line
    (the evaluators' upload log)."""
    deps.store.update_document(user, doc_id, **result)
    logged = dict(result)
    logged.pop("finished", None)  # the log line has its own time
    log("ingest", user=user_hash(user), doc_id=doc_id, **logged)


def give_up(deps, user: str, doc_id: str, error: str) -> None:
    """Give up on a file that no try could process. Its chunks are removed from the
    index (a busy index may have taken some batches). Its status becomes "failed". An
    "ingest" log line is written, as for every other outcome, so the evaluators' upload
    log shows how the file ended. Used by the SQS worker (worker/main.py) and by
    LocalQueue below."""
    remove_chunks(deps, index_id(doc_id))
    # "finished" is recorded as for every other outcome: eval/upload_bench.py uses it
    # to time the run.
    deps.store.update_document(
        user, doc_id, status="failed", stage="", error=error, finished=time.time()
    )
    log("ingest", user=user_hash(user), doc_id=doc_id, status="failed", stage="", error=error)


# Local runs: how many times a file is tried, and the wait between tries. In AWS the
# queue does this (worker/main.py MAX_TRIES, a retry after 60 s).
LOCAL_TRIES = 3
LOCAL_RETRY_S = 10


class LocalQueue:
    """Runs jobs in threads inside the API process. For local development only."""

    def __init__(self, deps, workers: int = 4, retry_s: float = LOCAL_RETRY_S) -> None:
        self.deps = deps
        self.pool = ThreadPoolExecutor(workers)
        self.retry_s = retry_s

    def send(self, user: str, doc_id: str, path: Path, filename: str) -> None:
        self.pool.submit(self._run, user, doc_id, path, filename)

    def _run(self, user: str, doc_id: str, path: Path, filename: str) -> None:
        """Process the file as the SQS worker does: a passing failure (a busy service,
        the index not ready yet) is tried again, and after the last try the file is
        marked failed. Without this a file stayed "retrying" for ever, and the same file
        could not be uploaded again. The local copy is deleted at the end, as
        SqsQueue.send deletes it once it is in S3."""
        try:
            for attempt in range(1, LOCAL_TRIES + 1):
                try:
                    result = process(user, doc_id, path, filename, self.deps)
                except Exception as e:  # noqa: BLE001 - e.g. the store, before process's own try
                    # In AWS the message would come back; here it is a passing failure
                    log(
                        "error",
                        path="local-queue",
                        doc_id=doc_id,
                        error=f"{type(e).__name__}: {e}"[:300],
                    )
                    result = {"status": "retrying", "error": "처리하지 못했습니다"}
                if result["status"] != "retrying":
                    return
                if attempt < LOCAL_TRIES:
                    time.sleep(self.retry_s)
            # the last try was a passing failure too: give up, as worker/main.py does
            error = (result.get("error") or "처리하지 못했습니다") + " (재시도 끝)"
            give_up(self.deps, user, doc_id, error)
        finally:
            path.unlink(missing_ok=True)

    def wake(self, files: int = 1) -> None:
        pass  # nothing to wake: the threads are always there
