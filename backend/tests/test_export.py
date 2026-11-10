"""Xuất CV đã sửa ra Word: file mở được, đúng thứ tự và kiểu đoạn, chặn đầu vào quá lớn/rỗng."""

import io

from docx import Document
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.export import CvBlock
from app.services.export.cv_docx import build_cv_docx

BLOCKS = [
    {"type": "name", "text": "Hoàng Minh Tuấn"},
    {"type": "contact", "text": "Email: tuan@example.com | Hà Nội"},
    {"type": "heading", "text": "Kinh nghiệm làm việc"},
    {"type": "item", "text": "PayFast — Backend Developer (03/2022 – nay)"},
    {"type": "bullet", "text": "Xây dựng API thanh toán bằng FastAPI, xử lý [số] giao dịch mỗi ngày."},
    {"type": "gap", "text": ""},
    {"type": "heading", "text": "Kỹ năng"},
    {"type": "text", "text": "Python, FastAPI, PostgreSQL\x0b"},
]


def _paragraphs(data: bytes):
    return [p for p in Document(io.BytesIO(data)).paragraphs if p.text]


def test_build_docx_keeps_order_and_styles():
    data = build_cv_docx([CvBlock(**b) for b in BLOCKS], "CV - Tuấn")
    paras = _paragraphs(data)
    assert [p.text for p in paras] == [
        "Hoàng Minh Tuấn", "Email: tuan@example.com | Hà Nội", "KINH NGHIỆM LÀM VIỆC",
        "PayFast — Backend Developer (03/2022 – nay)",
        "Xây dựng API thanh toán bằng FastAPI, xử lý [số] giao dịch mỗi ngày.", "KỸ NĂNG",
        "Python, FastAPI, PostgreSQL",  # ký tự điều khiển bị bỏ để Word không báo file hỏng
    ]
    assert paras[0].runs[0].bold and paras[2].runs[0].bold
    assert paras[4].style.name == "List Bullet"
    assert Document(io.BytesIO(data)).core_properties.title == "CV - Tuấn"


def test_export_route_returns_docx():
    c = TestClient(app)
    r = c.post("/api/export/cv-docx", json={"blocks": BLOCKS, "title": "CV - Tuấn"})
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument.wordprocessingml")
    assert "attachment" in r.headers["content-disposition"]
    assert _paragraphs(r.content)[0].text == "Hoàng Minh Tuấn"


def test_export_rejects_empty_or_huge():
    c = TestClient(app)
    assert c.post("/api/export/cv-docx", json={"blocks": [], "title": ""}).status_code == 422
    assert c.post("/api/export/cv-docx", json={"blocks": [{"type": "gap", "text": "  "}]}).status_code == 422
    assert c.post("/api/export/cv-docx", json={"blocks": [{"type": "script", "text": "x"}]}).status_code == 422
    huge = [{"type": "text", "text": "a" * 3000}] * 25
    assert c.post("/api/export/cv-docx", json={"blocks": huge}).status_code == 422
