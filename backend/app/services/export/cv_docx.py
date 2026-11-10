"""Dựng file Word (.docx) cho CV đã sửa (mục 3). Chỉ chạy trong bộ nhớ, không ghi file hay lưu nội dung.

Đầu vào là các khối do frontend tách sẵn (frontend/src/lib/cvDocument.ts — cùng cách tách với bản xem trước và
bản in PDF), nên file Word và PDF có cùng bố cục: một cột, dễ cho hệ thống lọc hồ sơ (ATS) đọc.
"""

import io
import re

from docx import Document
from docx.enum.text import WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from app.schemas.export import CvBlock

FONT = "Arial"  # có sẵn trên Windows/macOS/Office online, hiển thị đủ dấu tiếng Việt
NAVY = RGBColor(0x0B, 0x2A, 0x4A)
BRAND = RGBColor(0x0E, 0x5A, 0x8A)
GRAY = RGBColor(0x47, 0x55, 0x69)

# Ký tự điều khiển không hợp lệ trong XML (Word báo file hỏng nếu còn)
_XML_INVALID = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f￾￿]")


def _clean(text: str) -> str:
    return _XML_INVALID.sub("", text).strip()


def _set_font(run, size: float, *, bold: bool = False, color: RGBColor | None = None) -> None:
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color
    # Word dùng font riêng cho chữ Đông Á/phức hợp nếu không đặt → có máy hiện sai font
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)


def _bottom_border(paragraph) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "0E5A8A")):
        bottom.set(qn(k), v)
    borders.append(bottom)
    ppr.append(borders)


def _spacing(paragraph, before: float = 0, after: float = 0) -> None:
    pf = paragraph.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.15


def build_cv_docx(blocks: list[CvBlock], title: str = "") -> bytes:
    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)  # A4
    sec.top_margin = sec.bottom_margin = Cm(1.6)
    sec.left_margin = sec.right_margin = Cm(1.8)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(10.5)
    doc.core_properties.title = _clean(title)[:200]
    doc.core_properties.author = ""
    doc.core_properties.comments = "Tạo bởi CVMatch"

    gap_before = 0.0
    for b in blocks:
        text = _clean(b.text)
        if b.type == "gap":
            gap_before = 6.0
            continue
        if not text:
            continue
        if b.type == "bullet":
            p = doc.add_paragraph(style="List Bullet")
            _spacing(p, before=gap_before, after=1)
            _set_font(p.add_run(text), 10.5)
        elif b.type == "name":
            p = doc.add_paragraph()
            _spacing(p, after=2)
            _set_font(p.add_run(text), 18, bold=True, color=NAVY)
        elif b.type == "contact":
            p = doc.add_paragraph()
            _spacing(p, before=gap_before, after=0)
            _set_font(p.add_run(text), 9.5, color=GRAY)
        elif b.type == "heading":
            p = doc.add_paragraph()
            _spacing(p, before=12, after=4)
            p.paragraph_format.keep_with_next = True
            _bottom_border(p)
            _set_font(p.add_run(text.upper()), 11, bold=True, color=BRAND)
        elif b.type == "item":
            p = doc.add_paragraph()
            _spacing(p, before=max(gap_before, 3), after=1)
            p.paragraph_format.keep_with_next = True
            _set_font(p.add_run(text), 10.5, bold=True)
        else:
            p = doc.add_paragraph()
            _spacing(p, before=gap_before, after=2)
            _set_font(p.add_run(text), 10.5)
        gap_before = 0.0

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
