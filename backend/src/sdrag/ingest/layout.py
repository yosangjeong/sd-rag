"""Where files are kept under data/raw/ (not in git) and data/corpus/. All the
paths are worked out here, in one place.

    data/raw/
      corpus/<kr|us>/<labor|realestate>/   the documents, by country and field
        <family>/<law|dec|rul>/            Korean statutes: the download and what
                                           data/scripts/build_kr.py builds from it
        <id>.pdf                           US documents
        scans/<id>.pdf                     synthetic scans (data/scripts/make_scans.py)
      truth/<family>/<kind>/               HWPX editions used as ground truth for PDFs
      cache/ocr, cache/embed, cache/eval   OCR results, embeddings, evaluation caches
      bench/ocr, bench/embed, bench/robustness
                                           inputs and outputs of the benchmarks
      deploy/                              deploy outputs, rehearsal accounts (secrets)
      logs/                                run logs

    data/corpus/                           the indexed files only, one per document
                                           (data/scripts/pack_corpus.py); in git

The field comes from the manifest tags: "realestate" if that tag is there, else
labor. The country comes from the id (kr-* or us-*). This module uses only the
standard library, because data scripts that run outside the backend environment
import it too.
"""

from pathlib import Path

FIELDS = ("labor", "realestate")


def raw(data: Path) -> Path:
    """The folder of files that are not in git."""
    return data / "raw"


def raw_corpus(data: Path) -> Path:
    """The folder of the downloaded documents and the files built from them."""
    return raw(data) / "corpus"


def packed_corpus(data: Path) -> Path:
    """The folder of the packed copies of the indexed files (data/corpus/)."""
    return data / "corpus"


def country(doc_id: str) -> str:
    """The country of a document from its id: "kr" or "us"."""
    return doc_id.split("-", 1)[0]


def field(tags) -> str:
    """The field of a document from its tags: "realestate" or "labor"."""
    # tags is either the manifest's "a;b;c" text or a list (or tuple) of tags
    if isinstance(tags, str):
        tags = tags.split(";")
    if "realestate" in tags:
        return "realestate"
    return "labor"


def corpus_dir(data: Path, doc_id: str, tags) -> Path:
    """The folder for a document's country and field."""
    return raw_corpus(data) / country(doc_id) / field(tags)


def kr_dir(data: Path, doc_id: str, tags) -> Path:
    """The folder of one Korean statute: .../<family>/<kind>/.
    kind is law (act), dec (decree) or rul (rule)."""
    family, _, kind = doc_id.rpartition("-")
    return corpus_dir(data, doc_id, tags) / family / kind


def scan_path(data: Path, doc_id: str, tags) -> Path:
    """The file of a synthetic scan."""
    return corpus_dir(data, doc_id, tags) / "scans" / f"{doc_id}.pdf"


def truth_dir(data: Path, doc_id: str) -> Path:
    """The folder of the HWPX edition used as ground truth for a PDF statute."""
    family, _, kind = doc_id.rpartition("-")
    return raw(data) / "truth" / family / kind


def kr_family_roots(data: Path) -> list[Path]:
    """The folders that hold the Korean statute families, one folder per field."""
    return [raw_corpus(data) / "kr" / f for f in FIELDS]


def cache(data: Path, name: str) -> Path:
    """A cache folder. name is "ocr", "embed" or "eval"."""
    return raw(data) / "cache" / name


def bench(data: Path, name: str) -> Path:
    """A benchmark folder. name is "ocr", "embed" or "robustness"."""
    return raw(data) / "bench" / name
