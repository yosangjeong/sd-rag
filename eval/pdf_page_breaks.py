"""Measure re-joining Korean words cut by a PDF page break, against the same statute's HWPX.

The parser joins wrapped lines inside a page (parse.KoreanSpacing.reflow, measured by
pdf_spacing.py) but not across pages: each page's text is its own block, and blocks are
joined by a blank line, so a word cut at the bottom of a page ("성" / "실하게") stays
cut and BM25 cannot find it whole. Citations and pages are unaffected. Not fixed before
the final measurement (docs/design.md, limitations); this script is the evidence.

- corpus: page breaks between two text blocks of the same heading in the Korean PDFs,
  Hangul on both sides, the next page not opening an item / article (RE_LINE_OPENER)
- truth: such breaks in the three statutes with an HWPX edition, located in the HWPX
  text by the 8 non-space characters on each side (found once), which says whether
  the text there was joined, spaced or a paragraph break; two rules are scored:
  KoreanSpacing.is_space as used for line wraps, and a strict rule that joins only when
  the joined word is a word of the same document

    cd backend && uv run python ../eval/pdf_page_breaks.py
"""

import re
from collections import Counter
from itertools import pairwise

from evalset import doc_texts
from pdf_spacing import HANGUL, RAW, corpus_pair

from sdrag.ingest import parse as P

PAIRS = ["kr-occupational-safety/rul", "kr-industrial-accident/dec", "kr-housing-lease/dec"]


def candidate(a: str, b: str) -> bool:
    a, b = a.rstrip(), b.lstrip()
    return bool(
        a and b and HANGUL.match(a[-1]) and HANGUL.match(b[0])
    ) and not P.RE_LINE_OPENER.match(b)


def corpus_breaks() -> tuple[int, int]:
    """(Korean PDF documents with a candidate break, candidate breaks)."""
    docs = n = 0
    for t in doc_texts().values():
        if t.file_type != "pdf" or t.lang != "ko":
            continue
        k = sum(
            1
            for a, b in pairwise(t.blocks)
            if a.kind == b.kind == "text" and a.page != b.page and a.heading == b.heading
            and candidate(t.text[a.start : a.end], t.text[b.start : b.end])
        )  # fmt: skip
        docs, n = docs + (k > 0), n + k
    return docs, n


def truth_marks(truth) -> tuple[str, list[str]]:
    """The HWPX text without spaces, and after each character: "" (joined), " " or
    "B" (block break)."""
    chars: list[str] = []
    mark: list[str] = []
    for b in truth.blocks:
        for ch in re.sub(r"\s+", " ", b.text.strip()):
            if ch == " ":
                if mark:
                    mark[-1] = mark[-1] or " "
            else:
                chars.append(ch)
                mark.append("")
        if mark:
            mark[-1] = "B"
    return "".join(chars), mark


def main() -> None:
    docs, n = corpus_breaks()
    print(f"corpus: {n} candidate page breaks in {docs} Korean PDFs\n")
    truth_of = {"": "join", " ": "space", "B": "break"}
    scored: Counter = Counter()
    for pair in PAIRS:
        truth = P.parse(next((RAW / "truth" / pair).glob("*.hwpx")))
        pdf = P.parse(next(corpus_pair(pair).glob("*.pdf")))
        spacing = P.KoreanSpacing([b.text for b in pdf.blocks if b.kind == "text"])
        ns, mark = truth_marks(truth)
        for a, b in pairwise(pdf.blocks):
            if not (a.kind == b.kind == "text" and a.page != b.page and candidate(a.text, b.text)):
                continue
            A, B = a.text.rstrip(), b.text.lstrip()
            left, right = re.sub(r"\s", "", A)[-8:], re.sub(r"\s", "", B)[:8]
            i = ns.find(left + right)
            if len(left) < 4 or len(right) < 4 or i < 0 or ns.find(left + right, i + 1) >= 0:
                scored["not located"] += 1
                continue
            want = truth_of[mark[i + len(left) - 1]]
            L, R = A.split()[-1], B.split()[0]
            loose = "space" if spacing.is_space(L, R) else "join"
            strict = "join" if spacing.words[(L + R).strip(P.WORD_EDGE_PUNCT)] else "space"
            scored["located"] += 1
            scored[f"truth {want}"] += 1
            for rule, got in (("is_space", loose), ("strict", strict)):
                scored[f"{rule}: right"] += got == want
                scored[f"{rule}: joined, truth joined"] += got == want == "join"
                scored[f"{rule}: joined, truth not"] += got == "join" != want
            print(
                f"{pair.split('/')[0]:24} p{a.page:<4} {L} / {R}  truth {want:5}  is_space {loose:5}  strict {strict}"
            )
    print()
    for k, v in scored.items():
        print(f"{k:30} {v}")


if __name__ == "__main__":
    main()
