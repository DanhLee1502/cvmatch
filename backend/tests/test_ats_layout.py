"""2.7 Kiểm tra bố cục ATS — tạo file PDF/DOCX thật với từng kiểu bố cục và kiểm tra phát hiện đúng."""

import asyncio
import io

import docx
import pymupdf as fitz
import pytest
from docx.oxml.ns import qn
from docx.shared import Inches
from fastapi.testclient import TestClient

from app.main import app
from app.services.parsing import ats_layout
from app.services.parsing.extractor import extract_cv_file

LINE = "Built payment APIs with Python and FastAPI serving one million users daily"


def pdf_bytes(build) -> bytes:
    doc = fitz.open()
    build(doc)
    data = doc.tobytes()
    doc.close()
    return data


def one_column(page: fitz.Page, n: int = 30) -> None:
    for i in range(n):
        page.insert_text((50, 60 + i * 22), f"{LINE} {i}", fontsize=10)


def codes(result) -> set[str]:
    return {i.code for i in result.ats_issues}


def extract(data: bytes, name: str):
    return asyncio.run(extract_cv_file(data, name))


# ---------- PDF ----------

def test_single_column_pdf_has_no_layout_issues():
    def build(doc):
        page = doc.new_page()
        one_column(page)
        for i in range(10):  # ngày tháng căn phải trên cùng dòng — không phải cột thứ hai
            page.insert_text((480, 60 + i * 44), "2020 - 2022", fontsize=10)
    assert codes(extract(pdf_bytes(build), "Nguyen_Van_An_CV.pdf")) == set()


def test_two_column_pdf_detected():
    def build(doc):
        page = doc.new_page()
        for i in range(30):
            page.insert_text((40, 60 + i * 22), f"Skill block left side text {i}", fontsize=10)
            page.insert_text((320, 60 + i * 22), f"Experience on the right side column {i}", fontsize=10)
    r = extract(pdf_bytes(build), "Nguyen_Van_An_CV.pdf")
    assert "multi_column" in codes(r)
    issue = next(i for i in r.ats_issues if i.code == "multi_column")
    assert issue.severity == "high" and "trang 1" in issue.message and issue.tip


def test_table_pdf_detected():
    def build(doc):
        page = doc.new_page()
        one_column(page, 10)
        x0, y0, w, h = 50, 400, 160, 24
        for r in range(4):
            for c in range(3):
                rect = fitz.Rect(x0 + c * w, y0 + r * h, x0 + (c + 1) * w, y0 + (r + 1) * h)
                page.draw_rect(rect, color=(0, 0, 0), width=0.8)
                page.insert_text((rect.x0 + 4, rect.y0 + 16), f"Cell {r}-{c}", fontsize=9)
    assert "tables" in codes(extract(pdf_bytes(build), "Nguyen_Van_An_CV.pdf"))


def test_image_and_long_pdf_detected():
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 60, 60), 0)
    pix.clear_with(200)
    png = pix.tobytes("png")

    def build(doc):
        for p in range(3):
            page = doc.new_page()
            one_column(page)
            if p == 0:
                page.insert_image(fitz.Rect(450, 40, 550, 140), stream=png)
    r = extract(pdf_bytes(build), "Nguyen_Van_An_CV.pdf")
    assert {"images", "too_long"} <= codes(r)
    assert next(i for i in r.ats_issues if i.code == "too_long").severity == "low"


# ---------- DOCX ----------

def docx_bytes(build) -> bytes:
    d = docx.Document()
    build(d)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def body(d) -> None:
    d.add_heading("Kinh nghiệm", level=2)
    for i in range(8):
        d.add_paragraph(f"{LINE} {i}")


def test_plain_docx_has_no_issues():
    assert codes(extract(docx_bytes(body), "Nguyen_Van_An_CV.docx")) == set()


def test_docx_table_image_columns_and_header_contact():
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 40), 0)
    pix.clear_with(120)
    png = io.BytesIO(pix.tobytes("png"))

    def build(d):
        body(d)
        t = d.add_table(rows=2, cols=2)
        t.cell(0, 0).text = "Python"
        d.add_picture(png, width=Inches(0.5))
        d.sections[0].header.paragraphs[0].text = "an.nguyen@example.com | 0912 345 678"
        cols = d.sections[0]._sectPr.find(qn("w:cols"))
        if cols is None:
            cols = d.sections[0]._sectPr.makeelement(qn("w:cols"), {})
            d.sections[0]._sectPr.append(cols)
        cols.set(qn("w:num"), "2")

    r = extract(docx_bytes(build), "Nguyen_Van_An_CV.docx")
    assert {"tables", "images", "header_footer_contact", "multi_column"} <= codes(r)
    assert next(i for i in r.ats_issues if i.code == "header_footer_contact").severity == "high"


# ---------- Ảnh / scan ----------

def test_image_cv_is_flagged_as_scanned(monkeypatch):
    from app.services.parsing import extractor

    async def fake_ocr(content, media_type):
        return "NGUYEN VAN AN\n" + LINE * 3

    monkeypatch.setattr(extractor, "ocr_document", fake_ocr)
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 100
    r = extract(png, "cv.png")
    assert codes(r) == {"scanned"} and r.ats_issues[0].severity == "high"


# ---------- Theo nội dung chữ ----------

@pytest.mark.parametrize(("text", "expected"), [
    ("Email: an@example.com | 0912 345 678\nKINH NGHIỆM\n- x\nHỌC VẤN\n- y\nKỸ NĂNG\n- z", []),
    ("an@example.com | +84 912 345 678\nWork Experience\n- x\nEducation\n- y\nSkills\n- z", []),
    ("Kinh nghiệm\n- x\nHọc vấn\n- y\nKỹ năng\n- z", ["email", "số điện thoại"]),
    ("an@example.com 0912345678\nTôi có kinh nghiệm 3 năm làm Python và học vấn tốt, kỹ năng giao tiếp ổn định lâu dài",
     ["Kinh nghiệm, Học vấn, Kỹ năng"]),
])
def test_text_warnings(text, expected):
    warnings = ats_layout.text_warnings(text)
    assert len(warnings) == len(expected)
    for w, e in zip(warnings, expected):
        assert e in w


def test_extract_endpoint_returns_ats_issues():
    def build(doc):
        page = doc.new_page()
        for i in range(30):
            page.insert_text((40, 60 + i * 22), f"Skill block left side text {i}", fontsize=10)
            page.insert_text((320, 60 + i * 22), f"Experience on the right side column {i}", fontsize=10)
    r = TestClient(app).post("/api/extract/cv/file", files={"file": ("Nguyen_Van_An_CV.pdf", pdf_bytes(build), "application/pdf")})
    assert r.status_code == 200, r.text
    assert r.json()["ats_issues"][0]["code"] == "multi_column"


def test_generic_file_name_is_flagged_for_pdf_and_docx_only():
    def build(doc):
        page = doc.new_page()
        for i in range(12):
            page.insert_text((50, 60 + i * 22), f"Dòng nội dung CV số {i} đủ dài để đọc được", fontsize=10)
    assert codes(extract(pdf_bytes(build), "CV_final (1).pdf")) == {"file_name"}
    assert codes(extract(pdf_bytes(build), "Nguyen_Van_An_CV.pdf")) == set()
