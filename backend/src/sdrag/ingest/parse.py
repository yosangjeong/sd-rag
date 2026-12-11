"""Read PDF, HWPX and DOCX files and turn them into a flat list of blocks.

A block is one paragraph or one table. Every block records where it came from,
so the chat screen can show the source of an answer:

- PDF: the page number. Pages are fixed in a PDF.
- HWPX and DOCX: these files have no fixed pages (the page breaks depend on the
  program that shows the file). So the location is the nearest heading and the
  chunk's character range in the text.
- All formats: ``heading`` is the statute article (제N조) or the annex ([별표 N])
  that the block belongs to. This way a citation reads the same in every format.

Tables are written as ``| a | b |`` rows. This keeps the link between rows and
columns in the text that is embedded. A PDF page with no text we can extract is
marked ``needs_ocr`` (it is a scanned page). OCR is done in a later step.

PDF text is cleaned before blocks are made:

- Running headers and footers are removed. Examples: page numbers,
  "법제처 3 국가법령정보센터", and the CFR "VerDate ..." lines.
- Words split with a hyphen at the end of a line are joined again
  (``knowl-`` + ``edge``).
- Korean lines can wrap in the middle of a word ("목" / "적으로"). For each line
  break between two Hangul characters, we decide whether it was a space or
  nothing. The decision uses the document's own words (``KoreanSpacing``).

PDF text comes from pypdf. pypdf keeps the right column order on pages with two
columns (CFR). But pypdf knows nothing about tables. So pages with ruled tables
(the annexes from law.go.kr) are read with pdfplumber instead. Its tables become
table blocks, and only the text outside the tables is read as text. We do not use
pdfplumber for every page, because on a two-column page it reads each line across
both columns.
"""

import logging
import re
import zipfile
import zlib
from collections import Counter
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path
from typing import Literal

import pdfplumber
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from lxml import etree
from pypdf import PdfReader

from sdrag.common import versions
from sdrag.ingest.ocr import OcrEngine, split_markdown, transcribe_pages

# pypdf logs a fontTools warning for every CFF font it finds. For our US PDFs that
# was 1,500 lines. The warnings do not affect the text we extract, so we hide them.
logging.getLogger("pypdf").setLevel(logging.ERROR)
logging.getLogger("pdfminer").setLevel(logging.ERROR)

HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"

# An article start such as 제4조(해고 예고의 예외...) or 제12조의3(...), at the start
# of a paragraph or line. The title in brackets is required, because a wrapped line
# can also start with "제26조에 따른 ..." (a reference, not a new article).
# The title stays on its line and is at most 200 characters: if its ")" is missing
# ("제1조(목적 이 법은 ..."), the next ")" may be paragraphs away, and that whole text
# became the heading of every chunk below it (a 40,501-character heading, 12/3 review).
RE_ARTICLE = re.compile(r"^\s*(제\s*\d+\s*조(?:\s*의\s*\d+)?)\s*(\([^)\n]{0,200}\))")
# An annex header from law.go.kr: [별표 3], [별표 2의2] or [별표].
# It often comes after "■ <title> ".
RE_ANNEX = re.compile(r"\[별표\s*(\d+(?:\s*의\s*\d+)?)?\]")
# "부칙 <제18176호, 2021. 5. 18.>" starts the addenda (부칙).
# The articles in the addenda start again from 제1조.
RE_ADDENDA = re.compile(r"^\s*부\s*칙\s*(<[^>]*>)?\s*$|^\s*부\s*칙\s*<")
# A US section start: US Code "§ 203. Definitions", CFR "§ 541.4 Other laws ...",
# or "§ 825.103 [Reserved]". A title with a capital letter is required, because a
# wrapped reference to another section can also start a line
# ("§ 825.102 of this part", "§ 215(a), Sept. 23, 1966").
RE_SECTION = re.compile(
    r"^\s*§\s?(\d+(?:\.\d+)?[a-z]?)\.?\s+(\[Reserved\]|[A-Z][a-z].*)$", re.MULTILINE
)
# A section title that goes on to the next line ends in a joining word, for example
# "Filing a complaint with the" or
# "Employees employed in certain tobacco, cotton, sugar cane or".
RE_OPEN_END = re.compile(
    r"(?:[-,;]|\b(?:and|or|of|for|the|to|in|on|with|by|from|a|an|under|between|at|as))$"
)
# Federal Register notices have no § numbers. They start with labels such as
# "AGENCY:" and "SUMMARY:". ("ACTION: Final rule." is one line under AGENCY, not a
# heading of its own.) Their discussion is numbered "I. Background",
# "A. Review Under ...". Such a heading has no period at the end. This rule keeps out
# court case citations such as "V. P. Loftis Co., 167 F. 286.".
RE_FR_LABEL = re.compile(
    r"^\s*(AGENCY|SUMMARY|DATES?|ADDRESSES|FOR FURTHER INFORMATION CONTACT"
    r"|SUPPLEMENTARY INFORMATION):"
)
RE_FR_PART = re.compile(r"^\s*([IVX]+|[A-H])\.\s+([A-Z][^\n]{2,90}?)\s*$")


def _fr_part(line: str) -> re.Match | None:
    """A Federal Register part heading ("I. Background"), or None if the line is not one."""
    m = RE_FR_PART.match(line)
    if m and not m.group(2).endswith("."):
        return m
    return None


def starts_heading(line: str) -> bool:
    """Does this line start a new heading? Used to cut PDF pages into blocks."""
    return bool(
        RE_ARTICLE.match(line)
        or RE_ADDENDA.match(line)
        or RE_SECTION.match(line)
        or RE_FR_LABEL.match(line)
        or _fr_part(line)
        or line.lstrip().startswith(("[별표", "■"))
    )


@dataclass
class Block:
    kind: Literal["text", "table"]
    text: str
    index: int  # the block's position in the document (0, 1, 2, ...)
    page: int | None = None  # PDF only; the first page is 1
    # for example "제4조(해고 예고의 예외가 되는 근로자의 귀책사유)" or "[별표 3]"
    heading: str | None = None
    rows: list[list[str]] | None = None  # tables only: the text of each cell, row by row
    # For a table that goes on over later pages: the page of each row.
    # None means every row is on `page`.
    row_pages: list[int] | None = None


@dataclass
class ParsedDocument:
    path: str
    format: Literal["pdf", "hwpx", "docx"]
    blocks: list[Block] = field(default_factory=list)
    # pages with no text that were not read by OCR (or not yet)
    needs_ocr_pages: list[int] = field(default_factory=list)
    ocr_pages: list[int] = field(default_factory=list)  # pages whose text came from OCR
    # pages where the OCR check kept Textract's text instead of the first OCR's text
    ocr_replaced_pages: list[int] = field(default_factory=list)


class HeadingTracker:
    """Remember the current article or annex while we go through a statute in reading
    order. Each new block then gets the heading it belongs to."""

    def __init__(self) -> None:
        self.heading: str | None = None
        self.annex: str | None = None
        self.in_addenda = False
        # the current Federal Register "I." part; the "A." headings belong to it
        self.fr_part: str | None = None
        # headings marked by styles (DOCX), the outermost first
        self.outline_path: list[str] = []

    def update_annex(self, text: str) -> bool:
        """If the text starts with an annex header, remember the annex and return True.
        The header may come after "■ <statute title> "."""
        head = text.lstrip()[:80]
        m = RE_ANNEX.search(head)
        if m and head.startswith(("[별표", "■")):
            # In a statute the annexes come after the addenda.
            # So the text after an annex header is not part of 부칙 any more.
            self.annex = re.sub(r"\s+", " ", m.group(0))
            self.heading = None
            self.in_addenda = False
            return True
        return False

    def update(self, text: str) -> bool:
        """Look at the start of a block's text and update the current heading.
        Return True if the text starts an annex (see update_annex)."""
        if self.update_annex(text):
            return True
        if RE_ADDENDA.match(text):
            self.annex = None
            self.in_addenda = True
            self.heading = "부칙"
            return False
        m = RE_ARTICLE.match(text)
        if m:
            # An article after an annex starts a new part (for example a second statute
            # in the same upload). Without this reset, every later block kept the
            # annex's heading.
            article = re.sub(r"\s+", "", m.group(1)) + m.group(2)
            self.annex = None
            self.heading = f"부칙 {article}" if self.in_addenda else article
            return False
        if self.annex is not None:  # inside an annex, numbered items are not headings
            return False
        lines = text.split("\n")
        m = RE_SECTION.match(lines[0])
        if m:
            title = m.group(2).strip()
            for nxt in lines[1:4]:  # join a title that was wrapped over several lines
                if not RE_OPEN_END.search(title) or not nxt.strip():
                    break
                if title.endswith("-"):  # a word split with a hyphen: join with no space
                    title = title.rstrip("-") + nxt.strip()
                else:
                    title = title + " " + nxt.strip()
            self.heading = f"§ {m.group(1)} {title.rstrip('-').strip()}"
            return False
        m = RE_FR_LABEL.match(lines[0])
        if m:
            # A new notice starts. One Federal Register page can hold several notices.
            if m.group(1) == "AGENCY":
                self.fr_part = None
            self.heading = m.group(1)
            return False
        m = _fr_part(lines[0])
        if m:
            label = f"{m.group(1)}. {m.group(2)}"
            if re.fullmatch(r"[IVX]+", m.group(1)):
                self.fr_part = label
                self.heading = label
            else:
                self.heading = f"{self.fr_part} / {label}" if self.fr_part else label
        return False

    def outline(self, text: str, level: int) -> None:
        """A heading marked by the document's own styles (DOCX "Heading 2", "Title").
        This is for documents that are not statutes. The heading becomes the path of
        all open levels, for example "Chapter 1 / Section 2". It also ends an open
        annex or addenda, because a later chapter of a guide is neither."""
        self.annex = None
        self.in_addenda = False
        # keep the open levels above this one, then add this heading
        self.outline_path = self.outline_path[: max(level - 1, 0)]
        self.outline_path.append(re.sub(r"\s+", " ", text)[:100])
        self.heading = " / ".join(self.outline_path)

    @property
    def current(self) -> str | None:
        """The heading for the next block: the annex if we are in one, else the heading."""
        return self.annex or self.heading


def table_text(rows: list[list[str]]) -> str:
    """A table as text, with one "| a | b |" line per row.
    Line breaks inside a cell become spaces."""
    lines = []
    for row in rows:
        cells = [cell.replace("\n", " ") for cell in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


# ---------- HWPX ----------


def _hwpx_t(t_el) -> str:
    """The text of one HWPX text element (hp:t), with its tabs, line breaks and
    special spaces turned into normal characters."""
    parts = [t_el.text or ""]
    for child in t_el:
        name = etree.QName(child).localname
        if name == "tab":
            parts.append("\t")
        elif name == "lineBreak":
            parts.append("\n")
        elif name in ("fwSpace", "nbSpace"):
            # Fixed-width and non-breaking spaces are spaces. Writing "" here
            # used to glue the words on each side together.
            parts.append(" ")
        # any other element adds no text of its own, only its tail
        parts.append(child.tail or "")
    return "".join(parts)


def _hwpx_cell_text(tc) -> str:
    """All the text inside a table cell, also the text of tables inside it.
    The paragraphs are joined with spaces."""
    texts = []
    for p in tc.iter(f"{HP}p"):
        pieces = []
        for run in p.findall(f"{HP}run"):
            for t in run.findall(f"{HP}t"):
                pieces.append(_hwpx_t(t))
        line = "".join(pieces)
        if line.strip():
            texts.append(line.strip())
    return " ".join(texts)


def _hwpx_sublists(el) -> list:
    """The outermost subLists inside a drawn object, in document order. A drawn object
    is, for example, a text box (its drawText), a group of shapes, or a picture's
    caption. subLists inside these subLists are read later by walk."""
    out = []
    for child in el:
        if etree.QName(child).localname == "subList":
            out.append(child)
        else:
            out += _hwpx_sublists(child)
    return out


def _hwpx_table(tbl) -> list[list[str]]:
    """Build the table grid, putting each cell at its own address.

    rowCnt and colCnt are only a starting size. Files made by other converters can
    put cells outside that size (then the grid grows). They can also leave out a
    cell's address (then the cell takes the next place in its row)."""
    ncol = int(tbl.get("colCnt") or 0)
    rows = [[""] * ncol for _ in range(int(tbl.get("rowCnt") or 0))]
    for i, tr in enumerate(tbl.findall(f"{HP}tr")):
        for j, tc in enumerate(tr.findall(f"{HP}tc")):
            # use the cell's own address if it has one, else its place in the file
            addr = tc.find(f"{HP}cellAddr")
            if addr is not None:
                r = int(addr.get("rowAddr", i))
                c = int(addr.get("colAddr", j))
            else:
                r = i
                c = j
            # grow the grid when a cell lies past it
            while len(rows) <= r:
                rows.append([""] * ncol)
            if len(rows[r]) <= c:
                rows[r] += [""] * (c + 1 - len(rows[r]))
            # for merged cells, the text sits in the first (top-left) cell
            rows[r][c] = _hwpx_cell_text(tc)
    # pad every row to the widest one, so the grid is a rectangle
    width = max((len(r) for r in rows), default=0)
    padded = []
    for row in rows:
        padded.append(row + [""] * (width - len(row)))
    return padded


def parse_hwpx(path: Path) -> ParsedDocument:
    """Read an HWPX file (a zip of XML files) into blocks."""
    doc = ParsedDocument(str(path), "hwpx")
    with zipfile.ZipFile(path) as z:
        # The text is in Contents/section0.xml, section1.xml, and so on.
        # Read them in number order.
        names = []
        for name in z.namelist():
            if re.match(r"Contents/section\d+\.xml$", name):
                names.append(name)

        def section_number(name: str) -> int:
            return int(re.search(r"\d+", name).group())

        names.sort(key=section_number)
        try:
            sections = [etree.fromstring(z.read(n)) for n in names]
        except (etree.XMLSyntaxError, zipfile.BadZipFile, EOFError, zlib.error) as e:
            # A section is cut off or damaged. The original lxml or zip error meant
            # nothing to the user, so we show a clear message instead.
            raise UnreadableFile("파일이 손상되어 읽을 수 없습니다 (HWPX 본문 오류)") from e
    tracker = HeadingTracker()

    def add(kind, text, rows=None):
        """Add one block, with the heading it belongs to."""
        if kind == "text":
            tracker.update(text)
        else:  # an annex title is often in the first row of the annex's table
            tracker.update_annex(" ".join(rows[0]))
        doc.blocks.append(Block(kind, text, len(doc.blocks), heading=tracker.current, rows=rows))

    def walk(paragraphs):
        """Read paragraphs in order. Text goes into `buf` until a table or a text box
        interrupts it; then the text so far becomes a block of its own."""
        for p in paragraphs:
            buf: list[str] = []
            for run in p.findall(f"{HP}run"):
                for child in run:
                    tag = etree.QName(child).localname
                    if tag == "t":
                        buf.append(_hwpx_t(child))
                    elif tag == "tbl":
                        if "".join(buf).strip():
                            add("text", "".join(buf).strip())
                        buf = []
                        single_column = all(
                            len(tr.findall(f"{HP}tc")) == 1 for tr in child.findall(f"{HP}tr")
                        )
                        if single_column:
                            # A table with one column is a layout box, not a real table
                            # (law.go.kr puts each annex inside one). Read each cell like
                            # body text, so tables inside it stay tables. We count the
                            # cells in each row, as for DOCX, because colCnt is only a
                            # hint about the size.
                            for tc in child.findall(f"{HP}tr/{HP}tc"):
                                walk(tc.findall(f"{HP}subList/{HP}p"))
                        else:
                            rows = _hwpx_table(child)
                            # an empty table adds nothing
                            if rows and any(any(r) for r in rows):
                                add("table", table_text(rows), rows)
                    elif tag not in ("ctrl", "secPr"):
                        # Text boxes (hp:rect > hp:drawText) and other drawn objects
                        # keep their text in a subList. We read it where it stands,
                        # like a layout box.
                        lists = _hwpx_sublists(child)
                        if lists:
                            if "".join(buf).strip():
                                add("text", "".join(buf).strip())
                            buf = []
                            for sub in lists:
                                walk(sub.findall(f"{HP}p"))
                    # Skipped: ctrl (headers, footers, page numbers), secPr, pictures.
            if "".join(buf).strip():
                add("text", "".join(buf).strip())

    for sec in sections:
        walk(sec.findall(f"{HP}p"))
    return doc


# ---------- DOCX ----------


# DOCX heading style names: "Heading 1" to "Heading 9" (or the Korean "제목 1"),
# and "Title"
RE_DOCX_HEADING = re.compile(r"^(?:Heading|제목)\s*(\d)$|^(Title)$", re.IGNORECASE)


def _docx_heading_level(para) -> int | None:
    """The level of a paragraph with a heading style: "Title" is 0, "Heading N" is N.
    None if the paragraph is not a heading."""
    try:
        m = RE_DOCX_HEADING.match(para.style.name or "")
    except (KeyError, AttributeError):  # the style is missing from styles.xml
        return None
    if not m:
        return None
    if m.group(2):  # "Title"
        return 0
    return int(m.group(1))


def _docx_cell_text(cell) -> str:
    """The text of a table cell: its paragraphs and, in order, any table inside it.
    A table inside the cell is written as rows "a · b" joined by "; ".

    We do not use python-docx's cell.text, because it leaves out tables inside the
    cell. Their values were lost (for example a table of figures inside a summary
    table)."""
    parts = []

    def visit(container):
        for el in container.iterchildren():
            # read like body paragraphs, so tracked insertions count too
            if el.tag == f"{W}p":
                parts.append(_docx_para_text(el))
            elif el.tag == f"{W}tbl":
                inner = Table(el, cell)
                row_texts = []
                for row in inner.rows:
                    cell_texts = [_docx_cell_text(c) for c in row.cells]
                    row_texts.append(" · ".join(cell_texts))
                parts.append("; ".join(row_texts))
            elif el.tag in (f"{W}sdt", f"{W}customXml"):  # a content control in the cell
                content = _docx_control_content(el)
                if content is not None:
                    visit(content)

    visit(cell._tc)
    non_empty = [part for part in parts if part.strip()]
    return "\n".join(non_empty).strip()


def _docx_control_content(el):
    """The element that holds a content control's paragraphs and tables: the
    w:sdtContent of a w:sdt (None if it has none), or the w:customXml itself."""
    if el.tag == f"{W}sdt":
        return el.find(f"{W}sdtContent")
    return el


def _docx_para_text(p) -> str:
    """A paragraph's text as Word shows it after all tracked changes are accepted.

    Text inside tracked insertions (w:ins), content controls and smart tags counts.
    python-docx's Paragraph.text skips these, so we do not use it. Deleted text
    (w:delText) does not count.

    A text box (w:txbxContent) is stored twice: once as a DrawingML mc:Choice and
    once as a VML mc:Fallback. We read only the Choice. Reading both gave the text
    twice ("상자글상자글"). The box's paragraphs go on lines of their own after the
    paragraph's text, not glued to it."""
    out: list[str] = []
    boxes: list[str] = []

    def visit(el):
        for node in el:
            if node.tag == f"{MC}Fallback":
                continue
            if node.tag == f"{W}txbxContent":
                # The box's paragraphs, also those in a table inside the box.
                # Paragraphs of a box inside this box are read with that box.
                for q in node.iter(f"{W}p"):
                    inside_paragraph = any(a.tag == f"{W}p" for a in _ancestors(q, node))
                    if inside_paragraph:  # it belongs to a box inside this box
                        continue
                    box_text = _docx_para_text(q).strip()
                    if box_text:
                        boxes.append(box_text)
            elif node.tag == f"{W}t":
                out.append(node.text or "")
            elif node.tag == f"{W}tab":
                out.append("\t")
            elif node.tag in (f"{W}br", f"{W}cr"):
                out.append("\n")
            else:
                visit(node)

    visit(p)
    if not boxes:
        return "".join(out)
    # the paragraph's own text first, then each text box paragraph on its own line
    return "\n".join(["".join(out), *boxes])


def _ancestors(el, stop):
    """The parents of el, then their parents, and so on, up to stop (stop itself is
    not included)."""
    a = el.getparent()
    while a is not None and a is not stop:
        yield a
        a = a.getparent()


def parse_docx(path: Path) -> ParsedDocument:
    """Read a DOCX file into blocks."""
    doc = ParsedDocument(str(path), "docx")
    try:
        docx = Document(str(path))
    except (etree.XMLSyntaxError, zipfile.BadZipFile, EOFError, zlib.error, KeyError) as e:
        # Damaged XML or a missing part. The original error type meant nothing to the
        # user, so we show a clear message instead.
        raise UnreadableFile("파일이 손상되어 읽을 수 없습니다 (DOCX 본문 오류)") from e
    except ValueError as e:
        # python-docx: "not a Word file", for a macro document (.docm) or a template
        # (.dotx) renamed to .docx. They have word/document.xml, so they pass the check
        # at upload, but their content type is another one.
        raise UnreadableFile(
            "DOCX 문서가 아닙니다 (매크로 문서나 서식 파일은 Word에서 .docx로 저장해 올려 주세요)"
        ) from e
    except RuntimeError as e:
        # zipfile: "File ... is encrypted, password required for extraction"
        raise UnreadableFile("암호가 걸린 파일은 읽을 수 없습니다 (암호를 풀어 올려 주세요)") from e
    tracker = HeadingTracker()

    def walk(container_el, parent):
        """Read the paragraphs and tables inside an element, in order."""
        for el in container_el.iterchildren():
            # content controls (used in forms and cover pages): read what is inside
            if el.tag in (f"{W}sdt", f"{W}customXml"):
                content = _docx_control_content(el)
                if content is not None:
                    walk(content, parent)
            elif el.tag == f"{W}p":
                para = Paragraph(el, parent)
                text = _docx_para_text(el).strip()
                if text:
                    is_annex = tracker.update(text)
                    # A paragraph with a heading style ends an open annex, unless it is
                    # the annex's own title.
                    level = _docx_heading_level(para)
                    if level is not None and not is_annex:
                        tracker.outline(text, level)
                    doc.blocks.append(Block("text", text, len(doc.blocks), heading=tracker.current))
            elif el.tag == f"{W}tbl":
                table = Table(el, parent)
                if all(len(tr.findall(f"{W}tc")) == 1 for tr in el.findall(f"{W}tr")):
                    # A table with one column is a layout box: read each cell as body text.
                    for r, tc in enumerate(el.findall(f"{W}tr/{W}tc")):
                        walk(tc, table.cell(r, 0))
                    continue
                rows = []
                for row in table.rows:
                    # We keep the cell elements themselves in `seen`, so that lxml
                    # gives back the same Python objects and `is` can compare them.
                    seen = []
                    cells = []
                    # python-docx repeats a merged cell in every place it covers.
                    # We keep its text only in the first place.
                    for cell in row.cells:
                        already_seen = any(cell._tc is t for t in seen)
                        if already_seen:
                            cells.append("")
                        else:
                            cells.append(_docx_cell_text(cell))
                        seen.append(cell._tc)
                    rows.append(cells)
                has_text = any(c.strip() for r in rows for c in r)
                if not has_text:  # an empty table, as in HWPX
                    continue
                tracker.update_annex(" ".join(rows[0]))
                doc.blocks.append(
                    Block(
                        "table",
                        table_text(rows),
                        len(doc.blocks),
                        heading=tracker.current,
                        rows=rows,
                    )
                )

    walk(docx.element.body, docx)
    return doc


# ---------- PDF ----------


def split_statute_text(text: str) -> list[str]:
    """Cut one page of text where an article or annex starts.
    Each piece then has only one heading."""
    pieces = []
    cur = []  # the lines of the piece being built
    for line in text.splitlines():
        if starts_heading(line) and cur:
            pieces.append("\n".join(cur))
            cur = []
        cur.append(line)
    if cur:
        pieces.append("\n".join(cur))
    result = []
    for piece in pieces:
        if piece.strip():
            result.append(piece.strip())
    return result


# The line positions where running headers and footers are: the first 3 lines
# (0, 1, 2) and the last 2 lines (-2, -1) of a page.
EDGE = (0, 1, 2, -2, -1)


def _edge_key(line: str) -> str:
    """A line made comparable between pages: every number becomes "#" and all spaces
    are removed. Numbers are ignored because page numbers change. Spaces are ignored
    because pypdf and pdfplumber space the same header differently
    ("§ 778.311" and "§778.311")."""
    return re.sub(r"\s+", "", re.sub(r"\d+", "#", line))


def strip_running_lines(pages: list[str]) -> list[str]:
    """Remove running headers and footers from every page.

    A line counts as a running header or footer when the same text (numbers aside)
    is at the same line position (EDGE) on at least 3 pages, and also on:

    - 20% of the pages, for the top 3 lines. A lower share is needed here because
      law.go.kr prints no header on annex pages, and in some statutes most pages
      are annex pages.
    - 50% of the pages, for the bottom 2 lines. A higher share is needed here
      because body text repeats at the bottom. Every article of 직업안정법 ends in
      "[전문개정 2009. 10. 9.]" (at 6 of 16 page ends). A table of fines had the
      same last cell ("500만원") at the end of 4 pages in a row. The only real
      footer in the corpus (GPO's "VerDate ...") is on every page.

    Why at least 3 pages: in a statute of 5 pages, two "[별표 N] 삭제 <...>" pages
    also match each other.

    The rule looks only at line positions. So a body line that repeats in the
    middle of pages is kept. But a body line that repeats at the edge of pages can
    still be removed. Two guards protect against that:

    - A table row ("| ... |") is never a running line. On OCR'd pages, the header
      row of a scanned table repeats on every page.
    - If every line of a page would be removed, the page is kept whole (short pages
      made of one repeated form)."""
    if len(pages) < 3:
        return pages
    # the lines of each page, blank lines left out
    lines = []
    for page in pages:
        page_lines = []
        for ln in page.splitlines():
            if ln.strip():
                page_lines.append(ln)
        lines.append(page_lines)
    # for each (position, line text) at an edge: on how many pages it appears
    counts: dict[tuple[int, str], int] = {}
    for ls in lines:
        for pos in EDGE:
            if -len(ls) <= pos < len(ls):
                key = (pos, _edge_key(ls[pos]))
                counts[key] = counts.get(key, 0) + 1
    # the share of pages a line must appear on: 20% at the top, 50% at the bottom
    share = {}
    for pos in EDGE:
        if pos >= 0:
            share[pos] = 0.2
        else:
            share[pos] = 0.5
    out = []
    for ls in lines:
        drop = set()  # positions of this page's lines that are running headers or footers
        for pos in EDGE:
            if not -len(ls) <= pos < len(ls):  # the page has fewer lines than that
                continue
            if ls[pos].lstrip().startswith("|"):  # a table row is never a running line
                continue
            if counts[(pos, _edge_key(ls[pos]))] >= max(3, share[pos] * len(pages)):
                drop.add(pos % len(ls))
        # Nothing would be left, so these lines are the page's body, not a header.
        if len(drop) == len(ls):
            drop = set()
        kept = []
        for j, ln in enumerate(ls):
            if j not in drop:
                kept.append(ln)
        out.append("\n".join(kept))
    return out


def dehyphenate(text: str) -> str:
    """Join English words that were split with a hyphen at the end of a line.

    "knowl-\\nedge" becomes "knowledge". The US Code style "commod -\\nities" is
    joined too. A hyphen followed by a space is a real hyphen: "non- \\nmanagement"
    becomes "non-management". We join only before a lowercase letter, so list
    dashes and Korean text are not changed."""
    text = re.sub(r"(\w)- +\n(?=[a-z])", r"\1-", text)
    return re.sub(r"(\w) ?-\n(?=[a-z])", r"\1", text)


# The numbers and letters that start a list item: ①, "1.", "가.", "1)", "가)", "(1)".
# RE_CELL_ITEM and RE_LINE_OPENER both start with these.
LIST_MARKERS = r"[①-⑳]|\d+\.|[가-하]\.|\d+\)|[가-하]\)|\(\d+\)"
# A line inside a table cell that starts a list item: "1. 가설공사", "가. 굴착",
# "※ 비고", "① 간담도계". Before ① was added, such a line was glued to the line
# before it ("진찰① 간담도계").
RE_CELL_ITEM = re.compile(r"^(" + LIST_MARKERS + r"|[※ㆍ·-])")


def _pdf_cell(cell: str | None) -> str:
    """Join the lines of a PDF table cell.

    In a PDF cell a line breaks wherever the column ends. In Korean that can be in
    the middle of a word ("조" / "립"). So we join the lines without a space, except
    before a list item and between English words."""
    if not cell:
        return ""  # None means the place is covered by a merged cell
    lines = []
    for ln in cell.split("\n"):
        if ln.strip():
            lines.append(ln.strip())
    out = lines[0] if lines else ""
    for ln in lines[1:]:
        english = out[-1:].isascii() and ln[0].isascii() and out[-1:].isalnum()
        if RE_CELL_ITEM.match(ln) or english:
            out += " " + ln
        else:
            out += ln
    return out


# A table must keep at least this share of the characters inside its box (see
# _pdf_tables).
MIN_CELL_COVERAGE = 0.8


def _pdf_tables(page) -> list:
    """The tables drawn with lines (ruled tables) on a page, from top to bottom.

    - A row cut by a page break has no line on the cut side. pdfplumber would then
      treat it as text. So we add a line where the page's vertical lines start and
      end.
    - Tables with one column are layout boxes (law.go.kr puts each annex inside
      one). They are read as text, as in HWPX and DOCX.
    - Two columns where the second column never holds more than 2 characters are
      not a table. They are a paragraph in a frame whose border cuts off the last
      letter ("...이상으로 한다 | .").
    - Some tables keep less than MIN_CELL_COVERAGE of the characters inside their
      box. They lost text in cells that pdfplumber could not fill. (We saw this in a
      ministry press release: quotes in a box with 3 columns came out empty.) The
      area of such a table is read as text instead.
    - A table with no characters at all (the grid of a blank form) is dropped, as
      HWPX and DOCX drop theirs. It made a chunk of empty cells.
    """
    # the vertical lines of the page; we add a line where they start and where they end
    v = []
    for e in page.edges:
        if e["orientation"] == "v":
            v.append(e)
    if v:
        top = min(e["top"] for e in v)
        bottom = max(e["bottom"] for e in v)
        settings = {"explicit_horizontal_lines": [top, bottom]}
    else:
        settings = {}
    tables = []
    for t in page.find_tables(settings):
        rows = t.extract()
        cols = max((len(r) for r in rows), default=0)
        if cols < 2:  # one column: a layout box
            continue
        if cols == 2 and all(len((r[-1] or "").strip()) <= 2 for r in rows):
            continue  # a paragraph in a frame whose border cuts off its last letter
        # compare the characters inside the table's box with the characters its cells kept
        inside = sum(not c["text"].isspace() for c in page.within_bbox(t.bbox).chars)
        kept = 0
        for r in rows:
            for cell in r:
                kept += len(re.sub(r"\s", "", cell or ""))
        # skip an empty table (as in HWPX and DOCX) or one that lost text
        if not kept or kept < MIN_CELL_COVERAGE * inside:
            continue
        tables.append(_widen_unruled(page, t))
    return sorted(tables, key=lambda t: t.bbox[1])


class _Table:
    """A table read again from the positions of its text. It offers the two things
    _pdf_page_parts uses from a pdfplumber table: `bbox` and `extract()`."""

    def __init__(self, bbox, rows) -> None:
        self.bbox = bbox
        self.rows = rows

    def extract(self):
        return self.rows


def _latin_page(page) -> bool:
    """Is more than 90% of the page's text made of ASCII (English) characters?"""
    chars = []  # the page's characters, spaces left out
    for c in page.chars:
        if not c["text"].isspace():
            chars.append(c["text"])
    latin = sum(c.isascii() for c in chars)
    return bool(chars) and latin / len(chars) > 0.9


def _widen_unruled(page, t):
    """Read an English table without row lines again, from the positions of its text.

    CFR tables have lines only around a few headings. pdfplumber, which follows the
    lines, then finds only the part in the middle that has lines. All values of a
    column are piled up in one cell ("0\n130\n130 ..."), and the columns next to it
    are read as text.

    We spot this when every filled cell of a row holds the same number of lines
    (3 or more). Then the table's strip of its page column is read again by text
    alignment. The new table is kept if it has more columns and rows. Korean pages are left
    as they are, because law.go.kr tables have lines."""
    rows = t.extract()
    # a row is "piled up" when every filled cell holds the same number (3 or more) of lines
    stacked = False
    for r in rows:
        line_breaks = set()  # how many line breaks each filled cell holds
        for c in r:
            if c:
                line_breaks.add(c.count("\n"))
        if len(line_breaks) == 1 and max((c or "").count("\n") for c in r) >= 2:
            stacked = True
            break
    if not stacked or not _latin_page(page):
        return t
    x0, _, x1, _ = page.bbox
    cx = (t.bbox[0] + t.bbox[2]) / 2  # the table's middle
    # the page column the table is in (the whole page if no column holds it)
    col = (x0, x1)
    for a, b in _pdf_columns(page, x0, x1):
        if a <= cx < b:
            col = (a, b)
            break
    box = (col[0], t.bbox[1], min(col[1], x1), t.bbox[3])  # the table's height in its column
    band = page.crop(box)
    text_rows = band.extract_table({"vertical_strategy": "text", "horizontal_strategy": "text"})
    width = max((len(r) for r in rows), default=0)
    # keep the new reading only if it has more columns and more rows than before
    if not text_rows:
        return t
    if max(len(r) for r in text_rows) <= width or len(text_rows) <= len(rows):
        return t
    cleaned_rows = []
    for r in text_rows:
        if any((c or "").strip() for c in r):  # a blank row is left out
            cleaned_rows.append([_unruled_cell(c) for c in r])
    return _Table(box, cleaned_rows)


def _unruled_cell(cell: str | None) -> str:
    """Clean one cell of a CFR table that was read again.

    The rows of dots that lead to a value are removed ("Jun ......" becomes "Jun").
    The minus sign is put back: GPO's font stores it as the code of "¥" ("¥370")."""
    cell = re.sub(r"\s*[.…]{3,}\s*", " ", cell or "").strip()
    return re.sub(r"¥(?=\d)", "−", cell)


def _center(obj) -> tuple[float, float]:
    """The middle point (x, y) of a character or other object on a PDF page."""
    return (obj["x0"] + obj["x1"]) / 2, (obj["top"] + obj["bottom"]) / 2


def _pdf_columns(page, x0: float, x1: float) -> list[tuple[float, float]]:
    """The columns of a page, as (left x, right x) ranges.

    The page is cut at the gaps between columns (gutters). A gutter is a vertical
    strip at least 4pt wide, in the middle 70% of the page, that almost no character
    touches. CFR pages have 2 columns and Federal Register pages have 3.

    We look at characters, not words. CFR's gutter is so narrow (8pt) that
    pdfplumber glues words from both sides together ("compensa" + "amount").

    Why "almost no character": a line across the full width (a table title, or the
    top of a page that the last notice shares) crosses a gutter. So a strip may
    have up to 25% of the characters of the busiest 1pt strip.

    Two checks keep pages with one column whole:

    - The 6pt to the right of the gap must be dense (50% of the busiest strip),
      because all lines of a column start at the same x. On a page where the lines
      of one column only end unevenly (a law.go.kr annex page), there is no such
      edge. We measured 0.22-0.28 there, and 0.62-0.80 at real CFR and Federal
      Register gutters.
    - A cut must leave 20% of the characters on each side. Otherwise it is only the
      page margin."""
    chars = page.chars
    if len(chars) < 500:
        return [(x0, x1)]
    n = int(x1 - x0) + 1
    # for every 1pt strip across the page: how many characters touch it
    cover = [0] * n
    for c in chars:
        for b in range(max(0, int(c["x0"] - x0)), min(n, int(c["x1"] - x0) + 1)):
            cover[b] += 1
    low = max(cover) * 0.25
    cuts = []
    run = []  # the 1pt strips of the empty-looking stretch we are following now
    for b in range(int(n * 0.15), int(n * 0.85)):
        if cover[b] <= low:  # few characters here: maybe part of a gutter
            run.append(b)
            continue
        # the stretch ended: a gutter if it was wide enough and a column starts right after
        if len(run) >= 4 and sum(cover[b : b + 6]) / 6 >= 0.5 * max(cover):
            cut = x0 + (run[0] + run[-1] + 1) / 2
            left = 0  # the number of characters left of the cut
            for c in chars:
                if _center(c)[0] < cut:
                    left += 1
            if 0.2 <= left / len(chars) <= 0.8:
                cuts.append(cut)
        run = []
    edges = [x0, *cuts, x1 + 1]
    return list(pairwise(edges))


def _is_running(key: str, running: set[str]) -> bool:
    """Is a line from pdfplumber one of the header or footer lines found in pypdf's text?

    Page numbers ("#") are removed first, because the two libraries put them at
    opposite ends of the Federal Register header. A match at the start is enough,
    because pypdf glues GPO's sideways stamp onto the "VerDate ..." footer and
    pdfplumber does not."""
    key = key.replace("#", "")
    for r in running:
        r = r.replace("#", "")
        if key == r:
            return True
        if min(len(key), len(r)) >= 8 and r.startswith(key):
            return True
    return False


def _pdf_page_parts(page, tables, running: set[str]) -> list[tuple[str, object]]:
    """The parts of a page with tables, in reading order: ("text", str) and
    ("table", rows). We go column by column, and from top to bottom in each column.

    Each character goes to exactly one region, chosen by its middle point. So
    nothing is lost or doubled at a border. Text next to a table (at the same
    height) comes after the table.

    Left out of the text:

    - characters inside tables (they are in the table parts),
    - turned characters (GPO's sideways stamp in the margin),
    - the page's header and footer lines. `running` holds the lines that
      strip_running_lines removed from pypdf's text of this page. They are removed
      across the full page width before the page is cut into columns."""
    x0, top, x1, bottom = page.bbox

    def in_table(obj) -> bool:
        """Is the object's middle point inside one of the tables?"""
        cx, cy = _center(obj)
        return any(t.bbox[0] <= cx <= t.bbox[2] and t.bbox[1] <= cy <= t.bbox[3] for t in tables)

    def is_body_char(o) -> bool:  # standing upright and not inside a table
        return o.get("upright", True) and not in_table(o)

    base = page.filter(is_body_char)
    lines = base.extract_text_lines()
    # the heights (top, bottom) of the header and footer lines among the first 3
    # and the last 2 lines
    drop = []
    for ln in [*lines[:3], *lines[-2:]]:
        if _is_running(_edge_key(ln["text"]), running):
            drop.append((ln["top"], ln["bottom"]))
    if drop:

        def outside_running_lines(o) -> bool:
            return not any(t <= _center(o)[1] <= b for t, b in drop)

        base = base.filter(outside_running_lines)
    parts: list[tuple[str, object]] = []
    for cx0, cx1 in _pdf_columns(base, x0, x1):
        # the tables whose middle lies in this column, top to bottom (`tables` comes
        # from _pdf_tables sorted by top, and picking some of them keeps that order)
        col_tables = []
        for t in tables:
            if cx0 <= (t.bbox[0] + t.bbox[2]) / 2 < cx1:
                col_tables.append(t)
        # the column is cut into regions at the top of each table
        bounds = [top]
        for t in col_tables:
            bounds.append(t.bbox[1])
        bounds.append(bottom + 1)
        for k, (y0, y1) in enumerate(pairwise(bounds)):
            if k:  # region k comes after table k-1, so that table goes first
                rows = col_tables[k - 1].extract()
                cleaned_rows = []
                for row in rows:
                    cleaned_rows.append([_pdf_cell(c) for c in row])
                parts.append(("table", cleaned_rows))

            # The region's bounds are fixed now, as a default argument. Without it,
            # the function would see the loop's later values.
            def in_region(o, a=(cx0, cx1, y0, y1)) -> bool:
                cx, cy = _center(o)
                return a[0] <= cx < a[1] and a[2] <= cy < a[3]

            region = base.filter(in_region)
            text = region.extract_text() or ""
            if text.strip():
                parts.append(("text", text))
    return parts


# A line that starts something (a list item, an article, a note). The line break
# before it is a real break, not a wrapped line.
RE_LINE_OPENER = re.compile(r"^\s*(" + LIST_MARKERS + r"|제\s*\d+\s*조|부\s*칙|[<\[※■○ㆍ·-])")
# punctuation removed from both ends of a word before it is counted
WORD_EDGE_PUNCT = "「」『』“”‘’\"'(),.:;·ㆍ<>[]"


class KoreanSpacing:
    """Decide whether a line break in a Korean PDF was a space.

    Korean text wraps lines anywhere, also in the middle of a word ("목" / "적으로").
    pypdf keeps no sign of a space at the break. We compared with the HWPX text of
    the same statutes: 36% of line breaks between two Hangul characters are spaces.
    So neither "always a space" nor "always join" is right.

    The document teaches us its own words. Words in the middle of a line have real
    spacing, so they make a vocabulary. For a break between a left piece L and a
    right piece R:

    1. If L+R is a word, and it is at least as frequent as L or R alone, join them
       ("목적으로").
    2. Else, if L and R are both words, put a space ("사항을" "규정함을").
    3. Else, use statistics about word edges: how often words start with R's first
       3 syllables and end with L's last 3, compared with how often those pieces
       appear at all.

    This is 88% and 85% correct on the two statutes with HWPX ground truth (36%
    before; eval/pdf_spacing.py). A vocabulary from the whole corpus scored 2-4
    points more, but it would make every upload depend on the public corpus's
    words.
    """

    def __init__(self, texts: list[str]) -> None:
        """Count the words of the document, and their starts, ends and inner pieces."""
        self.words: Counter = Counter()
        for text in texts:
            for line in text.split("\n"):
                # skip the first and last word of a line: they may be parts of words
                for w in line.split()[1:-1]:
                    w = w.strip(WORD_EDGE_PUNCT)
                    if w:
                        self.words[w] += 1
        self.starts: Counter = Counter()  # first 1-3 syllables of words
        self.ends: Counter = Counter()  # last 1-3 syllables of words
        self.within: Counter = Counter()  # pieces of 1-3 syllables anywhere in words
        for w, n in self.words.items():
            for k in range(1, min(3, len(w)) + 1):
                self.starts[w[:k]] += n
                self.ends[w[-k:]] += n
            # every piece of 1 to 3 syllables inside the word, each counted once per word
            pieces = set()
            for k in (1, 2, 3):
                for a in range(len(w) - k + 1):
                    pieces.add(w[a : a + k])
            for sub in pieces:
                self.within[sub] += n

    def is_space(self, left: str, right: str) -> bool:
        """Was the break between the word piece `left` and the piece `right` a space?"""
        L = left.strip(WORD_EDGE_PUNCT)
        R = right.strip(WORD_EDGE_PUNCT)
        if not L or not R:
            return True
        # how often L+R, L and R are each seen as a whole word
        joined = self.words[L + R]
        l_n = self.words[L]
        r_n = self.words[R]
        if joined and joined >= min(l_n, r_n):  # rule 1: one word, so join
            return False
        if l_n and r_n:  # rule 2: two words, so a space
            return True
        # rule 3: how much R looks like the start of a word and L like the end of one
        l3 = L[-3:]
        r3 = R[:3]
        start = self.starts[r3] / (self.within[r3] or 1)
        end = self.ends[l3] / (self.within[l3] or 1)
        return start * end >= 0.2

    def reflow(self, text: str) -> str:
        """Join Hangul lines that were wrapped (with a space or without one).
        Every other line break is kept."""
        lines = text.split("\n")
        out = [lines[0]]
        for line in lines[1:]:
            prev = out[-1].rstrip()
            nxt = line.lstrip()
            # a break between two Hangul characters, and the next line starts nothing new
            if (
                prev
                and nxt
                and "가" <= prev[-1] <= "힣"
                and "가" <= nxt[0] <= "힣"
                and not RE_LINE_OPENER.match(nxt)
            ):
                space = self.is_space(prev.split()[-1], nxt.split()[0])
                if space:
                    out[-1] = prev + " " + nxt
                else:
                    out[-1] = prev + nxt
            else:
                out.append(line)
        return "\n".join(out)


# A scan with more pages than this is refused with a message. OCR takes about 14 s
# a page on 4 threads, so 300 pages take about 18 minutes. That is well inside the
# worker's 120-minute scale-in protection. (While the job runs, the queue message is
# kept hidden for longer and longer: see Heartbeat in worker/main.py.)
MAX_OCR_PAGES = 300


def _stamped_scan(text: str, page) -> bool:
    """Is this a scan with only a stamp or a page number as text?

    True for a page with less than 50 characters of text and an image that covers
    more than half of it."""
    if len("".join(text.split())) >= 50:
        return False
    w = float(page.width)
    h = float(page.height)
    covered = 0  # the area of the page under images (each image cut to the page edges)
    for im in page.images:
        im_w = max(0.0, min(im["x1"], w) - max(im["x0"], 0.0))
        im_h = max(0.0, min(im["bottom"], h) - max(im["top"], 0.0))
        covered += im_w * im_h
    return covered >= 0.5 * w * h


class UnreadableFile(ValueError):
    """A file that cannot be read at all. The message is shown to the user as it is."""


def _damaged_pdf(e: Exception) -> UnreadableFile:
    """The error for a PDF that pypdf or pdfplumber could not read."""
    return UnreadableFile(f"손상되었거나 끝까지 받지 못한 PDF입니다 ({type(e).__name__})")


def _open_pdf(path: Path) -> PdfReader:
    """Open a PDF with pypdf. A locked or damaged file raises UnreadableFile."""
    try:
        reader = PdfReader(path)
        # Many locked PDFs open with an empty password, so we try that first.
        if reader.is_encrypted and not reader.decrypt(""):
            raise UnreadableFile(
                "암호가 걸린 PDF라 읽을 수 없습니다 (암호를 풀고 다시 올려 주세요)"
            )
        _ = len(reader.pages)  # a broken list of pages fails here
        return reader
    except UnreadableFile:
        raise
    except Exception as e:  # pypdf raises several error types for a damaged file
        raise _damaged_pdf(e) from e


def _plumber(path: Path):
    """Open the PDF with pdfplumber. pdfminer (used by pdfplumber) can refuse a file
    that pypdf accepted, so this can raise UnreadableFile too."""
    try:
        return pdfplumber.open(path, password="")
    except Exception as e:
        raise _damaged_pdf(e) from e


def _pdf_page(
    i, raw_text, clean_text, page, ocr_candidates, rotated, doc
) -> list[tuple[str, object]] | None:
    """The parts of one page for parse_pdf. None for a page with no text; such a
    page is added to doc.needs_ocr_pages."""
    if not raw_text.strip() or (i in ocr_candidates and i not in doc.ocr_pages):
        doc.needs_ocr_pages.append(i)  # no text, or OCR failed on it
        return None
    if i in doc.ocr_pages:
        return split_markdown(clean_text)
    # A turned (rotated) page: pdfplumber gives positions as if the page were not
    # turned, and the table and column logic mixed up the text. pypdf's text reads
    # such a page in the right order, so we use it and look for no tables.
    tables = [] if i in rotated else _pdf_tables(page)
    if not tables:
        return [("text", clean_text)]
    # The header and footer lines that strip_running_lines took out: lines that are
    # in the raw text but not in the clean text.
    raw_keys = []
    for ln in raw_text.splitlines():
        if ln.strip():
            raw_keys.append(_edge_key(ln))
    clean_keys = []
    for ln in clean_text.splitlines():
        if ln.strip():
            clean_keys.append(_edge_key(ln))
    running = Counter(raw_keys)
    running.subtract(clean_keys)
    removed = set()
    for k, n in running.items():
        if n > 0:
            removed.add(k)
    return _pdf_page_parts(page, tables, removed)


def parse_pdf(path: Path, ocr: OcrEngine | None = None, progress=None) -> ParsedDocument:
    """Read a PDF into blocks.

    Pages without a text layer are read by `ocr`, if it is given. Their text then
    goes through the same clean-up as extracted text (headers, line wraps,
    headings), and their "| a | b |" tables become table blocks. Without `ocr`, or
    if OCR fails on a page, such pages are only listed in needs_ocr_pages."""
    doc = ParsedDocument(str(path), "pdf")
    tracker = HeadingTracker()
    reader = _open_pdf(path)
    try:  # damaged page content fails only here, after _open_pdf's checks
        page_texts = [page.extract_text() or "" for page in reader.pages]
    except Exception as e:
        raise _damaged_pdf(e) from e
    rotated = set()  # the pages that the file turns (the first page is 1)
    for i, page in enumerate(reader.pages, start=1):
        if page.rotation % 360:
            rotated.add(i)
    ocr_candidates = []  # the pages with no text layer (the first page is 1)
    for i, t in enumerate(page_texts, start=1):
        if not t.strip():
            ocr_candidates.append(i)
    if ocr is not None:
        # A scan with a little text stamped on it ("Scanned with CamScanner", a page
        # number, a fax header) is a scan too, so we OCR it. (No page of the corpus
        # is like this, checked on 2026-11-16.)
        with _plumber(path) as plumber:
            stamped = set()
            for i, (t, page) in enumerate(zip(page_texts, plumber.pages), 1):
                if t.strip() and _stamped_scan(t, page):
                    stamped.add(i)
                # pdfplumber keeps every page it read until it is closed (about 9 MB each)
                page.close()
            # the pages with no text plus the stamped scans, in page order
            ocr_candidates = sorted(set(ocr_candidates).union(stamped))
        if len(ocr_candidates) > MAX_OCR_PAGES:
            raise UnreadableFile(
                f"스캔 쪽이 {len(ocr_candidates)}쪽으로 한 번에 처리할 수 있는 {MAX_OCR_PAGES}쪽을 넘습니다 "
                "(나눠서 올려 주세요)"
            )
    if ocr is not None and ocr_candidates:
        for i, res in transcribe_pages(path, ocr_candidates, ocr, progress=progress).items():
            page_texts[i - 1] = res.text
            if not res.text.strip():  # read, but empty: still a page with no text
                continue
            doc.ocr_pages.append(i)
            if res.replaced:
                doc.ocr_replaced_pages.append(i)
        doc.ocr_pages.sort()
        doc.ocr_replaced_pages.sort()
    clean_texts = strip_running_lines(page_texts)
    page_parts: list[tuple[int, list[tuple[str, object]]]] = []
    with _plumber(path) as plumber:
        for i, (raw_text, clean_text, page) in enumerate(
            zip(page_texts, clean_texts, plumber.pages), start=1
        ):
            try:
                parts = _pdf_page(i, raw_text, clean_text, page, ocr_candidates, rotated, doc)
            finally:
                # Close each page when done. With 113 pages open, memory went up to 1 GB.
                # Closed one by one, it stays at 91 MB.
                page.close()
            if parts is not None:
                page_parts.append((i, parts))

    # the words used to join wrapped Korean lines come from all the document's text
    all_texts = []
    for _, parts in page_parts:
        for kind, content in parts:
            if kind == "text":
                all_texts.append(content)
    spacing = KoreanSpacing(all_texts)
    # The page where the last table block ends. (A block's `page` is its first page.)
    table_end = 0
    for i, parts in page_parts:
        for kind, content in parts:
            if kind == "text":
                text = spacing.reflow(dehyphenate(content))
                for piece in split_statute_text(text):
                    tracker.update(piece)
                    doc.blocks.append(
                        Block("text", piece, len(doc.blocks), page=i, heading=tracker.current)
                    )
                continue
            rows = content
            prev = doc.blocks[-1] if doc.blocks else None
            if (
                prev is not None
                and prev.kind == "table"
                and table_end == i - 1
                and parts[0] == (kind, content)
                and len(prev.rows[0]) == len(rows[0])
            ):
                # The page starts with the rest of the last page's table, so both are
                # one table. A first row with an empty first cell is the second half
                # of a row that the page break cut in two. ("번호" is printed on the
                # first half only.)
                if not rows[0][0] and prev.rows[-1][0]:
                    last = prev.rows[-1]
                    joined_row = []
                    for x, y in zip(last, rows[0], strict=True):
                        joined_row.append((x + " " + y).strip())
                    prev.rows[-1] = joined_row
                    rows = rows[1:]
                # The page of every row: first the pages of the earlier rows (all on
                # the table's first page, if not listed yet), then this page for the
                # new rows.
                if prev.row_pages:
                    earlier_pages = prev.row_pages
                else:
                    earlier_pages = [prev.page] * len(prev.rows)
                prev.row_pages = earlier_pages + [i] * len(rows)
                prev.rows += rows
                prev.text = table_text(prev.rows)
                table_end = i
                continue
            tracker.update_annex(" ".join(rows[0]))
            table_end = i
            doc.blocks.append(
                Block(
                    "table",
                    table_text(rows),
                    len(doc.blocks),
                    page=i,
                    heading=tracker.current,
                    rows=rows,
                )
            )
    return doc


# The first bytes of an OLE file: an old binary HWP or DOC, or an encrypted DOCX.
# The full signature has 8 bytes (D0 CF 11 E0 A1 B1 1A E1); we check the first 4.
OLE = b"\xd0\xcf\x11\xe0"
# A zip upload (up to 50 MB) that would unpack to more than this is refused. This
# stops a "zip bomb". lxml and python-docx keep the whole XML in memory, at several
# times its size, and the worker has 4 GB.
MAX_UNZIPPED = 200 * 2**20


def sniff_format(path: Path) -> str:
    """Find the file's format from its content, not from its extension.

    A file that is not one of the three formats raises UnreadableFile with a message
    for the user. Examples: an old .hwp renamed to .hwpx, a .docx with a password,
    a damaged zip."""
    with path.open("rb") as f:
        head = f.read(1024)
    # "%PDF" may come after some other bytes (the PDF standard allows it in the first 1 KB)
    if b"%PDF" in head:
        return "pdf"
    if head.startswith(OLE):
        raise UnreadableFile(
            "한글 구버전(HWP)·DOC 파일이거나 암호가 걸린 문서입니다. "
            "HWPX, DOCX 또는 PDF로 저장해 올려 주세요"
        )
    if head.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(path) as z:
                infos = z.infolist()
                names = {i.filename for i in infos}
                if sum(i.file_size for i in infos) > MAX_UNZIPPED:
                    raise UnreadableFile("압축을 푼 크기가 너무 큰 파일입니다")
                if "word/document.xml" in names:
                    return "docx"
                if "mimetype" in names:
                    mimetype = z.read("mimetype")[:64]
                else:
                    mimetype = b""
                if "Contents/header.xml" in names or mimetype.startswith(b"application/hwp"):
                    return "hwpx"
        except zipfile.BadZipFile as e:
            raise UnreadableFile("파일이 손상되어 열 수 없습니다") from e
    raise UnreadableFile(f"{path.name}: PDF, DOCX, HWPX만 읽을 수 있습니다")


def parse(path: str | Path, ocr: OcrEngine | None = None, progress=None) -> ParsedDocument:
    """Read any supported file into blocks.

    The format is found from the content, not from the extension (an uploaded .hwpx
    may really be an HWP file). `ocr` reads scanned PDF pages (see parse_pdf).
    progress(done, total) is called as those pages are read."""
    path = Path(path)
    fmt = sniff_format(path)
    if fmt == "pdf":
        doc = parse_pdf(path, ocr, progress)
    elif fmt == "hwpx":
        doc = parse_hwpx(path)
    else:
        doc = parse_docx(path)
    return mark_versions(doc)


# law.go.kr's "현행 법령" also contains amendments that are not in force yet. Such an
# article appears twice: first the version in force now, then the amended version,
# which ends in "[시행일: 2026. 11. 27.] 제18조의3". Both have the same heading. So they
# were put in the same chunk, and an answer gave the two rules side by side. It also
# dated the amendment by its <개정 ...> date, which is the date it was passed, not
# the date it takes effect. There are 87 such markers in 14 corpus statutes, in every
# format. Many take effect on 2026-12-08.
RE_EFFECTIVE = re.compile(r"\[시행일\s*:\s*(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.?\s*\]([^\n]*)")
# an article number: 제12조 or 제12조의3
RE_ARTICLE_ID = re.compile(r"제\s*(\d+)\s*조(?:\s*의\s*(\d+))?")


def _article_id(text: str) -> str | None:
    """The article number at the start of the text ("제12조의3"), or None."""
    m = RE_ARTICLE_ID.match(text)
    if not m:
        return None
    return _article_name(m)


def _article_name(m: re.Match) -> str:
    """The article name from an RE_ARTICLE_ID match, for example 제12조 or 제12조의3."""
    if m.group(2):
        return f"제{m.group(1)}조의{m.group(2)}"
    return f"제{m.group(1)}조"


def mark_versions(doc: ParsedDocument) -> ParsedDocument:
    """Give each of the two versions of an amended article a heading of its own.

    For each marker "[시행일: D] 제N조 ...":

    - The amended version runs from the last block that starts article 제N조 up to
      the marker. It gets the heading "<heading> [D 시행]".
    - The version before it (the earlier run of 제N조) gets
      "<heading> [개정 전, D 전까지]".

    Both labels are facts that are true on any day. Which version is in force is
    decided when a question is answered (agent/answer.py gets today's date).
    Different headings also keep the two versions in separate chunks."""
    blocks = doc.blocks

    def starts(i: int, article_id: str) -> bool:
        """Does block i start the article article_id?"""
        m = RE_ARTICLE.match(blocks[i].text)
        # RE_ARTICLE_ID allows the spaces that "제 12 조" may have
        return bool(m) and _article_id(m.group(1)) == article_id

    # for each article: the (block number, date) of each of its markers
    marks: dict[str, list[tuple[int, str]]] = {}
    for k, b in enumerate(blocks):
        for m in RE_EFFECTIVE.finditer(b.text):  # a block can hold several markers
            date = f"{m.group(1)}. {int(m.group(2))}. {int(m.group(3))}."
            for x in RE_ARTICLE_ID.finditer(m.group(4)):
                article_id = _article_name(x)
                found = marks.setdefault(article_id, [])
                if (k, date) not in found:
                    found.append((k, date))

    def find_start(article_id: str, start_at: int) -> int | None:
        """The nearest block at or before start_at that starts the article.
        None if there is no such block."""
        for i in range(start_at, -1, -1):
            if starts(i, article_id):
                return i
        return None

    def date_key(d: str) -> tuple[int, ...]:
        """A date as numbers, so dates sort in time order: "2026. 12. 8." gives
        (2026, 12, 8)."""
        return tuple(int(x) for x in d.rstrip(".").split(". "))

    for article_id, markers in marks.items():
        last = max(k for k, _ in markers)
        new = find_start(article_id, last)
        if new is None:
            continue  # the article was not found before the marker
        after_title = (blocks[new].heading or "").split(")")[-1]
        if "[" in after_title:
            continue  # the heading already has a label
        # The version before it is the run of the same article right before. (Its
        # title may differ: "근로감독관의 권한" became "노동감독관의 권한".) If another
        # heading comes in between, the earlier run is a different article with the
        # same number (for example 제1조 of a 부칙), so it is not used.
        old = find_start(article_id, new - 1)
        if old is not None:
            heading_changes = any(blocks[i].heading != blocks[old].heading for i in range(old, new))
            if heading_changes:
                old = None
        # The amended version's date is a marker that the version before it does not
        # also have. (In 근로기준법 제116조 both versions have
        # "[시행일: 2027. 1. 1.] 제116조제1항제2호", and only the second one has
        # "[시행일: 2026. 12. 8.] 제116조제2항제1호".)
        dates = []  # markers inside the amended version
        before = set()  # markers inside the version before it
        for k, d in markers:
            if new <= k <= last:
                dates.append(d)
            if old is not None and old <= k < new:
                before.add(d)
        if not dates:
            continue
        # If it has several dates of its own, take the earliest one, when the version
        # starts to apply. (제72조 applies from 2027. 4. 28., and only its 제5항 from
        # 2027. 10. 28.)
        own = []
        for d in dates:
            if d not in before:
                own.append(d)
        if not own:
            own = dates
        date = min(own, key=date_key)
        # label the amended version, then the version before it
        base = blocks[new].heading
        for i in range(new, last + 1):
            if blocks[i].heading == base:
                blocks[i].heading = versions.amended_label(base, date)
        if old is not None:
            prev = blocks[old].heading
            for i in range(old, new):
                blocks[i].heading = versions.before_label(prev, date)
    return doc
