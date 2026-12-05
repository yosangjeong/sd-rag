"""The HTTP API, built with FastAPI. To run it locally: uvicorn sdrag.api.main:app

The endpoints are listed below. Every endpoint except /health needs a signed-in user
(see auth.py).

- POST /api/chat                 ask; answers with citations; stored in the conversation
- POST /api/chat/stream          the same, streamed as NDJSON (stages, answer pieces, result)
- GET  /api/conversations        the user's conversations
- GET  /api/conversations/{id}   one conversation with its messages
- POST /api/documents            upload files (PDF, DOCX, HWPX; many at once)
- GET  /api/documents            the user's uploads and their processing status
- GET  /api/library              documents the user can search (to scope a question)
- GET  /api/logs/{preset}        fixed log queries, for the evaluators group only
- GET  /api/me                   the signed-in user (hash) and whether an evaluator
- GET  /api/source/{chunk_id}    the text of a cited chunk, to show where it is

How users are kept apart:
- The user id comes only from the verified sign-in token.
- Searches only look at the user's own documents and the public corpus (service.py).
- Stored records are keyed by the user (store.py).
- /api/source refuses to return chunks that belong to other users.

Every request gets a request id. Each step of the request is logged with that id
(common/logs.py). Each search, source view and log query also writes an audit record.
"""

import hashlib
import json
import os
import queue
import re
import threading
import time
import uuid
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from sdrag.api import logs_api
from sdrag.api.auth import current_claims, current_evaluator, current_user, is_evaluator
from sdrag.api.store import DynamoStore, MemoryStore, new_id
from sdrag.common.config import settings
from sdrag.common.llm import BedrockChat
from sdrag.common.logs import log, user_hash
from sdrag.common.search_client import make_client
from sdrag.ingest.ocr import build_ocr
from sdrag.retrieval.embed import TitanEmbedder
from sdrag.retrieval.index import PUBLIC, create_index, list_documents
from sdrag.service import RagService
from sdrag.worker.job import ALLOWED, LocalQueue

MAX_FILES, MAX_FILE_MB = 100, 50
# How many files one user can upload in 24 hours. The limit exists because OCR costs
# money: each scanned page goes to Qwen3-VL and is checked by Textract. The brief asks
# for 50+ files uploaded at once, so the limit is one full request (MAX_FILES).
# Accounts are made by the admin only; users cannot sign themselves up.
MAX_DAY_FILES = MAX_FILES
# The file name becomes part of a disk path and of an S3 key.
# Linux allows at most 255 bytes per name.
MAX_NAME_BYTES = 200
# The largest body of one upload request, in MB. The web page sends 10 files per
# request (500 MB at most). 100 files in one request still pass if they are 10 MB each
# on average. Starlette writes the whole body to disk before our code runs, so the size
# is checked while the body arrives (the task's disk is 20 GB).
MAX_REQUEST_MB = 1024
# The largest body of any other request (a question is at most 2,000 characters and 50
# document ids, under 20 KB). FastAPI reads a JSON body into memory before it checks the
# sign-in, so without this a request with no token could fill the API's 1 GB of memory.
MAX_OTHER_KB = 1024
# the only path that takes the large limit above
UPLOAD_PATH = "/api/documents"


@lru_cache(maxsize=1)
def get_deps() -> SimpleNamespace:
    """Build the clients once per process. They are safe to share between threads, and
    they keep their connections open."""
    # 30 s timeout: CloudFront gives a whole request 60 s
    client = make_client(settings.opensearch_url, settings.aws_region, 30)
    embedder = TitanEmbedder(settings.embed_model, settings.aws_region, settings.embed_dims)
    # A request has 60 s at CloudFront, so one model call gets 30 s and 3 attempts.
    chat = BedrockChat(settings.llm_model, settings.aws_region, read_timeout=30, attempts=3)
    if settings.table:
        store = DynamoStore(settings.table, settings.aws_region)
    else:
        store = MemoryStore()  # local runs: records kept in memory only
    ocr = build_ocr(settings.ocr_model, settings.aws_region, settings.ocr_check)
    service = RagService(client, settings.index, embedder, chat)
    deps = SimpleNamespace(
        client=client,
        embedder=embedder,
        store=store,
        index=settings.index,
        ocr=ocr,
        service=service,
    )
    if settings.upload_queue_url:
        from sdrag.worker.sqs import SqsQueue

        deps.queue = SqsQueue(
            settings.upload_queue_url,
            settings.upload_bucket,
            settings.aws_region,
            settings.worker_cluster,
            settings.worker_service,
        )
    else:
        deps.queue = LocalQueue(deps)
    return deps


@asynccontextmanager
async def lifespan(app: FastAPI):
    # If the search service is down, the API must still start, because health checks,
    # sign-in and logs do not need it. The error is logged, and searches fail until the
    # index can be reached.
    try:
        # does nothing if the index already exists
        create_index(get_deps().client, settings.index, settings.embed_dims)
    except Exception as e:  # noqa: BLE001
        log("error", path="startup", error=f"create_index: {type(e).__name__}: {e}")
    yield


app = FastAPI(title="SD RAG API", version="0.2.0", lifespan=lifespan)
# Locally, the page comes from the Vite dev server on another port, so the browser needs
# CORS. In AWS the page and /api/* share one origin, so CORS is not needed there.
if settings.env == "local":
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type", "X-Dev-User", "X-Dev-Groups"],
    )


class _BodyTooLarge(Exception):
    pass


def sign_in_error(headers: dict[str, str]) -> HTTPException | None:
    """The 401 error for a request that is not signed in, or None if it is. The same
    check as the endpoints' Depends(current_user), but run on the headers alone."""
    try:
        current_user(
            headers.get("authorization"), headers.get("x-dev-user"), headers.get("x-dev-groups")
        )
    except HTTPException as e:
        return e
    return None


class BodyLimit:
    """Answer 413 ("too large") to a request body over the limit, before it is read into
    memory or written to disk. The limit is `upload_limit` bytes for `upload_path` and
    `limit` bytes for every other path (`upload_limit` not given: `limit` everywhere).
    If the request states its size (Content-Length), it is refused at once. If it does
    not (chunked upload), it is cut off as soon as it passes the limit.

    On `upload_path` the sign-in is checked first, with `sign_in` (a function that takes
    the headers and returns an error or None). FastAPI reads a multipart body before it
    runs Depends(current_user), so without this a request with no token could still
    write up to `upload_limit` bytes to disk before its 401."""

    def __init__(
        self,
        app,
        limit: int,
        upload_limit: int | None = None,
        upload_path: str = "",
        sign_in=None,
    ):
        self.app = app
        self.limit = limit
        self.upload_limit = upload_limit
        self.upload_path = upload_path
        self.sign_in = sign_in

    def limit_for(self, path: str) -> int:
        if self.upload_limit is not None and path == self.upload_path:
            return self.upload_limit
        return self.limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        # POST only: a browser's CORS preflight (OPTIONS, locally) carries no token
        is_upload = scope["path"] == self.upload_path and scope["method"] == "POST"
        if self.sign_in is not None and is_upload:
            headers = {}
            for name, value in scope["headers"]:
                headers[name.decode("latin-1")] = value.decode("latin-1")
            # in a thread: the first check fetches the user pool's keys over the network
            error = await run_in_threadpool(self.sign_in, headers)
            if error is not None:
                return await self._answer(send, error.status_code, error.detail)
        limit = self.limit_for(scope["path"])
        length = dict(scope["headers"]).get(b"content-length", b"0")
        if length.isdigit() and int(length) > limit:
            return await self._refuse(send)
        seen = 0  # body bytes received so far
        over = False  # the body went over the limit
        answered = False  # the 413 has been sent

        async def counted():
            nonlocal seen, over
            message = await receive()
            seen += len(message.get("body", b""))
            if seen > limit:
                over = True
                # FastAPI turns this into a 400 answer; tracked() below sends a 413 instead
                raise _BodyTooLarge
            return message

        async def tracked(message):
            nonlocal answered
            if not over:
                await send(message)
            elif not answered:
                answered = True
                await self._refuse(send)

        try:
            await self.app(scope, counted, tracked)
        except _BodyTooLarge:
            if not answered:
                await self._refuse(send)

    @staticmethod
    async def _refuse(send):
        await BodyLimit._answer(send, 413, "request too large")

    @staticmethod
    async def _answer(send, status: int, detail: str):
        """Send a JSON error answer {"detail": ...}, as FastAPI's own errors look."""
        body = json.dumps({"detail": detail}).encode()
        headers = [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(body)).encode()),
        ]
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": body})


app.add_middleware(
    BodyLimit,
    limit=MAX_OTHER_KB * 2**10,
    upload_limit=MAX_REQUEST_MB * 2**20,
    upload_path=UPLOAD_PATH,
    sign_in=sign_in_error,
)


@app.middleware("http")
async def request_log(request: Request, call_next):
    # We always make our own id and never take one from the client. Ids are shown in
    # responses, so a client could send another request's id and mix its own lines into
    # that request's trail in the evaluators' log view.
    request_id = uuid.uuid4().hex[:12]
    request.state.request_id = request_id
    t = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as e:
        log("error", request_id=request_id, path=request.url.path, error=f"{type(e).__name__}: {e}")
        raise
    # /health is not logged: the load balancer calls it every 15 s for each task
    if request.url.path != "/health":
        latency_ms = round(1000 * (time.perf_counter() - t))
        log(
            "request",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            latency_ms=latency_ms,
        )
    response.headers["x-request-id"] = request_id
    return response


@app.get("/health")
def health() -> dict[str, str]:
    """A simple "I am alive" check. The load balancer and ECS use it to decide whether
    the task is healthy."""
    return {"status": "ok", "env": settings.env}


class ChatIn(BaseModel):
    # at least one character that is not a space: a blank question goes no further (422)
    message: str = Field(min_length=1, max_length=2000, pattern=r"\S")
    # Our ids are short (store.new_id). No id (null) starts a new conversation; an empty
    # one is refused (422) instead of failing after the answer is made.
    conversation_id: str | None = Field(default=None, min_length=1, max_length=64)
    mode: str = Field(default="basic", pattern="^(basic|agent)$")
    # if given, search only these documents
    documents: list[str] = Field(default_factory=list, max_length=50)


def _history(deps, user: str, body: ChatIn) -> list[dict]:
    """The earlier messages of the conversation (empty for a new one)."""
    if not body.conversation_id:
        return []
    conv = deps.store.conversation(user, body.conversation_id)
    if not conv:
        raise HTTPException(404, "conversation not found")
    # only the role and text of each earlier message (not citations, times, ...)
    history = []
    for m in conv["messages"]:
        history.append({"role": m["role"], "text": m["text"]})
    return history


def _log_question(request_id: str, user: str, body: ChatIn, **extra) -> None:
    """The "question" log line of both chat endpoints (the stream one adds stream=True)."""
    log(
        "question",
        request_id=request_id,
        user=user_hash(user),
        mode=body.mode,
        question=body.message,
        scope=body.documents,
        **extra,
    )


def _finish(deps, user: str, body: ChatIn, request_id: str, reply) -> dict:
    """The last steps of both chat endpoints: write the audit record, store the
    question and the answer, and build the response body."""
    citations = [vars(c) for c in reply.answer.citations]  # each citation as a dict
    cited_docs = set()
    for c in citations:
        cited_docs.add(c["doc_id"])
    log(
        "audit",
        action="search",
        request_id=request_id,
        user=user_hash(user),
        documents=sorted(cited_docs),
    )
    now = time.time()
    conv_id = deps.store.add_message(
        user, body.conversation_id, {"role": "user", "text": body.message, "ts": now}
    )
    steps = []  # only the tool name of each agent step
    for step in reply.steps:
        steps.append({"tool": step.get("tool")})
    # the question as searched, kept only when it differs from what the user typed
    if reply.question not in ("", body.message):
        searched = reply.question
    else:
        searched = None
    msg = {
        "role": "assistant",
        "text": reply.answer.text,
        "citations": citations,
        "unchecked_figures": reply.answer.unchecked_figures,
        "mode": reply.mode,
        "steps": steps,
        "ts": time.time(),
        # the chips the page shows under an answer, kept for a reopened conversation
        "latency_ms": round(reply.latency_ms),
        "searched": searched,
    }
    deps.store.add_message(user, conv_id, msg)
    return {
        "conversation_id": conv_id,
        "answer": reply.answer.text,
        "citations": citations,
        "unchecked_figures": reply.answer.unchecked_figures,
        "mode": reply.mode,
        "latency_ms": round(reply.latency_ms),
        "steps": reply.steps,
        "searched": reply.question,
        "tokens": {"input": reply.input_tokens, "output": reply.output_tokens},
    }


@app.post("/api/chat")
def chat(body: ChatIn, request: Request, user: str = Depends(current_user)) -> dict:
    deps = get_deps()
    request_id = request.state.request_id
    history = _history(deps, user, body)
    _log_question(request_id, user, body)
    reply = deps.service.ask(user, body.message, body.mode, request_id, history, body.documents)
    return _finish(deps, user, body, request_id, reply)


@app.post("/api/chat/stream")
def chat_stream(body: ChatIn, request: Request, user: str = Depends(current_user)):
    """The same answer as /api/chat, but sent piece by piece while it is made.

    The body is one JSON object per line (NDJSON). The lines come in this order:
    - {"type": "stage", "stage": "searching" | "ranking" | "writing"} as each step starts.
    - {"type": "delta", "text": ...}: pieces of the answer as the model writes them.
      They are raw: the source numbers are not renumbered yet.
    - {"type": "rewrite"} if the figure check sends the draft back to be rewritten.
    - Last, {"type": "done", ...the /api/chat body} or {"type": "error", ...}.

    The page shows the pieces as they come, then replaces them with the final text.
    A line goes out at least every 10 seconds. CloudFront gives up after 60 s without
    a byte, so this keeps the connection open even during long searches."""
    deps = get_deps()
    request_id = request.state.request_id
    history = _history(deps, user, body)  # a 404 here is still a plain HTTP error
    _log_question(request_id, user, body, stream=True)
    # the answering thread puts events here; lines() below sends them to the browser
    events: queue.Queue = queue.Queue()
    done = object()  # a unique marker: "no more events"

    def run() -> None:
        try:
            reply = deps.service.ask(
                user,
                body.message,
                body.mode,
                request_id,
                history,
                body.documents,
                on_event=events.put,
            )
            final = {"type": "done"}
            final.update(_finish(deps, user, body, request_id, reply))
            events.put(final)
        except Exception as e:  # noqa: BLE001 - reported in the stream, logged here
            # the error goes to the browser as a line, and the details to the log
            log(
                "error",
                request_id=request_id,
                path="/api/chat/stream",
                error=f"{type(e).__name__}: {e}"[:500],
            )
            events.put(
                {"type": "error", "error": "답변을 만들지 못했습니다", "request_id": request_id}
            )
        finally:
            events.put(done)

    # answer in a thread of its own, so this request can send lines while it works
    threading.Thread(target=run, daemon=True).start()

    def lines():
        while True:
            try:
                event = events.get(timeout=10)
            except queue.Empty:  # nothing for 10 s: send a "ping" to keep the line open
                yield b'{"type": "ping"}\n'
                continue
            if event is done:
                return
            yield (json.dumps(event, ensure_ascii=False, default=str) + "\n").encode()

    return StreamingResponse(
        lines(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/conversations")
def conversations(user: str = Depends(current_user)) -> list[dict]:
    return sorted(get_deps().store.conversations(user), key=lambda c: -float(c["updated"]))


@app.get("/api/conversations/{conv_id}")
def conversation(conv_id: str, user: str = Depends(current_user)) -> dict:
    if len(conv_id) <= 64:  # our ids are short; a longer one cannot exist
        c = get_deps().store.conversation(user, conv_id)
    else:
        c = None
    if not c:
        raise HTTPException(404, "conversation not found")
    return c


def _save_capped(f: UploadFile, local: Path, limit: int) -> tuple[int, str] | None:
    """Copy the upload to disk 1 MB at a time, and stop at `limit` bytes. The file is
    never held whole in memory. Returns (size, SHA-256 of the content), or None when
    the file is larger than the limit."""
    local.parent.mkdir(parents=True, exist_ok=True)
    n = 0  # bytes read so far
    digest = hashlib.sha256()
    with local.open("wb") as out:
        while True:
            piece = f.file.read(2**20)  # 1 MB at a time
            if not piece:  # end of the file
                break
            n += len(piece)
            if n > limit:
                break
            digest.update(piece)
            out.write(piece)
    if n > limit:
        local.unlink(missing_ok=True)
        return None
    return n, digest.hexdigest()


def _looks_like(path: Path, suffix: str) -> bool:
    """Check that the file's first bytes match its extension. A PDF must have "%PDF"
    within its first 1 KB. DOCX and HWPX files are zip files, so they start with "PK".
    An old binary HWP file renamed to .hwpx is refused here with a message, instead of
    failing later in the worker."""
    with path.open("rb") as f:
        head = f.read(1024)
    if suffix == ".pdf":
        return b"%PDF" in head
    return head.startswith(b"PK")


def _safe_name(raw: str) -> str:
    """Clean the uploaded file's name. Any folder path and control characters are
    removed. The name is cut to MAX_NAME_BYTES bytes of UTF-8, keeping its extension.
    (A longer name once failed the whole batch with "File name too long".)"""
    base = Path(raw.replace("\\", "/")).name  # the last part of a path, either slash
    name = re.sub(r"[\x00-\x1f\x7f]", "", base)  # control characters out
    if not name:
        name = "file"
    stem, suffix = os.path.splitext(name)
    while len((stem + suffix).encode()) > MAX_NAME_BYTES and stem:
        stem = stem[:-1]  # one character shorter until it fits
    # never empty: name is not empty, and stem is cut only while it is too long
    return stem + suffix


def _accept(deps, user: str, f: UploadFile, name: str, have: dict, request: Request) -> dict:
    """Check, store and queue one uploaded file. Returns {"id", "file"} when the file is
    accepted, or {"file", "reason"} when it is refused."""
    suffix = Path(name).suffix.lower()  # ".pdf", ".docx", ...
    if suffix not in ALLOWED:
        return {"file": name, "reason": "only PDF, DOCX and HWPX"}
    doc_id = new_id()
    local = Path(settings.upload_dir) / user_hash(user) / doc_id / name
    try:
        saved = _save_capped(f, local, MAX_FILE_MB * 2**20)
        if saved is None:
            return {"file": name, "reason": f"over {MAX_FILE_MB} MB"}
        size, sha = saved
        if sha in have:
            local.unlink(missing_ok=True)
            return {"file": name, "reason": f"already uploaded (as {have[sha]})"}
        if not _looks_like(local, suffix):
            local.unlink(missing_ok=True)
            if suffix == ".pdf":
                reason = "not a PDF file"
            else:
                reason = (
                    "not a DOCX/HWPX file (an old .hwp/.doc renamed? save it as HWPX, DOCX or PDF)"
                )
            return {"file": name, "reason": reason}
        record = {
            "id": doc_id,
            "file": name,
            "bytes": size,
            "sha256": sha,
            "status": "queued",
            "queued": time.time(),
        }
        deps.store.put_document(user, record)
    except Exception:
        # An error nobody expected (a dropped connection, a full disk, DynamoDB down).
        # Remove the partly written file, as every refusal above does, and let
        # upload() report the error.
        local.unlink(missing_ok=True)
        raise
    have[sha] = name  # so the same file sent twice in one batch is caught too
    try:
        deps.queue.send(user, doc_id, local, name)
    except Exception as e:  # noqa: BLE001 - S3 or SQS refused it: no message, no worker
        # Mark the record failed. A record left "queued" would never move, and it would
        # block the user from sending the same file again.
        # not_queued: no work was done, so the file does not count against the daily limit
        deps.store.update_document(
            user,
            doc_id,
            status="failed",
            error="접수하지 못했습니다 (잠시 뒤 다시 올려 주세요)",
            not_queued=True,
        )
        del have[sha]
        local.unlink(missing_ok=True)
        log(
            "error",
            request_id=request.state.request_id,
            path="enqueue",
            error=f"{type(e).__name__}: {e}",
        )
        return {"file": name, "reason": "could not be queued, try again"}
    return {"id": doc_id, "file": name}


# This is a plain def (not async def). FastAPI then runs it in its thread pool, so the
# slow S3, SQS and DynamoDB calls of a large batch do not hold up other requests or
# the health check.
@app.post("/api/documents")
def upload(files: list[UploadFile], request: Request, user: str = Depends(current_user)) -> dict:
    if not files or len(files) > MAX_FILES:
        raise HTTPException(400, f"send 1 to {MAX_FILES} files")
    deps = get_deps()
    accepted = []
    rejected = []
    mine = deps.store.documents(user)  # this user's earlier uploads
    # Files already uploaded (failed ones not counted). The same content uploaded again
    # would be indexed twice. Maps the SHA-256 of the content to its file name.
    have = {}
    for x in mine:
        if x.get("sha256") and x.get("status") != "failed":
            have[x["sha256"]] = x.get("file", "")
    # how many more files this user may upload today (uploads in the last 24 hours;
    # a file that could not be queued is not counted)
    last_day = 0
    for x in mine:
        if x.get("not_queued"):
            continue
        if float(x.get("queued", 0)) > time.time() - 86400:
            last_day += 1
    left = MAX_DAY_FILES - last_day
    for f in files:
        name = _safe_name(f.filename or "file")
        if left <= 0:
            rejected.append({"file": name, "reason": f"daily limit of {MAX_DAY_FILES} files"})
            continue
        try:
            outcome = _accept(deps, user, f, name, have, request)
        except Exception as e:  # noqa: BLE001 - one file's failure must not fail the batch
            log(
                "error",
                request_id=request.state.request_id,
                path="upload",
                error=f"{type(e).__name__}: {e}"[:300],
            )
            outcome = {"file": name, "reason": "could not be saved, try again"}
        if "id" in outcome:
            accepted.append(outcome)
            left -= 1
        else:
            rejected.append(outcome)
    if accepted:
        # The page sends a selection of files 10 per request. Wake enough workers for all
        # of this user's files that are still waiting. Otherwise every request asks for
        # one worker only, and a second worker starts only when the queue alarm fires
        # (4-5 minutes later).
        waiting = 0  # this user's earlier files not finished yet
        for x in mine:
            if x.get("status") in ("queued", "processing", "retrying"):
                waiting += 1
        try:
            deps.queue.wake(waiting + len(accepted))
        except Exception as e:  # noqa: BLE001 - the queue alarm still scales the worker
            log(
                "error",
                request_id=request.state.request_id,
                path="wake",
                error=f"{type(e).__name__}: {e}",
            )
    log(
        "upload",
        request_id=request.state.request_id,
        user=user_hash(user),
        accepted=len(accepted),
        rejected=len(rejected),
    )
    return {"accepted": accepted, "rejected": rejected}


@app.get("/api/documents")
def documents(user: str = Depends(current_user)) -> list[dict]:
    return sorted(get_deps().store.documents(user), key=lambda x: -float(x.get("queued", 0)))


@app.get("/api/logs/{preset}")
def logs(
    preset: str,
    request: Request,
    minutes: int = 60,
    request_id: str = "",
    user: str = Depends(current_evaluator),
) -> list[dict]:
    """Fixed log queries for evaluator accounts (see logs_api.PRESETS)."""
    try:
        rows = logs_api.query(preset, minutes, request_id)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    except RuntimeError as e:  # the query failed or timed out: an error, not "no rows"
        raise HTTPException(502, str(e)) from e
    log(
        "audit",
        action="logs",
        request_id=request.state.request_id,
        user=user_hash(user),
        preset=preset,
    )
    return rows


@app.get("/api/me")
# Depends() in a default is FastAPI's way. The lint rule B008 lets the str-typed
# endpoints pass (a str cannot be changed), but not this dict.
def me(claims: dict = Depends(current_claims)) -> dict:  # noqa: B008
    """Who is signed in, and whether they are an evaluator. The page shows the log
    viewer to evaluators only."""
    return {"user": user_hash(claims["sub"]), "evaluator": is_evaluator(claims)}


@app.get("/api/library")
def library(user: str = Depends(current_user)) -> list[dict]:
    """Documents the user can search: the public corpus and their own uploads."""
    deps = get_deps()
    docs = list_documents(deps.client, deps.index, [user, PUBLIC])
    result = []
    for doc in docs:
        doc = dict(doc)
        del doc["owner"]  # the user's Cognito id is never sent back (api/store.py)
        doc["mine"] = doc["id"].startswith("u-")
        result.append(doc)
    return result


@app.get("/api/source/{chunk_id}")
def source(chunk_id: str, request: Request, user: str = Depends(current_user)) -> dict:
    deps = get_deps()
    # Find this chunk, but only if it is the user's own or public. Otherwise it is
    # "not found", so a user cannot read other users' chunks.
    filters = [
        {"term": {"chunk_id": chunk_id}},
        {"terms": {"owner": [user, PUBLIC]}},
    ]
    body = {
        "size": 1,
        "query": {"bool": {"filter": filters}},
        # owner: the user's Cognito id, never sent back (api/store.py)
        "_source": {"excludes": ["embedding", "search_text", "owner"]},
    }
    r = deps.client.search(index=deps.index, body=body)
    hits = r["hits"]["hits"]
    if not hits:
        raise HTTPException(404, "source not found")  # also when it belongs to someone else
    s = hits[0]["_source"]
    log(
        "audit",
        action="view",
        request_id=request.state.request_id,
        user=user_hash(user),
        document=s["doc_id"],
        chunk=chunk_id,
    )
    return s
