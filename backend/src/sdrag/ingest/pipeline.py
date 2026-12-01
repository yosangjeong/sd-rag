"""Ingestion: corpus document -> parse (OCR for scanned pages) -> chunk -> embed -> index.

Run locally against infra/local/opensearch (caches keep OCR and embeddings from being
paid twice):

    cd backend && AWS_PROFILE=<profile> SDRAG_OCR_CACHE_DIR=../data/raw/cache/ocr \\
        SDRAG_EMBED_CACHE_DIR=../data/raw/cache/embed \\
        uv run python -m sdrag.ingest.pipeline --strategy structure --recreate

Per-document and per-stage timings are recorded: the brief asks for ingestion
throughput and duration.
"""

import argparse
import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from opensearchpy import OpenSearch

from sdrag.common.config import settings
from sdrag.common.search_client import make_client
from sdrag.ingest.chunk import STRATEGIES, embed_input
from sdrag.ingest.corpus import DocInfo, load_corpus
from sdrag.ingest.ocr import OcrEngine, build_ocr
from sdrag.ingest.parse import parse
from sdrag.retrieval.embed import CachedEmbedder, Embedder, TitanEmbedder
from sdrag.retrieval.index import PUBLIC, bulk_index, create_index, to_source


@dataclass
class DocStats:
    doc_id: str
    file_type: str
    chunks: int
    ocr_pages: int
    needs_ocr_pages: int
    parse_s: float
    embed_s: float
    index_s: float


def prepare(meta: DocInfo, strategy: str, embedder: Embedder,
            ocr: OcrEngine | None) -> tuple[list[dict], DocStats]:  # fmt: skip
    """Parse, chunk and embed one document: its index sources, nothing written yet."""
    t0 = time.perf_counter()
    parsed = parse(meta.path, ocr=ocr)
    chunks = STRATEGIES[strategy](parsed, meta.id)
    if not chunks:  # as an upload with no text fails (worker/job.py), not indexed as nothing
        raise ValueError(f"{meta.id}: no chunks")
    t1 = time.perf_counter()
    vectors = embedder.embed([embed_input(c, meta.title) for c in chunks])
    t2 = time.perf_counter()
    ocr_pages = set(parsed.ocr_pages)
    sources = [to_source(meta, c, v, ocr_pages) for c, v in zip(chunks, vectors, strict=True)]
    stats = DocStats(
        meta.id, meta.file_type, len(chunks), len(parsed.ocr_pages), len(parsed.needs_ocr_pages),
        round(t1 - t0, 2), round(t2 - t1, 2), 0.0,
    )  # fmt: skip
    return sources, stats


def ingest(meta: DocInfo, client: OpenSearch, index: str, strategy: str, embedder: Embedder,
           ocr: OcrEngine | None) -> DocStats:  # fmt: skip
    """One document, prepared and indexed."""
    sources, stats = prepare(meta, strategy, embedder, ocr)
    t = time.perf_counter()
    bulk_index(client, index, sources)
    stats.index_s = round(time.perf_counter() - t, 2)
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--data", type=Path, default=Path(__file__).resolve().parents[4] / "data")
    ap.add_argument("--strategy", choices=STRATEGIES, default="structure")
    ap.add_argument("--index", help="default: chunks-<strategy>")
    ap.add_argument("--recreate", action="store_true", help="drop and rebuild the index")
    ap.add_argument("--replace-public", action="store_true",
                    help="delete the public corpus's chunks first, keeping users' uploads")  # fmt: skip
    ap.add_argument("--stats", type=Path, help="write per-document stats (JSON)")
    args = ap.parse_args()

    index = args.index or f"chunks-{args.strategy}"
    client = make_client(settings.opensearch_url, settings.aws_region, 120)
    titan = TitanEmbedder(settings.embed_model, settings.aws_region, settings.embed_dims)
    embedder: Embedder = titan
    if settings.embed_cache_dir:
        embedder = CachedEmbedder(titan, Path(settings.embed_cache_dir))
    ocr_cache_dir = Path(settings.ocr_cache_dir) if settings.ocr_cache_dir else None
    ocr = build_ocr(settings.ocr_model, settings.aws_region, settings.ocr_check, ocr_cache_dir)

    create_index(client, index, settings.embed_dims, recreate=args.recreate)
    t = time.perf_counter()
    # every document is parsed and embedded before the index is touched: one that fails
    # stops the run with the old corpus still served, not half of it deleted
    prepared = []
    for meta in load_corpus(args.data):
        prepared.append(prepare(meta, args.strategy, embedder, ocr))
        doc_stats = prepared[-1][1]
        print(f"{doc_stats.doc_id:34} {doc_stats.file_type:5} {doc_stats.chunks:5} chunks  "
              f"parse {doc_stats.parse_s:6.1f}s  embed {doc_stats.embed_s:6.1f}s")  # fmt: skip
    if args.replace_public:  # a re-index in service: chunks a new chunking no longer makes go too
        client.delete_by_query(index=index, body={"query": {"term": {"owner": PUBLIC}}},
                               refresh=True, request_timeout=300)  # fmt: skip
    stats = []
    for sources, doc_stats in prepared:
        t1 = time.perf_counter()
        bulk_index(client, index, sources)
        doc_stats.index_s = round(time.perf_counter() - t1, 2)
        stats.append(doc_stats)
    client.indices.refresh(index=index)
    total = time.perf_counter() - t
    n = sum(doc_stats.chunks for doc_stats in stats)
    print(f"\n{len(stats)} documents, {n} chunks in {total:.0f}s ({len(stats) / total * 60:.1f} docs/min); "
          f"embedding tokens sent this run: {titan.input_tokens:,}")  # fmt: skip
    if args.stats:
        args.stats.write_text(json.dumps([asdict(doc_stats) for doc_stats in stats], indent=1))


if __name__ == "__main__":
    main()
