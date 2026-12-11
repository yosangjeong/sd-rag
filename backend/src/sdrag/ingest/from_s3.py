"""Index the whole public corpus inside AWS, as an ECS task that runs once.

The OpenSearch domain is in an isolated subnet, so the corpus must be indexed from
inside the VPC. It works like this:

1. infra/scripts/upload_corpus.sh puts three archives under s3://<bucket>/corpus/:
   the manifest with data/corpus/, the OCR cache, and the embedding cache.
2. This task unpacks them and runs the same pipeline as on a laptop (pipeline.py).
3. If anything was added to the caches, it writes them back to S3.

So nothing already paid for (OCR pages, embeddings) is paid for again.

    python -m sdrag.ingest.from_s3 --bucket <bucket> [--strategy structure]
"""

import argparse
import os
import subprocess
import sys
import tarfile
from pathlib import Path

import boto3

from sdrag.common.config import settings

WORK = Path("/tmp/corpus")  # the task's working folder


def fetch(s3, bucket: str, name: str) -> None:
    """Download s3://<bucket>/corpus/<name>.tgz and unpack it into WORK."""
    WORK.mkdir(parents=True, exist_ok=True)
    archive = WORK / f"{name}.tgz"
    s3.download_file(bucket, f"corpus/{name}.tgz", str(archive))
    with tarfile.open(archive) as tar:
        # filter="data" refuses absolute paths and links that point outside WORK
        tar.extractall(WORK, filter="data")


def upload_cache(s3, bucket: str, name: str, src: Path) -> None:
    """Pack the cache folder src as <name>/ and upload it as
    s3://<bucket>/corpus/<name>.tgz (the archive fetch() unpacks)."""
    archive = WORK / f"{name}-new.tgz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(src, arcname=name)
    s3.upload_file(str(archive), bucket, f"corpus/{name}.tgz")


def count_entries(folder: Path) -> int:
    """The number of cache entries under a folder. Each entry is one JSON file."""
    return len(list(folder.rglob("*.json")))


def main() -> None:
    """Fetch the corpus and caches, run the pipeline, and save new cache entries."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--bucket", default=settings.upload_bucket)
    ap.add_argument("--strategy", default="structure")
    args = ap.parse_args()
    s3 = boto3.client("s3", region_name=settings.aws_region)
    WORK.mkdir(parents=True, exist_ok=True)
    fetch(s3, args.bucket, "corpus")  # gives WORK/data/manifest.csv and WORK/data/corpus/
    fetch(s3, args.bucket, "ocr")  # gives WORK/ocr/
    fetch(s3, args.bucket, "embed")  # gives WORK/embed/
    caches = {"ocr": WORK / "ocr", "embed": WORK / "embed"}
    # how many entries each cache has now, so we can see afterwards if any were added
    before = {}
    for name, folder in caches.items():
        before[name] = count_entries(folder)
    # The pipeline runs as a separate process. The cache folders are given to it
    # through environment variables.
    env = dict(os.environ)
    env["SDRAG_OCR_CACHE_DIR"] = str(caches["ocr"])
    env["SDRAG_EMBED_CACHE_DIR"] = str(caches["embed"])
    command = [
        sys.executable,
        "-m",
        "sdrag.ingest.pipeline",
        "--data",
        str(WORK / "data"),
        "--strategy",
        args.strategy,
        "--index",
        settings.index,
        "--replace-public",
        "--stats",
        str(WORK / "stats.json"),
    ]
    code = subprocess.call(command, env=env)
    for name, folder in caches.items():
        added = count_entries(folder) - before[name]
        print(f"{name} cache: {added} new entries", flush=True)
        if added:
            upload_cache(s3, args.bucket, name, folder)
    if (WORK / "stats.json").exists():
        s3.upload_file(str(WORK / "stats.json"), args.bucket, f"corpus/ingest-{args.strategy}.json")
    sys.exit(code)


if __name__ == "__main__":
    main()
