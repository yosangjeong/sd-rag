"""Upload throughput: send every corpus file at once, wait until all are indexed.

The brief asks to upload 50+ PDF / DOCX / HWPX files at once and to measure ingestion
throughput and duration. This posts the corpus files (70 since the real-estate statutes; 53 before) to a
running API, polls /api/documents until no file is queued, processing or retrying, and reports wall
time, files and chunks per minute, and the stage times recorded by the worker
(worker/job.py).

The API takes at most 100 files per user per day (api/main.py MAX_DAY_FILES): a larger
set is split evenly over several accounts (--token or --user, repeated), one multipart
request each, all sent at the same time; the queue and the workers are shared. The corpus
(70) fits one account, as on 11/26.

    cd backend && uv run python ../eval/upload_bench.py --api http://127.0.0.1:8001 \
        --out ../data/eval/results/upload/upload-local.json
    # deployed: an account that is not an evaluator's (infra/scripts/id_token.sh)
    uv run python ../eval/upload_bench.py --api https://<site> --token "$T"
"""

import argparse
import json
import math
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from sdrag.ingest.corpus import load_corpus

DATA = Path(__file__).resolve().parents[1] / "data"


PER_ACCOUNT = 100  # the API's daily limit per user (api/main.py MAX_DAY_FILES)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", default="http://127.0.0.1:8001")
    parser.add_argument(
        "--user", action="append", help="local dev user (repeat); default upload-bench-N"
    )
    parser.add_argument("--token", action="append", help="Cognito ID token, one per account (repeat)")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--limit", type=int, help="only the first N corpus files (a quick check)")
    parser.add_argument("--deadline-min", type=float, default=45,
                        help="stop waiting after this long (a file stuck in the queue)")  # fmt: skip
    args = parser.parse_args()
    docs = load_corpus(DATA)[: args.limit]
    files = [("files", (f"{d.id}{d.path.suffix}", d.path.read_bytes())) for d in docs]
    size = sum(len(f[1][1]) for f in files)
    if args.token:
        account_headers = [{"Authorization": f"Bearer {t}"} for t in args.token]
    else:
        users = args.user or [
            f"upload-bench-{i + 1}" for i in range(math.ceil(len(files) / PER_ACCOUNT))
        ]
        account_headers = [{"X-Dev-User": u} for u in users]
    n_accounts = len(account_headers)
    if len(files) > n_accounts * PER_ACCOUNT:
        raise SystemExit(
            f"{len(files)} files need {math.ceil(len(files) / PER_ACCOUNT)} accounts,"
            f" got {n_accounts}"
        )
    # even split, at most PER_ACCOUNT each
    parts = [files[i::n_accounts] for i in range(n_accounts)]
    clients = [httpx.Client(base_url=args.api, headers=h, timeout=600) for h in account_headers]
    try:
        t0 = time.time()

        def send(i: int) -> dict:
            r = clients[i].post("/api/documents", files=parts[i])
            r.raise_for_status()  # a 401 / 413 / 502 page, not JSON
            return r.json()

        with ThreadPoolExecutor(n_accounts) as pool:
            replies = list(pool.map(send, range(n_accounts)))
        t_upload = time.time() - t0
        rejected = [x for r in replies for x in r["rejected"]]
        print(
            f"sent {len(files)} files ({size / 2**20:.0f} MB) over {n_accounts} accounts"
            f" in {t_upload:.1f}s;"
            f" accepted {sum(len(r['accepted']) for r in replies)}, rejected {rejected}"
        )
        accepted_ids = [{x["id"] for x in r["accepted"]} for r in replies]
        if not any(accepted_ids):
            raise SystemExit("no file accepted (daily limit or already uploaded): nothing to time")
        timed_out = False
        while True:
            mine = []
            for c, own in zip(clients, accepted_ids, strict=True):
                r = c.get("/api/documents")
                r.raise_for_status()
                mine += [d for d in r.json() if d["id"] in own]
            # "retrying": a file the worker takes again in a minute (a busy index) is not done
            busy = [d for d in mine if d["status"] in ("queued", "processing", "retrying")]
            print(
                f"  {time.time() - t0:6.0f}s  done {sum(d['status'] == 'done' for d in mine)}"
                f"  failed {sum(d['status'] == 'failed' for d in mine)}"
                f"  retrying {sum(d['status'] == 'retrying' for d in mine)}  waiting {len(busy)}",
                flush=True,
            )
            if not busy:
                break
            if time.time() - t0 > args.deadline_min * 60:
                timed_out = True
                break
            time.sleep(10)
    finally:
        for c in clients:
            c.close()
    done = [d for d in mine if d["status"] == "done"]
    if not done:
        raise SystemExit(f"no file finished: {[(d['file'], d['status'], d.get('error', '')) for d in mine]}")
    finished = [float(d["finished"]) for d in mine if d.get("finished")]
    wall = (time.time() if timed_out else max(finished)) - t0
    chunks = sum(int(d["chunks"]) for d in done)
    result = {
        "files": len(files), "accounts": n_accounts, "rejected": len(rejected), "megabytes": round(size / 2**20, 1), "done": len(done),
        "failed": [d["file"] + ": " + d.get("error", "") for d in mine if d["status"] == "failed"],
        "chunks": chunks, "wall_s": round(wall), "upload_s": round(t_upload, 1),
        "files_per_min": round(len(done) / wall * 60, 1), "chunks_per_min": round(chunks / wall * 60),
        "median_parse_s": statistics.median(float(d["parse_s"]) for d in done),
        "median_embed_s": statistics.median(float(d["embed_s"]) for d in done),
        "slowest": sorted(((d["file"], float(d["parse_s"]) + float(d["embed_s"]) + float(d["index_s"]))
                           for d in done), key=lambda x: -x[1])[:5],
        "ocr_pages": sum(int(d.get("ocr_pages", 0)) for d in done),
        "not_finished": [d["file"] + ": " + d["status"] for d in mine if d["status"] not in ("done", "failed")],
        "timed_out": timed_out,
    }  # fmt: skip
    print(json.dumps(result, indent=1, ensure_ascii=False))
    if args.out:
        args.out.write_text(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
