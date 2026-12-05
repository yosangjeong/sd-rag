"""Split a ParsedDocument into chunks for indexing.

There are two strategies. The ablation compares them.

- ``structure``: one chunk per statute article, annex or US section. The article is
  the block ``heading`` that parse.py found. A unit that is over the size limit is
  split at the most meaningful boundary that works. The order of preference is:
  paragraph (①, (a)), then item (1., (1)), then line, then sentence, and as a last
  resort a hard cut. Tables are split by rows. Every piece after the first repeats
  the header row, so a cell can still be read with its column name.
- ``fixed``: windows of a fixed size that overlap, over the whole text. This
  ignores the structure. It is the usual baseline.

Both strategies cut the same *canonical text*: the document's blocks joined by
"\\n\\n". Every chunk records its [start, end) offsets in that text. So an
evaluation answer span (a document and a character range) is written only once. It
is scored against either strategy by overlap, instead of being tied to one
strategy's chunk ids.

Sizes are counted in *estimated tokens* (``est_tokens``), not in characters. A Hangul
syllable is about 1.4 tokens, while English has about four characters per token. So
a budget in characters would give Korean chunks about 5 times the tokens of English
chunks. The numbers are fitted to the embedding model's own token counts (see
HANGUL_COST).
"""

import bisect
import math
import re
from dataclasses import dataclass
from typing import Literal

from sdrag.ingest.parse import ParsedDocument

SEP = "\n\n"

# The levels at which a unit that is too long may be split, the most meaningful first.
# Each pattern matches the whitespace that a cut may replace. The cut goes right
# after that whitespace.
LEVELS = [
    re.compile(r"\n(?=\s*[①-⑳])|\n(?=\s*\([a-z]\)\s)"),  # 항 ① / US (a)
    re.compile(r"\n(?=\s*\d+\.\s)|\n(?=\s*\(\d+\)\s)"),  # 호 1. / US (1)
    re.compile(r"\n"),
    re.compile(r"(?<=[.?!다])\s"),  # end of a sentence (Korean statutes end in "~다.")
]


# Token cost per character. These numbers come from a least-squares fit of the token
# counts of Titan Text Embeddings v2 over the 5,624 corpus chunks (eval/embed_bench.py):
# 1.41 tokens per Hangul syllable and 0.25 per other character.
# The first guess was 1.0 per syllable. It counted Korean a third too low: 28% of the
# Korean chunks had more than 512 real tokens. With the fitted numbers, the ratio of
# real tokens to the estimate is 0.98 at the median, 1.16 at p90 and 1.6 at p99.
HANGUL_COST, OTHER_COST = 1.4, 0.25


def _cost(c: str) -> float:
    if "가" <= c <= "힣":  # a Hangul syllable, U+AC00..U+D7A3
        return HANGUL_COST
    return OTHER_COST


MIN_TOKENS = 40  # a piece smaller than this is joined to a neighbour when possible


def est_tokens(text: str) -> int:
    return math.ceil(sum(_cost(c) for c in text))


def _advance(text: str, pos: int, end: int, tokens: int) -> int:
    """Return the furthest offset (at most `end`) such that text[pos:offset] fits in
    `tokens`."""
    used = 0.0
    while pos < end and used + _cost(text[pos]) <= tokens:
        used += _cost(text[pos])
        pos += 1
    return pos


def _snap_back(text: str, lo: int, i: int) -> int:
    """Move the cut at `i` back to just after the last space or line break.

    This keeps words whole. The cut is moved only if the piece loses at most a fifth of
    its length. Otherwise the cut stays at `i`.
    """
    last_space = text.rfind(" ", lo, i)
    last_newline = text.rfind("\n", lo, i)
    j = max(last_space, last_newline)  # -1 when there is neither
    keeps_four_fifths = j + 1 >= lo + (i - lo) * 4 // 5
    if j >= 0 and keeps_four_fifths:
        return j + 1
    return i


@dataclass
class Chunk:
    doc_id: str
    index: int
    # canonical[start:end]. Table pieces after the first also repeat the header row.
    text: str
    start: int
    end: int
    kind: Literal["text", "table"]
    # its first block's heading (제N조(...), [별표 N], § 541.100; see _merge_neighbours)
    heading: str | None
    page_start: int | None = None  # for PDFs only
    page_end: int | None = None

    @property
    def id(self) -> str:
        return f"{self.doc_id}#{self.index}"


def canonical_text(doc: ParsedDocument) -> tuple[str, list[int]]:
    """Return the blocks joined by SEP, and the start offset of each block in that text."""
    starts = []
    pos = 0
    for b in doc.blocks:
        starts.append(pos)
        pos += len(b.text) + len(SEP)
    return SEP.join(b.text for b in doc.blocks), starts


def embed_input(chunk: Chunk, title: str) -> str:
    """Return the text sent to the embedding model (and to BM25).

    The text starts with the document title and the heading. The body of a statute
    rarely names the statute itself. Without this header, '시행령 제4조' and
    '시행규칙 제4조' would look the same.
    """
    head = f"{title} > {chunk.heading}" if chunk.heading else title
    return f"{head}\n{chunk.text}"


class _ChunkBuilder:
    """A document's canonical text and block offsets, and the chunks cut from it so far.

    Both strategies use it to look up offsets and to add (emit) chunks.
    """

    def __init__(self, doc: ParsedDocument, doc_id: str):
        self.doc = doc
        self.doc_id = doc_id
        self.text, self.starts = canonical_text(doc)
        self.chunks: list[Chunk] = []

    def block_at(self, offset: int) -> int:
        return max(0, bisect.bisect_right(self.starts, offset) - 1)

    def page_at(self, offset: int) -> int | None:
        """Return the page of the text at `offset`.

        A table that continues onto later pages has a page for each row (one row per
        line). So a piece of its rows from p.7 is not cited as p.5.
        """
        i = self.block_at(offset)
        block = self.doc.blocks[i]
        if not block.row_pages:
            return block.page
        row = self.text.count("\n", self.starts[i], offset)
        return block.row_pages[min(row, len(block.row_pages) - 1)]

    def emit(self, start: int, end: int, prefix: str = "", heading: str | None = None) -> None:
        # Trim whitespace (such as block separators) at both edges, so that a span
        # holds only content.
        while start < end and self.text[start].isspace():
            start += 1
        while end > start and self.text[end - 1].isspace():
            end -= 1
        if start == end:
            return
        first = self.doc.blocks[self.block_at(start)]
        if not heading:  # by default the chunk takes its first block's heading
            heading = first.heading
        self.chunks.append(
            Chunk(
                self.doc_id,
                len(self.chunks),
                prefix + self.text[start:end],
                start,
                end,
                first.kind,
                heading,
                self.page_at(start),
                self.page_at(end - 1),
            )
        )


# ---------- structure ----------


def _hard_cut(text: str, start: int, end: int, max_tokens: int) -> list[tuple[int, int]]:
    out = []
    while start < end:
        cut = max(_advance(text, start, end, max_tokens), start + 1)
        out.append((start, cut))
        start = cut
    return out


def split_span(
    text: str, start: int, end: int, max_tokens: int, level: int = 0
) -> list[tuple[int, int]]:
    """Cut text[start:end] into consecutive spans of at most `max_tokens` each.

    Cuts are made at LEVELS[level] boundaries first. Only a piece that is still too long
    is cut again at a finer level.
    """
    if est_tokens(text[start:end]) <= max_tokens:
        return [(start, end)]
    if level == len(LEVELS):
        return _hard_cut(text, start, end, max_tokens)
    # the places this level allows a cut, strictly inside the span
    cuts = []
    for m in LEVELS[level].finditer(text, start, end):
        if start < m.end() < end:
            cuts.append(m.end())
    if not cuts:
        return split_span(text, start, end, max_tokens, level + 1)
    # the segments between cuts: (start, cut 1), (cut 1, cut 2), ..., (last cut, end)
    segment_starts = [start] + cuts
    segment_ends = cuts + [end]
    segments = list(zip(segment_starts, segment_ends))
    out: list[tuple[int, int]] = []
    cur_s, cur_e = segments[0]
    for seg_s, seg_e in segments[1:]:
        if (
            est_tokens(text[cur_s:seg_e]) <= max_tokens
            or est_tokens(text[cur_s:cur_e]) < MIN_TOKENS
        ):
            # Greedy: grow the current piece while it still fits.
            # A tiny piece (for example a section's title line before a long "(a)") is
            # never left alone. It goes with the next segment, and the finer level
            # below splits the two where they fit.
            cur_e = seg_e
        else:
            out += split_span(text, cur_s, cur_e, max_tokens, level + 1)
            cur_s = seg_s  # the next piece starts with this segment
            cur_e = seg_e
    return out + split_span(text, cur_s, cur_e, max_tokens, level + 1)


def _units(builder: _ChunkBuilder) -> list[tuple[int, int, bool]]:
    """Return the units of a document as (first block, last block, is_table).

    Text blocks that follow each other under the same heading form one unit. Each table
    is a unit of its own.
    """
    units: list[tuple[int, int, bool]] = []
    for i, b in enumerate(builder.doc.blocks):
        prev = builder.doc.blocks[i - 1] if i else None
        if (
            b.kind == "text"
            and prev is not None
            and prev.kind == "text"
            and prev.heading == b.heading
            and not units[-1][2]
        ):
            units[-1] = (units[-1][0], i, False)
        else:
            units.append((i, i, b.kind == "table"))
    return units


def header_row_count(rows: list[list[str]]) -> int:
    """Return how many rows at the top of a table to repeat in every piece.

    The first row is always repeated. The next row is added while the row above it has
    empty (merged) cells, because then its heading continues in the row below. Examples
    are a title row across the whole table, or "과태료 금액(만원)" over
    "1차 위반 | 2차 위반 | 3차 이상 위반". At most 3 rows are repeated, and at least one
    data row is left.
    """
    k = 1
    while k < min(3, len(rows) - 1) and "" in rows[k - 1]:
        k += 1
    return k


def _split_table(builder: _ChunkBuilder, i: int, max_tokens: int) -> None:
    """Split one table block into chunks by rows.

    The rows are the lines of the block text (parse.table_text writes one row per line).
    """
    block_start = builder.starts[i]
    block = builder.doc.blocks[i]
    text = block.text
    if est_tokens(text) <= max_tokens:
        builder.emit(block_start, block_start + len(text))
        return
    lines = text.split("\n")
    # the header rows, each with its newline, repeated at the top of every later piece
    header_rows = header_row_count(block.rows or [[]])
    header = ""
    for ln in lines[:header_rows]:
        header += ln + "\n"
    if est_tokens(header) > max_tokens // 2:
        # A very large header is a title box, not column names. Do not repeat it.
        header = ""
    budget = max_tokens - est_tokens(header)
    row_starts = [block_start]
    for ln in lines:
        row_starts.append(row_starts[-1] + len(ln) + 1)
    cur_s = row_starts[0]
    for r in range(1, len(lines) + 1):
        piece_end = row_starts[r] - 1  # the end of row r-1, without its newline
        if r < len(lines) and est_tokens(builder.text[cur_s : row_starts[r + 1] - 1]) <= budget:
            continue  # row r still fits in the current piece
        for ps, pe in split_span(builder.text, cur_s, piece_end, budget, level=3):
            if ps == block_start:
                prefix = ""  # the first piece has the header rows already
            else:
                prefix = header
            builder.emit(ps, pe, prefix=prefix)
        cur_s = row_starts[r]


def chunk_structure(doc: ParsedDocument, doc_id: str, max_tokens: int = 500) -> list[Chunk]:
    builder = _ChunkBuilder(doc, doc_id)
    for first, last, is_table in _units(builder):
        if is_table:
            _split_table(builder, first, max_tokens)
            continue
        start = builder.starts[first]
        end = builder.starts[last] + len(doc.blocks[last].text)
        for ps, pe in split_span(builder.text, start, end, max_tokens):
            builder.emit(ps, pe)
    return _merge_neighbours(builder, max_tokens)


def _norm(x: str | None) -> str:
    return re.sub(r"\W+", "", x or "")


def _merge_neighbours(builder: _ChunkBuilder, max_tokens: int) -> list[Chunk]:
    """Join neighbouring pieces under the same heading again when together they still fit.

    This is needed for two reasons. First, splitting is recursive, so leftovers from
    different levels are never packed together. An example is 제2조: the tail of ① was
    split by items, and then ② follows. Second, an annex's title line is a text unit,
    while its table is a unit of its own.
    A piece that repeats a table's header row can only take in the pieces after it. It
    is never taken into the piece before it.

    A chunk that is only its heading line is joined to the next chunk, whatever the
    next chunk's heading is. Examples are "IV. Procedural and Other Matters" right
    before "A. Review ...", or "SUPPLEMENTARY INFORMATION:". The merged chunk takes the
    next chunk's heading, which names the parent section anyway
    ("IV. ... / A. Review ...").
    """
    out: list[Chunk] = []
    for c in builder.chunks:
        prev = out[-1] if out else None
        plain = c.text == builder.text[c.start : c.end]
        if prev is not None and plain:
            heading_only = prev.heading is not None and _norm(prev.text) == _norm(prev.heading)
            text = prev.text + builder.text[prev.end : c.end]
            if (prev.heading == c.heading or heading_only) and est_tokens(text) <= max_tokens:
                prev.text = text
                prev.end = c.end
                prev.page_end = c.page_end
                prev.heading = c.heading
                if c.kind == "table":
                    prev.kind = "table"
                continue
        out.append(c)
    for i, c in enumerate(out):
        c.index = i
    return out


# ---------- fixed ----------


def chunk_fixed(
    doc: ParsedDocument, doc_id: str, size: int = 400, overlap: int = 60
) -> list[Chunk]:
    """Cut the text into windows of `size` tokens.

    Each window starts `size - overlap` tokens after the previous one. Cuts move back to
    a space or line break, so words stay whole.
    """
    builder = _ChunkBuilder(doc, doc_id)
    text = builder.text
    n = len(text)
    pos = 0
    while pos < n:
        end = _advance(text, pos, n, size)
        if end < n:
            end = _snap_back(text, pos, end)
        builder.emit(pos, end)
        if end >= n:
            break
        nxt = _snap_back(text, pos, _advance(text, pos, n, size - overlap))
        pos = nxt if nxt > pos else end  # always make progress
    return builder.chunks


STRATEGIES = {"structure": chunk_structure, "fixed": chunk_fixed}
