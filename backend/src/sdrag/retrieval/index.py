"""The OpenSearch index of chunks. Each chunk is stored as one OpenSearch document.

The fields of each document:

- ``text``: the chunk as it is stored. The answer shows it in its citations.
- ``search_text``: the text that is embedded. It is made by chunk.embed_input: the
  statute title and the heading ("title > heading"), then the text. BM25 analyzes it
  twice: once for Korean and once for English. The Korean analyzer (nori) splits words
  into morphemes, reads hanja as hangul and drops particles. The English analyzer
  reduces words to their stems. First, the middle dots ㆍ, · and • are turned into
  spaces: OCR writes · where law.go.kr has ㆍ, and either way they separate words.
- ``embedding``: the Titan v2 vector, searched with Lucene HNSW by cosine similarity.
- Where the chunk is, for citations and filters: doc_id, title, heading, page range,
  character span, lang, file_type (pdf, hwpx, docx or scan) and ocr.
- ``owner``: "public" for the shared corpus. Otherwise it is the id of the user who
  uploaded the document. Every search filters on it (the ``owners`` of
  search.Searcher), so one user's uploads never appear in another user's results.

The index name includes the chunking strategy (chunks-structure or chunks-fixed), so
the ablation (the comparison of the two) can query both side by side.
"""

import time

from opensearchpy import OpenSearch, TransportError, helpers

from sdrag.ingest.chunk import Chunk, embed_input
from sdrag.ingest.corpus import DocInfo

SETTINGS = {
    "index": {"knn": True, "number_of_shards": 1, "number_of_replicas": 0},
    "analysis": {
        "char_filter": {"middle_dots": {"type": "mapping", "mappings": ["ㆍ=> ", "·=> ", "•=> "]}},
        "tokenizer": {"ko": {"type": "nori_tokenizer", "decompound_mode": "mixed"}},
        "filter": {
            "en_stem": {"type": "stemmer", "language": "english"},
            "en_stop": {"type": "stop", "stopwords": "_english_"},
        },
        "analyzer": {
            "ko": {
                "type": "custom",
                "char_filter": ["middle_dots"],
                "tokenizer": "ko",
                "filter": ["nori_readingform", "nori_part_of_speech", "lowercase"],
            },
            "en": {
                "type": "custom",
                "char_filter": ["middle_dots"],
                "tokenizer": "standard",
                "filter": ["lowercase", "en_stop", "en_stem"],
            },
        },
    },
}


def mappings(dims: int) -> dict:
    return {
        "dynamic": "strict",
        "properties": {
            "chunk_id": {"type": "keyword"},
            "doc_id": {"type": "keyword"},
            "owner": {"type": "keyword"},
            "title": {"type": "keyword"},
            "heading": {"type": "keyword"},
            "lang": {"type": "keyword"},
            "file_type": {"type": "keyword"},
            "kind": {"type": "keyword"},
            "ocr": {"type": "boolean"},
            "page_start": {"type": "integer"},
            "page_end": {"type": "integer"},
            "start": {"type": "integer"},
            "end": {"type": "integer"},
            "text": {"type": "text", "index": False},
            "search_text": {
                "type": "text",
                "analyzer": "ko",
                "fields": {"en": {"type": "text", "analyzer": "en"}},
            },
            "embedding": {
                "type": "knn_vector",
                "dimension": dims,
                "method": {
                    "name": "hnsw",
                    "engine": "lucene",
                    "space_type": "cosinesimil",
                    "parameters": {"m": 16, "ef_construction": 128},
                },
            },
        },
    }


class IndexNotReady(Exception):
    """The index cannot take chunks yet.

    Either it was not created yet (after a fresh deploy, the nori package may still be
    being attached to the domain), or it was created without our mapping."""


def create_index(client: OpenSearch, name: str, dims: int, recreate: bool = False) -> None:
    if client.indices.exists(index=name):
        if not recreate:
            check_mapping(client, name)
            return
        client.indices.delete(index=name)
    client.indices.create(index=name, body={"settings": SETTINGS, "mappings": mappings(dims)})


def check_mapping(client: OpenSearch, name: str) -> None:
    """Stop if the index exists without our vector mapping.

    OpenSearch creates an index by itself when a bulk write comes before create_index.
    Such an index stores the embedding as plain numbers, and vector search on it fails.
    So we stop here rather than fill it."""
    # the response looks like {index name: {"mappings": ...}}
    response = client.indices.get_mapping(index=name)
    index_mapping = next(iter(response.values()))
    props = index_mapping["mappings"].get("properties", {})
    if props.get("embedding", {}).get("type") != "knn_vector":
        raise IndexNotReady(
            f"index {name} exists without the vector mapping: recreate it (ingest --recreate)"
        )


def ensure_index(client: OpenSearch, name: str, dims: int) -> None:
    """Call before a write: make sure the index exists with our mapping.

    If it is missing, it is created now. That way a write never lets OpenSearch create
    the index by itself with guessed (dynamic) mappings."""
    try:
        create_index(client, name, dims)
    except IndexNotReady:
        raise
    except Exception as e:  # e.g. nori not attached yet, or the node busy: try later
        raise IndexNotReady(f"cannot create index {name}: {type(e).__name__}: {e}") from e


PUBLIC = "public"


def to_source(
    meta: DocInfo, chunk: Chunk, vector: list[float], ocr_pages: set[int], owner: str = PUBLIC
) -> dict:
    # True if any page of the chunk was read by OCR. A chunk that starts on a text
    # page may continue onto a scanned page.
    ocr = False
    if chunk.page_start:
        last_page = chunk.page_end or chunk.page_start
        for p in range(chunk.page_start, last_page + 1):
            if p in ocr_pages:
                ocr = True
                break
    return {
        "chunk_id": chunk.id,
        "doc_id": meta.id,
        "owner": owner,
        "title": meta.title,
        "heading": chunk.heading,
        "lang": meta.lang,
        "file_type": meta.file_type,
        "kind": chunk.kind,
        "ocr": ocr,
        "page_start": chunk.page_start,
        "page_end": chunk.page_end,
        "start": chunk.start,
        "end": chunk.end,
        "text": chunk.text,
        # The same text the caller embedded (pipeline.py, worker/job.py): it is built
        # again here, so that to_source needs only the chunk.
        "search_text": embed_input(chunk, meta.title),
        "embedding": vector,
    }


# HTTP status codes that mean the node is busy (seen in a rehearsal on a t3.small node
# with 4 workers writing at once)
RETRYABLE = (429, 502, 503, 504)


def bulk_index(client: OpenSearch, name: str, sources: list[dict], attempts: int = 6) -> None:
    """Write the chunks to the index in batches of 200.

    When the node rejects some documents as busy (429), the helper sends only those
    again, up to 5 times, waiting 2, 4, 8 ... seconds (at most 60). A document still
    refused after that, or refused for another reason, raises BulkIndexError. When a
    whole request fails because the node is busy, it is sent again after 2, 4, 8 ...
    seconds. Each document id is its chunk id, so sending a chunk again overwrites it
    instead of making a copy."""
    actions = [{"_index": name, "_id": s["chunk_id"], "_source": s} for s in sources]
    for attempt in range(attempts):
        try:
            # raise_on_error=False: with the default (True) the helper raises at the
            # first refused document, before its own 429 retry runs. The errors are
            # returned instead, and raised below once the retries are over.
            _, errors = helpers.bulk(
                client,
                actions,
                chunk_size=200,
                request_timeout=120,
                max_retries=5,
                initial_backoff=2,
                max_backoff=60,
                raise_on_error=False,
            )
            if errors:
                # the same error as the default would raise; worker/job.py _transient
                # counts it as passing when every document was refused as busy (429)
                raise helpers.BulkIndexError(f"{len(errors)} document(s) failed to index.", errors)
            return
        except TransportError as e:
            if e.status_code not in RETRYABLE or attempt == attempts - 1:
                raise
            time.sleep(2 ** (attempt + 1))


def list_documents(client: OpenSearch, name: str, owners: list[str]) -> list[dict]:
    """List the documents of these owners in the index.

    Each entry has the id, owner, language, title and file type."""
    # Group the chunks by doc_id (one "bucket" per document), and take one chunk of
    # each to read the title, language and file type.
    one_chunk = {"top_hits": {"size": 1, "_source": ["title", "lang", "file_type", "owner"]}}
    per_document = {"terms": {"field": "doc_id", "size": 1000}, "aggs": {"one": one_chunk}}
    body = {
        "size": 0,
        "query": {"terms": {"owner": owners}},
        "aggs": {"docs": per_document},
    }
    response = client.search(index=name, body=body)
    out = []
    for bucket in response["aggregations"]["docs"]["buckets"]:
        s = bucket["one"]["hits"]["hits"][0]["_source"]
        out.append(
            {
                "id": bucket["key"],
                "owner": s.get("owner", PUBLIC),
                "lang": s["lang"],
                "title": s["title"],
                "file_type": s["file_type"],
            }
        )
    return sorted(out, key=lambda d: d["id"])
