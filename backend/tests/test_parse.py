import zipfile

import pytest
from docx import Document

from sdrag.ingest.parse import (
    HeadingTracker,
    KoreanSpacing,
    UnreadableFile,
    _pdf_cell,
    dehyphenate,
    parse,
    split_statute_text,
    strip_running_lines,
)

# ---------- headings ----------


def headings(texts):
    h, out = HeadingTracker(), []
    for t in texts:
        h.update(t)
        out.append(h.current)
    return out


def test_article_heading_needs_title():
    assert headings(["제4조(해고 예고의 예외) 법 제26조에서 ...", "제26조에 따른 사유는 ..."]) == [
        "제4조(해고 예고의 예외)",
        "제4조(해고 예고의 예외)",  # a wrapped line starting with 제26조 is not a new article
    ]


def test_article_with_branch_number():
    assert headings(["제12조의 3 (질환) 내용"]) == ["제12조의3(질환)"]


def test_addenda_articles_are_prefixed():
    got = headings(["제1조(목적) ...", "부칙 <제436호, 2025. 2. 21.>", "제1조(시행일) ..."])
    assert got == ["제1조(목적)", "부칙", "부칙 제1조(시행일)"]


def test_annex_heading_after_title_marker():
    got = headings(
        ["제7조(벌칙) ...", "■ 근로기준법 시행규칙 [별표 3] <신설 2025. 2. 21>", "1. 질환"]
    )
    assert got == ["제7조(벌칙)", "[별표 3]", "[별표 3]"]


def test_split_statute_text_on_article_starts():
    page = "제1조(목적) 이 법은\n목적으로 한다.\n제2조(정의) 이 법에서\n제26조에 따른"
    assert split_statute_text(page) == [
        "제1조(목적) 이 법은\n목적으로 한다.",
        "제2조(정의) 이 법에서\n제26조에 따른",
    ]


def test_us_section_headings_need_a_capitalised_title():
    assert headings(
        [
            "§ 203. Definitions\nAs used in this chapter",
            "§ 825.102 of this part. For purposes of",  # wrapped cross-reference
            "§ 215(a), Sept. 23, 1966, 80 Stat. 830",  # amendment note
            "§ 541.4 Other laws and collective bar-",
            "§ 825.103 [Reserved]",
        ]
    ) == [
        "§ 203 Definitions",
        "§ 203 Definitions",
        "§ 203 Definitions",
        "§ 541.4 Other laws and collective bar",
        "§ 825.103 [Reserved]",
    ]


def test_wrapped_section_titles_are_rejoined():
    assert headings(
        [
            "§ 825.401 Filing a complaint with the\nFederal Government.\n(a) A complaint",
            "§ 651 Congressional statement of findings and\ndeclaration of purpose and policy\n(a)",
            "§ 652 Definitions\nFor the purposes of this chapter",  # complete: next line is body
        ]
    ) == [
        "§ 825.401 Filing a complaint with the Federal Government.",
        "§ 651 Congressional statement of findings and declaration of purpose and policy",
        "§ 652 Definitions",
    ]


def test_federal_register_headings():
    assert headings(
        [
            "AGENCY: Employment and Training Administration, Labor.",
            "ACTION: Final rule.",
            "SUMMARY: The Department rescinds ...",
            "I. Background and History",
            "IV. Procedural and Other Matters",
            "A. Review Under Executive Order 12866",
            "V. P. Loftis Co., 167 F. (2d) 286.",  # a case citation, not a heading
            "AGENCY: Institute of Museum and Library Services.",  # next notice on the page
            "A. Background",
        ]
    ) == [
        "AGENCY",
        "AGENCY",
        "SUMMARY",
        "I. Background and History",
        "IV. Procedural and Other Matters",
        "IV. Procedural and Other Matters / A. Review Under Executive Order 12866",
        "IV. Procedural and Other Matters / A. Review Under Executive Order 12866",
        "AGENCY",
        "A. Background",
    ]


def test_split_statute_text_on_us_sections():
    page = "end of the last one.\n§ 541.100 General rule for executive\nemployees."
    assert split_statute_text(page) == [
        "end of the last one.",
        "§ 541.100 General rule for executive\nemployees.",
    ]


# ---------- PDF cleanup ----------


def test_running_headers_and_footers_are_dropped_by_position():
    words = "가나다라마"
    pages = [
        "\n".join(
            [
                f"법제처 {i} 국가법령정보센터",
                "근로기준법",
                f"사용자는 {w}에 관하여",
                f"<개정 20{i}0. 5. 26.>",  # recurs on every page (digits aside), mid-page
                f"② 다만, {w}의 경우",
                f"{w}한다.",
                f"VerDate Sep<11>2014 Frm 0{i}",
            ]
        )
        for i, w in enumerate(words, start=1)
    ]
    out = strip_running_lines(pages)
    assert out[0].split("\n") == [
        "사용자는 가에 관하여",
        "<개정 2010. 5. 26.>",
        "② 다만, 가의 경우",
        "가한다.",
    ]
    assert strip_running_lines(pages[:2]) == pages[:2]  # too few pages to tell


def test_body_lines_repeating_at_page_ends_are_kept():
    # a fine table running over pages 4-7 of 10 ends every page with an amount
    # (each page has a line of its own: a page whose every line repeats is kept whole)
    pages = [
        f"법제처 {i} 국가법령정보센터\n본문 {i}쪽\n제{i}조 {'가나다라마바사아자차'[i - 1]}\n가나다\n라마바"
        for i in range(1, 11)
    ]
    for i, amount in zip(range(3, 7), ("500만원", "300만원", "500만원", "200만원")):
        pages[i] += f"\n{amount}"
    out = strip_running_lines(pages)
    assert [p.split("\n")[-1] for p in out[3:7]] == ["500만원", "300만원", "500만원", "200만원"]
    assert all(not p.startswith("법제처") for p in out)


def test_dehyphenate_rejoins_soft_hyphens_only():
    assert dehyphenate("knowl-\nedge") == "knowledge"
    assert dehyphenate("commod -\nities") == "commodities"  # US Code typesetting
    assert dehyphenate("non- \nmanagement") == "non-management"
    assert dehyphenate("Subpart H-\nDefinitions") == "Subpart H-\nDefinitions"
    assert dehyphenate("근로-\n계약") == "근로-\n계약"


# ---------- DOCX ----------


def make_docx(path):
    d = Document()
    d.add_paragraph("제1조(목적) 이 규칙은 목적으로 한다.")
    box = d.add_table(rows=2, cols=1)  # single-column layout box around an annex
    box.cell(0, 0).text = "■ 시행규칙 [별표 1] <개정 2021. 11. 19.>"
    box.cell(1, 0).text = "1. 첫째 사유"
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).merge(t.cell(0, 1)).text = "질환명과 코드"
    t.cell(1, 0).text = "고혈압"
    t.cell(1, 1).text = "O10"
    d.save(path)


def test_docx_blocks_and_tables(tmp_path):
    p = tmp_path / "a.docx"
    make_docx(p)
    doc = parse(p)
    assert doc.format == "docx"
    assert [(b.kind, b.heading) for b in doc.blocks] == [
        ("text", "제1조(목적)"),
        ("text", "[별표 1]"),
        ("text", "[별표 1]"),
        ("table", "[별표 1]"),
    ]
    assert doc.blocks[-1].rows == [["질환명과 코드", ""], ["고혈압", "O10"]]
    assert doc.blocks[-1].text == "| 질환명과 코드 |  |\n| 고혈압 | O10 |"


# ---------- HWPX ----------

SEC = (
    '<hs:sec xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section" '
    'xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph">{}</hs:sec>'
)


def p(inner):
    return f"<hp:p><hp:run>{inner}</hp:run></hp:p>"


def tc(r, c, text, rs=1, cs=1):
    return (
        f"<hp:tc><hp:subList>{p(f'<hp:t>{text}</hp:t>')}</hp:subList>"
        f'<hp:cellAddr colAddr="{c}" rowAddr="{r}"/><hp:cellSpan colSpan="{cs}" rowSpan="{rs}"/></hp:tc>'
    )


def make_hwpx(path, sections):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/hwp+zip")
        z.writestr("Contents/header.xml", "<hh:head xmlns:hh='x'/>")
        for i, body in enumerate(sections):
            z.writestr(f"Contents/section{i}.xml", SEC.format(body))


def test_hwpx_sections_tables_and_header_skipped(tmp_path):
    header = (
        "<hp:ctrl><hp:header><hp:subList>"
        + p("<hp:t>머리말</hp:t>")
        + "</hp:subList></hp:header></hp:ctrl>"
    )
    body = p(header + "<hp:t>제4조(해고) 내용<hp:tab/>끝</hp:t>")
    table = (
        '<hp:tbl rowCnt="2" colCnt="2"><hp:tr>' + tc(0, 0, "질환명", cs=2) + "</hp:tr>"
        "<hp:tr>" + tc(1, 0, "고혈압") + tc(1, 1, "O10") + "</hp:tr></hp:tbl>"
    )
    annex = p("<hp:t>■ 시행규칙 [별표 3] &lt;신설&gt;</hp:t>") + p(table)
    path = tmp_path / "a.hwpx"
    make_hwpx(path, [body, annex])
    doc = parse(path)
    assert doc.format == "hwpx"
    assert [(b.kind, b.heading, b.text) for b in doc.blocks] == [
        ("text", "제4조(해고)", "제4조(해고) 내용\t끝"),  # header text dropped
        ("text", "[별표 3]", "■ 시행규칙 [별표 3] <신설>"),
        ("table", "[별표 3]", "| 질환명 |  |\n| 고혈압 | O10 |"),
    ]


def test_format_is_sniffed_not_taken_from_extension(tmp_path):
    p_ = tmp_path / "looks-like.hwpx"
    make_docx(p_)
    assert parse(p_).format == "docx"
    hwp = tmp_path / "annex.hwpx"
    hwp.write_bytes(b"\xd0\xcf\x11\xe0" + b"\0" * 100)  # HWP 5.x (OLE) named .hwpx
    with pytest.raises(ValueError, match="HWP"):  # UnreadableFile, a ValueError
        parse(hwp)


def test_pdf_cell_lines_rejoin_korean_words_but_keep_items_apart():
    assert (
        _pdf_cell("작업발판 일체형 거푸집 조\n립 및 해체") == "작업발판 일체형 거푸집 조립 및 해체"
    )
    assert _pdf_cell("1. 가설공사\n2. 굴착 및 발\n파 공사") == "1. 가설공사 2. 굴착 및 발파 공사"
    assert _pdf_cell("Nitro\nmethane") == "Nitro methane"
    assert _pdf_cell(None) == ""  # covered by a merged cell


def test_korean_line_wraps_are_rejoined_from_the_documents_own_words():
    body = [
        "이 규칙은 산업안전보건법 시행에 필요한 사항을 규정함을 목적으로 한다.",
        "사업주는 근로자의 안전을 위하여 필요한 사항을 정한다.",
        "고용노동부장관은 목적으로 정한 사항을 공표한다.",
    ]
    spacing = KoreanSpacing(["\n".join(body)])
    wrapped = "필요한 사항을 규정함을 목\n적으로 한다. 그 밖에 필요한\n사항을 정한다.\n① 사업주는"
    assert spacing.reflow(wrapped) == (
        "필요한 사항을 규정함을 목적으로 한다. 그 밖에 필요한 사항을 정한다.\n① 사업주는"
    )


def test_docx_heading_styles_become_headings(tmp_path):
    from docx import Document

    d = Document()
    d.add_heading("Guide", 0)
    d.add_heading("1. Leave", 1)
    d.add_heading("1.1 Annual", 2)
    d.add_paragraph("15 days after one year.")
    d.add_heading("2. Pay", 1)
    d.add_paragraph("Monthly.")
    d.save(tmp_path / "g.docx")
    heads = [(b.heading, b.text) for b in parse(tmp_path / "g.docx").blocks]
    assert heads[3] == ("1. Leave / 1.1 Annual", "15 days after one year.")
    assert heads[5] == ("2. Pay", "Monthly.")


def test_nested_docx_tables_keep_their_values(tmp_path):
    from docx import Document

    d = Document()
    t = d.add_table(rows=1, cols=2)
    t.rows[0].cells[0].text = "매출"
    inner = t.rows[0].cells[1].add_table(rows=1, cols=2)
    inner.rows[0].cells[0].text, inner.rows[0].cells[1].text = "국내", "120억 원"
    d.save(tmp_path / "n.docx")
    rows = parse(tmp_path / "n.docx").blocks[0].rows
    assert rows == [["매출", "국내 · 120억 원"]]


def test_encrypted_and_broken_pdfs_fail_with_a_readable_reason(tmp_path):
    import pypdf

    from sdrag.ingest.parse import UnreadableFile

    w = pypdf.PdfWriter()
    w.add_blank_page(100, 100)
    w.encrypt(user_password="pw", owner_password="o")
    w.write(tmp_path / "e.pdf")
    (tmp_path / "b.pdf").write_bytes(b"%PDF-1.7\n1 0 obj <<")
    for name, words in (("e.pdf", "암호"), ("b.pdf", "손상")):
        try:
            parse(tmp_path / name)
            raise AssertionError("should fail")
        except UnreadableFile as e:
            assert words in str(e)


def test_amended_article_versions_get_their_own_headings():
    from sdrag.ingest.parse import Block, ParsedDocument, mark_versions

    texts = [
        (
            "제18조의3(난임치료휴가) ① ... 최초 2일은 유급으로 한다.<개정 2024. 10. 22.>",
            "제18조의3(난임치료휴가)",
        ),
        ("[본조신설 2017. 11. 28.]", "제18조의3(난임치료휴가)"),
        (
            "제18조의3(난임치료휴가) ① ... 최초 4일은 유급으로 한다.<개정 2024. 10. 22., 2026. 5. 26.>",
            "제18조의3(난임치료휴가)",
        ),
        ("[본조신설 2017. 11. 28.]\n[시행일: 2026. 11. 27.] 제18조의3", "제18조의3(난임치료휴가)"),
        ("제19조(육아휴직) ① ...", "제19조(육아휴직)"),
    ]
    doc = ParsedDocument(
        "x", "hwpx", [Block("text", t, i, heading=h) for i, (t, h) in enumerate(texts)]
    )
    heads = [b.heading for b in mark_versions(doc).blocks]
    assert heads[:2] == ["제18조의3(난임치료휴가) [개정 전, 2026. 11. 27. 전까지]"] * 2
    assert heads[2:4] == ["제18조의3(난임치료휴가) [2026. 11. 27. 시행]"] * 2
    assert heads[4] == "제19조(육아휴직)"


def test_unruled_cfr_cells_lose_leader_dots_and_get_their_minus_back():
    from sdrag.ingest.parse import _unruled_cell

    assert _unruled_cell("Jun.............................................") == "Jun"
    assert _unruled_cell("¥370") == "−370"
    assert _unruled_cell(None) == ""


def test_versions_with_a_new_title_and_a_marker_both_versions_carry():
    from sdrag.ingest.parse import Block, ParsedDocument, mark_versions

    texts = [  # 근로기준법 제116조 / 최저임금법 제26조, shortened
        ("제116조(과태료) ① ... 근로감독관의 요구 ...", "제116조(과태료)"),
        ("[시행일: 2027. 1. 1.] 제116조제1항제2호", "제116조(과태료)"),
        ("제116조(과태료) ① ... 노동감독관의 요구 ...", "제116조(과태료)"),
        ("[시행일: 2027. 1. 1.] 제116조제1항제2호\n[시행일: 2026. 12. 8.] 제116조제2항제1호",
         "제116조(과태료)"),
        ("제117조(근로감독관의 권한) ① ...", "제117조(근로감독관의 권한)"),
        ("제117조(노동감독관의 권한) ① ...", "제117조(노동감독관의 권한)"),
        ("[시행일: 2027. 10. 28.] 제117조제5항", "제117조(노동감독관의 권한)"),
        ("[시행일: 2027. 4. 28.] 제117조", "제117조(노동감독관의 권한)"),
    ]  # fmt: skip
    doc = ParsedDocument(
        "x", "hwpx", [Block("text", t, i, heading=h) for i, (t, h) in enumerate(texts)]
    )
    heads = [b.heading for b in mark_versions(doc).blocks]
    # the 2027 marker is on both versions: the 12. 8. one tells them apart
    assert heads[:2] == ["제116조(과태료) [개정 전, 2026. 12. 8. 전까지]"] * 2
    assert heads[2:4] == ["제116조(과태료) [2026. 12. 8. 시행]"] * 2
    # the old title is labelled too; of two own markers the earlier date
    assert heads[4] == "제117조(근로감독관의 권한) [개정 전, 2027. 4. 28. 전까지]"
    assert heads[5:] == ["제117조(노동감독관의 권한) [2027. 4. 28. 시행]"] * 3


def test_version_labels_round_trip_and_status_follows_the_date():
    import datetime as dt

    from sdrag.agent.answer import version_status
    from sdrag.common import versions

    h = "제18조의3(난임치료휴가)"
    assert versions.split_label(versions.amended_label(h, "2026. 11. 27.")) == (
        h,
        "amended",
        dt.date(2026, 11, 27),
    )
    assert versions.split_label(versions.before_label(h, "2026. 11. 27."))[1:] == (
        "before",
        dt.date(2026, 11, 27),
    )
    assert versions.split_label(h) == (h, None, None)
    new, old = versions.amended_label(h, "2026. 11. 27."), versions.before_label(h, "2026. 11. 27.")
    assert version_status(new, dt.date(2026, 11, 13))[1].startswith("not in force today")
    assert version_status(old, dt.date(2026, 11, 13))[1].startswith("in force today")
    assert version_status(new, dt.date(2026, 12, 1))[1].startswith("in force today")
    assert version_status(old, dt.date(2026, 12, 1))[1].startswith("not in force today")


def test_docx_reads_content_controls_and_tracked_insertions(tmp_path):
    import copy

    from docx import Document as NewDocument
    from lxml import etree

    from sdrag.ingest.parse import W, parse_docx

    d = NewDocument()
    d.add_paragraph("before")
    p = d.add_paragraph("inside a control")
    sdt = etree.SubElement(d.element.body, f"{W}sdt")
    etree.SubElement(sdt, f"{W}sdtContent").append(copy.deepcopy(p._p))
    d.element.body.remove(p._p)
    q = d.add_paragraph("kept ")
    ins = etree.SubElement(q._p, f"{W}ins")
    ins.append(copy.deepcopy(q.runs[0]._r))
    ins[0].find(f"{W}t").text = "inserted"
    path = tmp_path / "t.docx"
    d.save(path)
    texts = [b.text for b in parse_docx(path).blocks]
    assert "inside a control" in texts and "kept inserted" in texts


def test_sniff_format_explains_files_it_cannot_read(tmp_path):
    import zipfile

    import pytest

    from sdrag.ingest.parse import UnreadableFile, sniff_format

    old = tmp_path / "old.hwpx"
    old.write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 100)
    with pytest.raises(UnreadableFile, match="HWP"):
        sniff_format(old)
    broken = tmp_path / "broken.docx"
    broken.write_bytes(b"PK\x03\x04 not really a zip")
    with pytest.raises(UnreadableFile, match="손상"):
        sniff_format(broken)
    junk = tmp_path / "junk.pdf"
    junk.write_bytes(b"\n\n%PDF-1.4 ...")
    assert sniff_format(junk) == "pdf"
    epub = tmp_path / "book.hwpx"
    with zipfile.ZipFile(epub, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
    with pytest.raises(UnreadableFile):
        sniff_format(epub)


def test_a_scan_stamped_with_a_little_text_is_ocrd():
    from types import SimpleNamespace

    from sdrag.ingest.parse import _stamped_scan

    page = SimpleNamespace(
        width=600, height=800, images=[{"x0": 0, "x1": 600, "top": 0, "bottom": 780}]
    )
    assert _stamped_scan("Scanned with CamScanner", page)
    assert not _stamped_scan("본문 " * 30, page)  # a real text layer
    assert not _stamped_scan(
        "3", SimpleNamespace(width=600, height=800, images=[])
    )  # a blank-ish page


def test_docx_empty_table_is_dropped_as_in_hwpx(tmp_path):
    d = Document()
    d.add_paragraph("신청서")
    d.add_table(rows=2, cols=3)  # a blank form's grid
    d.save(tmp_path / "form.docx")
    assert [b.kind for b in parse(tmp_path / "form.docx").blocks] == ["text"]


# ---------- review fixes (2026-11-28) ----------


def _docx_with_body_xml(path, xml):
    """A DOCX whose body gets `xml` (WordprocessingML with w:, mc:, wps: prefixes)."""
    from lxml import etree

    d = Document()
    ns = (
        'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
        'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
        'xmlns:v="urn:schemas-microsoft-com:vml"'
    )
    frag = etree.fromstring(f"<w:root {ns}>{xml}</w:root>")
    body = d.element.body
    for el in list(frag):
        body.insert(len(body) - 1, el)  # before w:sectPr
    d.save(path)


def test_docx_cells_read_tracked_insertions_and_content_controls(tmp_path):
    cell = "<w:tc><w:p><w:ins><w:r><w:t>{}</w:t></w:r></w:ins></w:p>{}</w:tc>"
    sdt = "<w:sdt><w:sdtContent><w:p><w:r><w:t>(월 기준)</w:t></w:r></w:p></w:sdtContent></w:sdt>"
    xml = (
        "<w:tbl><w:tr>"
        + cell.format("급여", "")
        + cell.format("2,000,000원", sdt)
        + "</w:tr></w:tbl>"
    )
    _docx_with_body_xml(tmp_path / "c.docx", xml)
    assert parse(tmp_path / "c.docx").blocks[0].rows == [["급여", "2,000,000원\n(월 기준)"]]


def test_docx_text_box_is_read_once_and_kept_apart(tmp_path):
    box = "<w:txbxContent><w:p><w:r><w:t>상자글</w:t></w:r></w:p></w:txbxContent>"
    xml = (
        "<w:p><w:r><w:t>본문</w:t></w:r><w:r><mc:AlternateContent>"
        f"<mc:Choice Requires='wps'><w:drawing><wps:txbx>{box}</wps:txbx></w:drawing></mc:Choice>"
        f"<mc:Fallback><w:pict><v:textbox>{box}</v:textbox></w:pict></mc:Fallback>"
        "</mc:AlternateContent></w:r></w:p>"
    )
    _docx_with_body_xml(tmp_path / "b.docx", xml)
    assert [b.text for b in parse(tmp_path / "b.docx").blocks] == ["본문\n상자글"]


def test_hwpx_text_boxes_and_fixed_width_spaces(tmp_path):
    rect = (
        "<hp:rect><hp:drawText><hp:subList>"
        + p("<hp:t>장소: 대청마루</hp:t>")
        + "</hp:subList></hp:drawText></hp:rect>"
    )
    body = (
        p("<hp:t>업무협약 체결</hp:t>" + rect)
        + p("<hp:t>(전년비,<hp:fwSpace/>만명)</hp:t>")
        + p("<hp:t>끝</hp:t>")
    )
    make_hwpx(tmp_path / "a.hwpx", [body])
    assert [b.text for b in parse(tmp_path / "a.hwpx").blocks] == [
        "업무협약 체결",
        "장소: 대청마루",
        "(전년비, 만명)",
        "끝",
    ]


def test_damaged_hwpx_section_fails_with_a_readable_reason(tmp_path):
    from sdrag.ingest.parse import UnreadableFile

    path = tmp_path / "cut.hwpx"
    make_hwpx(path, ["<hp:p><hp:run><hp:t>잘린"])
    with pytest.raises(UnreadableFile, match="손상"):
        parse(path)


def test_annex_and_addenda_close_when_a_new_part_starts(tmp_path):
    assert headings(
        ["제1조(목적) ...", "부칙 <제1호, 2020. 1. 1.>", "제1조(시행) ...", "[별표 1] 기준",
         "1. 일반기준", "제1조(목적) 둘째 법령", "제2조(정의) ..."]
    ) == [
        "제1조(목적)", "부칙", "부칙 제1조(시행)", "[별표 1]",
        "[별표 1]",  # an annex's numbered items are not headings
        "제1조(목적)", "제2조(정의)",
    ]  # fmt: skip
    d = Document()
    d.add_paragraph("[별표 1] 기준")
    d.add_paragraph("가. 항목")
    d.add_heading("2. 다음 장", 1)
    d.add_paragraph("본문")
    d.save(tmp_path / "g.docx")
    assert [b.heading for b in parse(tmp_path / "g.docx").blocks] == [
        "[별표 1]", "[별표 1]", "2. 다음 장", "2. 다음 장",
    ]  # fmt: skip


def test_running_lines_keep_table_rows_and_never_empty_a_page():
    head = "| 성명 | 금액 |"
    pages = [f"{head}\n| 홍길동{i} | {i}00 |\n| 소계 | {i}00 |" for i in range(1, 6)]
    assert strip_running_lines(pages) == pages  # a scanned table's repeated rows stay
    short = ["확인서\n서명", "확인서\n서명", "확인서\n서명"]
    assert strip_running_lines(short) == short  # every line would go: kept whole


def test_pdf_cell_circled_numbers_start_items():
    assert _pdf_cell("진찰\n① 간담도계") == "진찰 ① 간담도계"


def test_pdf_errors_after_opening_are_readable(tmp_path, monkeypatch):
    import pdfplumber
    import pypdf

    from sdrag.ingest.parse import UnreadableFile

    w = pypdf.PdfWriter()
    w.add_blank_page(100, 100)
    w.write(tmp_path / "a.pdf")

    def boom(*a, **k):
        raise KeyError("/Contents")

    with monkeypatch.context() as m:
        m.setattr(pypdf.PageObject, "extract_text", boom)
        with pytest.raises(UnreadableFile, match="손상"):
            parse(tmp_path / "a.pdf")
    monkeypatch.setattr(pdfplumber, "open", boom)
    with pytest.raises(UnreadableFile, match="손상"):
        parse(tmp_path / "a.pdf")


def test_a_table_continued_on_later_pages_keeps_its_last_page(tmp_path, monkeypatch):
    # rows merged from pp.2-3 into p.1's table were all cited as p.1
    import pypdf

    from sdrag.ingest import parse as parse_mod
    from sdrag.ingest.chunk import chunk_structure

    w = pypdf.PdfWriter()
    for _ in range(3):
        w.add_blank_page(100, 100)
    w.write(tmp_path / "t.pdf")
    head = [["위반행위", "과태료(만원)"]]
    pages = {i: [("table", (head if i == 1 else []) + [[f"{i}-{k}. 법 위반", "100"] for k in range(30)])]
             for i in (1, 2, 3)}  # fmt: skip
    monkeypatch.setattr(parse_mod, "_pdf_page", lambda i, *a: pages[i])
    doc = parse(tmp_path / "t.pdf")
    [table] = doc.blocks
    assert (table.page, len(table.rows)) == (1, 91)
    assert table.row_pages == [1] * 31 + [2] * 30 + [3] * 30
    chunks = chunk_structure(doc, "d", max_tokens=120)
    assert len(chunks) > 3 and chunks[-1].text.endswith("| 3-29. 법 위반 | 100 |")
    # each piece cites the pages of its own rows: first p.1, last p.3, one across 1-2
    pages = [(c.page_start, c.page_end) for c in chunks]
    assert pages[0] == (1, 1) and pages[-1] == (3, 3) and (1, 2) in pages
    assert all(a <= b for a, b in pages) and pages == sorted(pages)


def test_an_article_title_without_its_bracket_does_not_swallow_the_text(tmp_path):
    # "제1조(목적 이 법은 ..." with no ")": the title ran to the next ")" paragraphs away
    path = tmp_path / "a.docx"
    d = Document()
    # one paragraph whose lines are broken inside it (python-docx writes "\n" as a break)
    lines = ["제1조(목적 이 법은 근로조건의 기준을 정한다."]
    for i in range(30):
        lines.append(f"{i + 1}. 근로자는 이 법에 따른 권리를 가진다.")
    lines.append("다만, 다른 법에 특별한 규정이 있으면 그에 따른다(예시).")
    d.add_paragraph("\n".join(lines))
    d.save(path)
    headings = set()
    for b in parse(path).blocks:
        headings.add(b.heading)
    assert max(len(h or "") for h in headings) < 120


def test_a_macro_document_renamed_to_docx_gets_a_clear_message(tmp_path):
    src = tmp_path / "plain.docx"
    Document().save(src)
    macro = tmp_path / "a.docx"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(macro, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item)
            if item.filename == "[Content_Types].xml":
                data = data.replace(
                    b"wordprocessingml.document.main+xml",
                    b"ms-word.document.macroEnabled.main+xml",
                )
            zout.writestr(item, data)
    with pytest.raises(UnreadableFile, match="DOCX 문서가 아닙니다"):
        parse(macro)
