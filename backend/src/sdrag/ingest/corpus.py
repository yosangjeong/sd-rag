"""The document corpus as listed in data/manifest.csv, with the file on disk for
each document.

The file that gets indexed is not always the file that was downloaded
(data/scripts/fetch.py fixes the downloads). Korean statutes are kept in
data/raw/corpus/kr/<field>/<family>/<kind>/, next to the HWPX and DOCX files built
from them. "scan" documents are the synthetic scans in .../<field>/scans/. The
paths are worked out in layout.py.

Rows tagged eval-truth are ground truth for the evaluation. They are never part of
the corpus.

A fresh clone of the repository has no downloads in data/raw/. The indexed files
are then read from data/corpus/ (made by data/scripts/pack_corpus.py).
"""

import csv
from dataclasses import dataclass
from pathlib import Path

from sdrag.ingest import layout


@dataclass(frozen=True)
class DocInfo:
    """What we know about a document, apart from its text.

    The text is not kept here. It is read from `path` when needed (first into
    ParsedDocument blocks, then into chunks)."""

    id: str
    lang: str  # "ko" or "en"
    title: str
    # "pdf", "hwpx", "docx" or "scan"; the evaluation reports results by this
    file_type: str
    tags: tuple[str, ...]
    path: Path


# the file extension for each file type
EXT = {"pdf": ".pdf", "scan": ".pdf", "hwpx": ".hwpx", "docx": ".docx"}


def corpus_path(data: Path, doc_id: str, fmt: str, tags=(), packed: bool | None = None) -> Path:
    """The file that is indexed for a document (the paths are in layout.py).

    packed means the copy in data/corpus/ (made by data/scripts/pack_corpus.py).
    By default it is used when data/raw/corpus/ does not exist, that is, in a fresh
    clone of the repository."""
    if packed is None:
        packed = not layout.raw_corpus(data).exists()
    if packed:
        return layout.packed_corpus(data) / f"{doc_id}{EXT[fmt]}"
    if fmt == "scan":
        return layout.scan_path(data, doc_id, tags)
    if doc_id.startswith("kr-"):
        folder = layout.kr_dir(data, doc_id, tags)
        found = sorted(folder.glob(f"*.{fmt}"))
        if len(found) != 1:
            raise FileNotFoundError(f"{doc_id}: expected one .{fmt} in {folder}, found {found}")
        return found[0]
    return layout.corpus_dir(data, doc_id, tags) / f"{doc_id}.{fmt}"


def load_corpus(data: Path) -> list[DocInfo]:
    """All corpus documents in data/manifest.csv, in the file's order."""
    with (data / "manifest.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    docs = []
    for row in rows:
        tags = row["tags"].split(";")
        if "eval-truth" in tags:  # ground truth for evaluation, not part of the corpus
            continue
        path = corpus_path(data, row["id"], row["format"], tags)
        docs.append(DocInfo(row["id"], row["lang"], row["title"], row["format"], tuple(tags), path))
    return docs
