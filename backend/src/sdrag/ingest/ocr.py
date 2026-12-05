"""OCR for PDF pages that have no text layer (scanned pages).

An OCR engine turns a page image into text. ``OcrEngine`` describes that one call, so
one engine can be swapped for another. The default engine, ``BedrockVisionOcr``, asks
a vision-language model on Amazon Bedrock to transcribe the page.

Qwen3-VL was chosen with eval/ocr_bench.py, on synthetic scans of corpus pages. Its
character error rate (CER) was 0.4-9% depending on the page type, it invented under 1%
of the text, and it took about 14 s and $0.005 per page. The prompt and the two guards
below come from that benchmark:

- Leader dots ("Renewal Request ........") must be written as '...'. Otherwise the
  model repeated dots until it reached the token limit (45k characters) and lost the
  rest of the page.
- When an answer is cut by the token limit anyway, the model got stuck repeating
  itself. Then the page is read again as two halves, cut at its blankest row.

Tables come back as "| a | b |" rows. ``split_markdown`` turns them into table parts,
so a scanned table is chunked in the same way as a table in a digital document.

A generative model can write characters that are not on the page. ``CheckedOcr``
also reads each page with Amazon Textract at the same time. Textract writes only what
it recognizes. If the model's text has many characters that Textract's text does not
have, the page keeps Textract's text instead (eval/textract_bench.py). ``build_ocr``
puts these parts together.
"""

import hashlib
import io
import json
import logging
import re
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Protocol

import boto3
import pypdfium2 as pdfium
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from PIL import Image

from sdrag.common.files import write_atomic

log = logging.getLogger(__name__)

PROMPT = (
    "Transcribe all text on this scanned page exactly as printed, in reading order "
    "(on multi-column pages, column by column). Do not translate, correct, summarize "
    "or add anything. Keep line breaks. Write tables as rows like | cell | cell |. "
    "Write a run of leader dots or dashes as '...'. Output only the transcription."
)
# Increase this when PROMPT changes, because cached results are keyed on it.
PROMPT_VERSION = "1"
RENDER_DPI = 200  # the value the benchmark used; scans are 150-300 dpi
# The longest side of a rendered page: the size of an A4 page (842 pt) at RENDER_DPI.
# A PDF page from an iPhone scan is about 1815 x 2633 pt. At 200 dpi its image was over
# Bedrock's request limit ("length limit exceeded", eval/real_scan.py). A4 and Letter
# pages are rendered at the same size as before this limit.
MAX_SIDE = round(842 * RENDER_DPI / 72)
# A dense page needs about 2,000 tokens. A higher limit only lets a repetition loop
# run longer.
MAX_TOKENS = 6000


# Bedrock error codes that mean "busy, try again later", not "this page cannot be read"
TRANSIENT_CODES = (
    "ThrottlingException",
    "ServiceUnavailableException",
    "ModelNotReadyException",
    "InternalServerException",
    "ModelTimeoutException",
    "ServiceUnavailable",
)


class OcrError(Exception):
    def __init__(self, message: str, transient: bool = False) -> None:
        super().__init__(message)
        self.transient = transient  # True: the document is worth another try later


@dataclass
class OcrResult:
    text: str
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0
    split: bool = False  # True: read as two halves after a repetition loop
    # the share of the characters that the check (Textract) did not have
    missing: float | None = None
    # True: the check's text was used, because the reader had invented text
    replaced: bool = False


class OcrEngine(Protocol):
    name: str

    def transcribe(self, image: Image.Image) -> OcrResult: ...


def jpeg(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.convert("L").save(buf, "JPEG", quality=90)
    return buf.getvalue()


def halves(image: Image.Image) -> list[Image.Image]:
    """Cut a page in two, at the blankest row of pixels in its middle fifth.

    This way no line of text is cut. Each pixel row of the middle band is averaged, and
    the brightest (emptiest) row is where the page is cut.
    """
    gray = image.convert("L")
    w, h = gray.size
    top = int(h * 0.4)
    bottom = int(h * 0.6)
    band = gray.crop((0, top, w, bottom))  # the middle fifth of the page
    one_pixel_wide = band.resize((1, bottom - top))  # each row averaged to one pixel
    rows = list(one_pixel_wide.get_flattened_data())  # one brightness value per row
    brightest = rows.index(max(rows))  # the first emptiest row
    cut = top + brightest
    return [image.crop((0, 0, w, cut)), image.crop((0, cut, w, h))]


class BedrockVisionOcr:
    """An OCR engine that uses a vision-language model on Bedrock (the Converse API)."""

    def __init__(self, model_id: str, region: str, client=None) -> None:
        if client is None:
            client = boto3.client(
                "bedrock-runtime",
                region_name=region,
                # A dense page takes 20-30 s. With botocore's default of 60 s, some
                # calls were cut off in the benchmark.
                config=Config(retries={"max_attempts": 6, "mode": "adaptive"}, read_timeout=300),
            )
        self.client = client
        self.model_id = model_id
        self.name = model_id

    def _call(self, image: Image.Image) -> tuple[str, dict, str]:
        try:
            r = self.client.converse(
                modelId=self.model_id,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"image": {"format": "jpeg", "source": {"bytes": jpeg(image)}}},
                            {"text": PROMPT},
                        ],
                    }
                ],
                inferenceConfig={"maxTokens": MAX_TOKENS, "temperature": 0},
            )
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            raise OcrError(f"{self.model_id}: {e}", code in TRANSIENT_CODES) from e
        # A connection or read timeout: a problem of the service, not of the page.
        except BotoCoreError as e:
            raise OcrError(f"{self.model_id}: {e}", True) from e
        # the reply's text parts, joined
        text = ""
        for part in r["output"]["message"]["content"]:
            text += part.get("text", "")
        return text, r["usage"], r["stopReason"]

    def transcribe(self, image: Image.Image) -> OcrResult:
        t = time.perf_counter()
        text, usage, stop = self._call(image)
        res = OcrResult(text, usage["inputTokens"], usage["outputTokens"])
        if stop == "max_tokens":
            texts = []
            for half in halves(image):
                part, u, _ = self._call(half)
                texts.append(part)
                res.input_tokens += u["inputTokens"]
                res.output_tokens += u["outputTokens"]
            res.text = "\n".join(texts)
            res.split = True
        res.seconds = round(time.perf_counter() - t, 2)
        return res


def _children(block: dict) -> list[str]:
    """The ids of a Textract block's child blocks."""
    ids = []
    for relation in block.get("Relationships", []):
        if relation["Type"] == "CHILD":
            ids.extend(relation["Ids"])
    return ids


def textract_tables(blocks: dict[str, dict]) -> tuple[dict[str, int], list[str]]:
    """Return Textract's TABLE blocks as "| a | b |" rows, and which table each word is in.

    The first result maps a word id to the number of its table. The second result is
    the list of tables as text.
    """
    word_table: dict[str, int] = {}
    tables: list[str] = []
    # `blocks` maps each block id to its block, in the answer's order (the ids are unique)
    for t in blocks.values():
        if t["BlockType"] != "TABLE":
            continue
        # rows[row number][column number] = the cell's words
        rows: dict[int, dict[int, str]] = defaultdict(dict)
        for cell_id in _children(t):
            c = blocks[cell_id]
            if c["BlockType"] != "CELL":
                continue
            words = []
            for word_id in _children(c):
                if blocks[word_id]["BlockType"] == "WORD":
                    words.append(blocks[word_id])
            for w in words:
                word_table[w["Id"]] = len(tables)  # this word is in the table being built
            rows[c["RowIndex"]][c["ColumnIndex"]] = " ".join(w["Text"] for w in words)
        # the number of columns: the highest column number in any row (0 for no rows)
        width = 0
        for r in rows.values():
            width = max(width, max(r))
        # one "| a | b |" line per row, in row order; a missing cell is empty
        lines = []
        for i in sorted(rows):
            cells = []
            for j in range(1, width + 1):
                cells.append(rows[i].get(j, ""))
            lines.append("| " + " | ".join(cells) + " |")
        tables.append("\n".join(lines))
    return word_table, tables


def layout_text(resp: dict) -> str:
    """Turn a Textract AnalyzeDocument answer into text.

    The lines are written in the order of the LAYOUT blocks, which is Textract's
    analysis of the reading order. Nested layout blocks, such as list items, are
    followed too. A LAYOUT_TABLE is written as the rows of its TABLE. Lines that no
    layout block covers go last. Each line is written only once.
    """
    blocks = {b["Id"]: b for b in resp["Blocks"]}
    word_table, tables = textract_tables(blocks)

    def lines_of(b) -> list[str]:
        out = []
        for i in _children(b):
            c = blocks.get(i)
            if c is None:
                continue
            if c["BlockType"] == "LINE":
                out.append(i)
            elif c["BlockType"].startswith("LAYOUT_"):
                out += lines_of(c)
        return out

    out = []  # the text, line by line
    done = set()  # LINE ids already written
    placed = set()  # tables already written
    for b in resp["Blocks"]:
        if not b["BlockType"].startswith("LAYOUT_"):
            continue
        ids = []  # this layout block's lines not written yet
        for i in lines_of(b):
            if i not in done:
                ids.append(i)
        if not ids:
            continue
        done.update(ids)
        if b["BlockType"] == "LAYOUT_TABLE":
            # the tables these lines' words belong to
            inside = set()
            for i in ids:
                for w in _children(blocks[i]):
                    if w in word_table:
                        inside.add(word_table[w])
            new = sorted(inside - placed)
            if new:
                placed.update(new)
                out += [tables[k] for k in new]
                continue
        out += [blocks[i]["Text"] for i in ids]
    # A TABLE outside any LAYOUT_TABLE stays as plain lines. Adding the table as well
    # would write the same text twice.
    for b in resp["Blocks"]:
        if b["BlockType"] == "LINE" and b["Id"] not in done:
            out.append(b["Text"])
    return "\n".join(out)


class TextractOcr:
    """An OCR engine that uses Amazon Textract (AnalyzeDocument with tables and layout).

    Textract recognizes characters and never writes a character it did not see. But its
    reading order is weaker than Qwen3-VL's on Korean tables (eval/textract_bench.py).
    So the service uses it as a check (CheckedOcr), not as the main reader.
    """

    name = "textract-analyze-tables-layout"
    FEATURES = ("TABLES", "LAYOUT")

    def __init__(self, region: str, client=None) -> None:
        if not client:
            client = boto3.client(
                "textract",
                region_name=region,
                config=Config(retries={"max_attempts": 8, "mode": "adaptive"}),
            )
        self.client = client

    def analyze(self, image: Image.Image) -> dict:
        try:
            resp = self.client.analyze_document(
                Document={"Bytes": jpeg(image)}, FeatureTypes=list(self.FEATURES)
            )
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            raise OcrError(f"textract: {e}", code in TRANSIENT_CODES) from e
        except BotoCoreError as e:
            raise OcrError(f"textract: {e}", True) from e
        resp.pop("ResponseMetadata", None)
        return resp

    def transcribe(self, image: Image.Image) -> OcrResult:
        t = time.perf_counter()
        text = layout_text(self.analyze(image))
        return OcrResult(text, seconds=round(time.perf_counter() - t, 2))


BR = re.compile(r"<br\s*/?>", re.IGNORECASE)


# A "| a | b |" table row, and a "| --- | --- |" rule line in a table. TABLE_RULE
# checks one line (split_markdown); TABLE_RULE_LINES finds such lines in a whole text
# (norm).
TABLE_ROW = re.compile(r"^\s*\|.*\|\s*$")
_TABLE_RULE = r"^\s*\|?[\s|:-]*-{3,}[\s|:-]*$"
TABLE_RULE = re.compile(_TABLE_RULE)
TABLE_RULE_LINES = re.compile(_TABLE_RULE, re.MULTILINE)


def tidy(text: str) -> str:
    """Replace the HTML "<br>" tags that Qwen3-VL writes.

    Qwen3-VL writes a line break inside a table cell as "<br>", which is not on the
    page. In a "| a | b |" row it becomes a space, and elsewhere a line break.
    This is done after the cache, so the cached answers stay as the model gave them.
    """
    if "<" not in text:
        return text
    lines = []
    for line in text.split("\n"):
        if TABLE_ROW.match(line):
            lines.append(BR.sub(" ", line))  # inside a table row: a space
        else:
            lines.append(BR.sub("\n", line))  # elsewhere: a line break
    return "\n".join(lines)


LEADER = re.compile(r"[.…·]{3,}")  # leader dots; the prompt asks for them as '...'


def norm(text: str) -> str:
    """Return the text in the form the OCR benchmarks compare.

    Table rule lines are removed, leader dots become '...', and whitespace and table
    bars are removed. eval/ocr_bench.py uses the same function.
    """
    text = TABLE_RULE_LINES.sub("", text)  # drop "| --- |" lines
    text = re.sub(r"(?<=[.…·])\s+(?=[.…·])", "", text)  # ". . ." -> "..."
    text = LEADER.sub("...", text)  # any run of leader dots -> "..."
    return re.sub(r"[\s|]", "", text)  # no whitespace, no table bars


def missing_share(text: str, check_text: str) -> float:
    """Return the share of `text`'s characters that `check_text` does not have.

    The order of the characters is not counted. If the reader wrote characters that the
    check never saw, that text was probably invented.
    """
    a = norm(text)
    b = norm(check_text)
    if not a:
        return 0.0
    # The characters both texts have, counted with repeats. Counter & Counter keeps the
    # smaller count of each character.
    shared = Counter(a) & Counter(b)
    shared_count = sum(shared.values())
    return 1 - shared_count / len(a)


class CheckedOcr:
    """Read a page with `primary` (Qwen3-VL) and, at the same time, with `checker`
    (Textract).

    If more than `threshold` of the primary's characters are missing from the check's
    text, the primary invented them. Then the page keeps the check's text and is marked
    as replaced. On 33 benchmark pages, a threshold of 5% flagged the one page with
    invented text and no good page (eval/textract_bench.py --agree; a small sample).

    The check never makes a page fail. If the check has an error, or reads under half
    of the primary's characters (it missed the page), the primary's text is kept.
    """

    # the checks run next to the 4 readers that transcribe_pages runs itself
    _pool = ThreadPoolExecutor(4)

    def __init__(self, primary: OcrEngine, checker: OcrEngine, threshold: float = 0.05) -> None:
        self.primary = primary
        self.checker = checker
        self.threshold = threshold
        self.name = primary.name

    def transcribe(self, image: Image.Image) -> OcrResult:
        checked = self._pool.submit(self.checker.transcribe, image)
        # The reader's errors are passed on unchanged (the caller retries or skips).
        res = self.primary.transcribe(image)
        try:
            check_result = checked.result()
        except Exception as e:  # noqa: BLE001 - the check is extra; the page is still read
            log.warning("OCR check failed, keeping the reader's text: %s: %s", type(e).__name__, e)
            return res
        reader_text = tidy(res.text)
        check_text = tidy(check_result.text)
        share = missing_share(reader_text, check_text)
        if share <= self.threshold:
            return replace(res, missing=round(share, 4))
        check_chars = len(norm(check_text))
        reader_chars = len(norm(reader_text))
        if check_chars < 0.5 * reader_chars:
            # The check read under half of what the reader read (for example a faint
            # photo, or an empty answer). So the check missed the page, and the reader
            # did not invent text. Keep the reader's text.
            log.warning(
                "OCR check read %d of the reader's %d characters; keeping the reader's",
                check_chars,
                reader_chars,
            )
            return replace(res, missing=round(share, 4))
        log.warning(
            "OCR check: %.1f%% of the reader's characters are not on the page "
            "(Textract); using Textract's text",
            share * 100,
        )
        return replace(res, text=check_result.text, missing=round(share, 4), replaced=True)


class CachedOcr:
    """Keep OCR results on disk, keyed by the engine, the prompt version and the image.

    So indexing a document again does not pay for its OCR again.
    """

    def __init__(self, engine: OcrEngine, cache_dir: Path) -> None:
        self.engine = engine
        self.dir = Path(cache_dir)
        self.name = engine.name

    def transcribe(self, image: Image.Image) -> OcrResult:
        # the cache key: the engine, the prompt version and the image itself
        key_bytes = f"{self.engine.name}\n{PROMPT_VERSION}\n".encode() + jpeg(image)
        key = hashlib.sha256(key_bytes).hexdigest()
        # 256 subfolders, named by the first 2 characters of the key
        path = self.dir / key[:2] / f"{key}.json"
        if path.exists():
            try:
                return OcrResult(**json.loads(path.read_text(encoding="utf-8")))
            # A broken file (a task died while writing it): read the page again.
            except (ValueError, TypeError):
                pass
        res = self.engine.transcribe(image)
        write_atomic(path, json.dumps(asdict(res), ensure_ascii=False))
        return res


def build_ocr(
    model_id: str, region: str, with_check: bool, cache_dir: Path | None = None
) -> OcrEngine:
    """Build the service's OCR engine.

    The reader is Qwen3-VL. When `with_check` is set (SDRAG_OCR_CHECK), Textract checks
    it. With a cache directory, each engine keeps its own results there, so a page that
    either engine has already read is not paid for again.
    """

    def cached(engine: OcrEngine) -> OcrEngine:
        if cache_dir:
            return CachedOcr(engine, cache_dir)
        return engine

    reader = cached(BedrockVisionOcr(model_id, region))
    if not with_check:
        return reader
    checker = cached(TextractOcr(region))
    return CheckedOcr(reader, checker)


# PDFium is not thread-safe. Calls at the same time crashed the benchmark (segfault)
# and broke document loading ("Data format error"). So only one thread renders at a
# time. Rendering takes about 0.2 s, against about 14 s of OCR, so this costs almost
# nothing.
_PDFIUM = threading.Lock()


def render_page(pdf: Path, page: int) -> Image.Image:
    with _PDFIUM:
        doc = pdfium.PdfDocument(pdf)
        try:
            p = doc[page - 1]
            scale = min(RENDER_DPI / 72, MAX_SIDE / max(p.get_size()))
            return p.render(scale=scale).to_pil().convert("L")
        finally:
            doc.close()


def transcribe_pages(
    pdf: Path, pages: list[int], engine: OcrEngine, workers: int = 4, progress=None
) -> dict[int, OcrResult]:
    """Transcribe pages (numbered from 1) in parallel.

    A page that fails is left out and logged, so one bad page does not stop the
    document. The caller lists such a page as unread.

    A busy service (still throttling after the retries) is not a bad page. Its error is
    raised, so the whole upload is retried later, instead of being indexed with pages
    missing.

    progress(done, total) is called as pages finish. The upload status shows it,
    because a 50-page scan takes minutes. An error in progress() does not stop the OCR.
    """
    done = [0]
    lock = threading.Lock()

    def one(page: int) -> tuple[int, OcrResult | None]:
        try:
            res = engine.transcribe(render_page(pdf, page))
            return page, replace(res, text=tidy(res.text))
        except OcrError as e:
            if e.transient:
                raise
            log.warning("OCR failed on %s page %d: %s", pdf.name, page, e)
            return page, None
        except Exception as e:  # noqa: BLE001 - a page that cannot be rendered
            log.warning("OCR failed on %s page %d: %s: %s", pdf.name, page, type(e).__name__, e)
            return page, None
        finally:
            if progress:
                with lock:
                    done[0] += 1
                    try:
                        progress(done[0], len(pages))
                    except Exception as e:  # noqa: BLE001 - a status write is not the OCR
                        log.warning("OCR progress update failed: %s", e)

    pool = ThreadPoolExecutor(workers)
    try:
        results = list(pool.map(one, pages))
    finally:
        # When the service is busy (the error raised above), the pages that have not
        # started yet are dropped. The whole upload is retried later, so OCR for them
        # now would be paid for and then thrown away.
        pool.shutdown(cancel_futures=True)
    transcribed = {}
    for page, result in results:
        if result is not None:  # a page that failed is left out
            transcribed[page] = result
    return transcribed


def split_markdown(text: str) -> list[tuple[str, object]]:
    """Split an OCR answer into ("text", str) and ("table", rows) parts, in order.

    Runs of "| a | b |" lines are tables, without their "| --- |" rule lines. The rest
    is text.
    """
    parts: list[tuple[str, object]] = []
    buf: list[str] = []
    rows: list[list[str]] = []

    def flush_text():
        if "".join(buf).strip():
            parts.append(("text", "\n".join(buf)))
        buf.clear()

    def flush_table():
        if rows:
            width = max(len(r) for r in rows)
            # every row padded with empty cells to the widest row
            padded = []
            for r in rows:
                padded.append(r + [""] * (width - len(r)))
            parts.append(("table", padded))
        rows.clear()

    for line in text.split("\n"):
        if TABLE_ROW.match(line):
            flush_text()
            if not TABLE_RULE.match(line):
                inner = line.strip().strip("|")  # "| a | b |" -> " a | b "
                rows.append([c.strip() for c in inner.split("|")])
        else:
            flush_table()
            buf.append(line)
    flush_text()
    flush_table()
    return parts
