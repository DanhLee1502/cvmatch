"""Test mục 7 (xếp hạng nhiều CV) với LLM giả — không gọi API thật."""

import asyncio
import io
import json
import re

import docx
import pymupdf as fitz
import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from app.api.routes import rank
from app.schemas.analysis import AssessmentOutput, RequirementJudgement
from app.schemas.jd import StructuredJD
from app.schemas.ranking import CandidateInput, FailedCandidate, RankedCandidate, RankingReport
from app.services.llm import client as llm
from app.services.llm.client import LLMError
from app.services.parsing.errors import ExtractionError
from app.services.ranking import RankingInputError, rank_candidates, redact_pii, render_ranking_markdown

JD_TEXT = "Tuyển Backend Developer Python. Yêu cầu Python, PostgreSQL, Docker. Ưu tiên Kubernetes."

JD = StructuredJD(
    title="Backend Developer (Python)",
    level="mid",
    domain="Fintech",
    min_years_experience=2,
    required_skills=["Python", "PostgreSQL", "Docker"],
    nice_to_have_skills=["Kubernetes"],
    responsibilities=["API"],
    education_requirements=["Đại học"],
    keywords=["Python", "PostgreSQL", "Docker", "Kubernetes"],
)

CV_STRONG = """Trần Thị Bình — Backend Developer
Email: binh.tran@example.com | Điện thoại: 0912 345 678
Ngày sinh: 12/03/1995 | Giới tính: Nữ
Tình trạng hôn nhân: Đã kết hôn
Quê quán: Nghệ An
KINH NGHIỆM
- Xây dựng API thanh toán bằng Python phục vụ 1 triệu người dùng
- Tối ưu PostgreSQL, giảm 40% thời gian phản hồi
- Đóng gói dịch vụ bằng Docker và triển khai lên Kubernetes
HỌC VẤN
Đại học Bách khoa Hà Nội"""

CV_MEDIUM = """Lê Văn Cường
Phone: +84 987 654 321
- Phát triển API bằng Python trong 2 năm
- Làm việc với PostgreSQL
Đại học Quốc gia"""

CV_WEAK = """Phạm Minh Dũng
- Thiết kế giao diện web bằng ReactJS
- 3 năm kinh nghiệm frontend"""

CV_BROKEN = "LLM_FAIL — CV này làm LLM giả báo lỗi.\n- Python, Docker"


def _cv_part(user: str) -> str:
    return re.search(r"<cv>\n(.*)\n</cv>", user, re.S).group(1)


@pytest.fixture
def fake_llm(monkeypatch):
    """LLM giả: JD → JD cố định; đánh giá → 'met' nếu yêu cầu xuất hiện trong CV (trích nguyên dòng làm bằng chứng)."""
    state = {"schemas": [], "cv_texts": [], "active": 0, "max_active": 0}

    async def fake_complete_json(*, system, user, schema, **kwargs):
        state["schemas"].append(schema)
        if schema is StructuredJD:
            assert "<jd>" in user
            return JD.model_copy(deep=True)
        assert schema is AssessmentOutput
        cv = _cv_part(user)
        state["cv_texts"].append(cv)
        state["active"] += 1
        state["max_active"] = max(state["max_active"], state["active"])
        try:
            await asyncio.sleep(0.01)
            if "LLM_FAIL" in cv:
                raise LLMError("Dịch vụ AI gặp lỗi, vui lòng thử lại.", 502)
            reqs = json.loads(re.search(r"<requirements>\n(.*?)\n</requirements>", user, re.S).group(1))
            judgements = []
            for req in reqs:
                line = next((ln for ln in cv.split("\n") if req["requirement"].lower() in ln.lower()), None)
                judgements.append(RequirementJudgement(
                    id=req["id"], status="met" if line else "missing",
                    evidence=[line.lstrip("- ")] if line else [], note="",
                ))
            return AssessmentOutput(judgements=judgements, relevant_years=2, cv_level="mid",
                                    summary=f"Nhận xét cho CV dài {len(cv)} ký tự.")
        finally:
            state["active"] -= 1

    monkeypatch.setattr(llm, "complete_json", fake_complete_json)
    return state


def run(coro):
    return asyncio.run(coro)


# ---------- privacy ----------

def test_redact_pii_removes_contacts_and_sensitive_fields():
    text = redact_pii(CV_STRONG + "\nDate of birth: 1995-03-12\nGender: Female\nMarital status: Single\nAge: 29")
    for leaked in ("binh.tran@example.com", "0912 345 678", "12/03/1995", "Nữ", "Đã kết hôn", "Nghệ An",
                   "1995-03-12", "Female", "Single", "29", "Ngày sinh", "Giới tính", "Quê quán"):
        assert leaked not in text, leaked
    # Nội dung chuyên môn, năm, số liệu giữ nguyên
    assert "Tối ưu PostgreSQL, giảm 40% thời gian phản hồi" in text
    assert "phục vụ 1 triệu người dùng" in text
    assert "Điện thoại: [SĐT đã ẩn]" in text


def test_redact_pii_keeps_dates_and_other_fields_on_same_line():
    assert redact_pii("Công ty ABC (2019 - 2022): Backend") == "Công ty ABC (2019 - 2022): Backend"
    assert redact_pii("Giới tính: Nam Kỹ năng: Python, Docker") == "[đã ẩn] Kỹ năng: Python, Docker"
    assert redact_pii("Phone: +84 (28) 3822 1234") == "Phone: [SĐT đã ẩn]"
    # Không có dấu ':' → không phải trường thông tin cá nhân
    assert redact_pii("Quản lý độ tuổi khách hàng mục tiêu") == "Quản lý độ tuổi khách hàng mục tiêu"


def test_redact_names():
    out = redact_pii(CV_STRONG + "\nNgười tham chiếu: chị Trần Thị Bình đã làm việc cùng")
    assert "Trần Thị Bình" not in out and out.startswith("[tên đã ẩn] — Backend Developer")
    assert redact_pii("Họ và tên: Nguyen Van An\nPython").startswith("Họ và tên: [tên đã ẩn]")
    assert redact_pii("John Smith\nSoftware engineer").startswith("[tên đã ẩn]")
    assert redact_pii("NGUYỄN VĂN AN | Data Analyst").startswith("[tên đã ẩn]")
    # Dòng đầu là chức danh/tiêu đề → giữ nguyên
    for header in ("Backend Developer", "CURRICULUM VITAE", "Senior Software Engineer", "KINH NGHIỆM"):
        assert redact_pii(f"{header}\n- Python") == f"{header}\n- Python"
    # Tên công ty/kỹ năng trong thân CV không bị ảnh hưởng
    assert "Python" in redact_pii("Lê Văn Cường\n- Lập trình Python")


# ---------- ranking service ----------

def test_rank_structures_jd_once_orders_and_redacts(fake_llm):
    candidates = [
        CandidateInput(label="weak.pdf", cv_text=CV_WEAK),
        CandidateInput(label="strong.pdf", cv_text=CV_STRONG),
        CandidateInput(label="medium.docx", cv_text=CV_MEDIUM),
    ]
    report = run(rank_candidates(JD_TEXT, candidates))

    assert fake_llm["schemas"].count(StructuredJD) == 1
    assert fake_llm["schemas"].count(AssessmentOutput) == 3
    assert report.job_title == "Backend Developer (Python)"
    assert report.total == 3 and report.failed == []
    assert [c.label for c in report.ranked] == ["strong.pdf", "medium.docx", "weak.pdf"]
    assert [c.rank for c in report.ranked] == [1, 2, 3]
    scores = [c.overall_score for c in report.ranked]
    assert scores == sorted(scores, reverse=True) and scores[0] > scores[1] > scores[2]

    strong, medium, weak = report.ranked
    assert strong.required_coverage == "3/3" and strong.missing_required == []
    assert strong.strengths[:3] == ["Python", "PostgreSQL", "Docker"] and len(strong.strengths) <= 5
    assert medium.required_coverage == "2/3" and medium.missing_required == ["Docker"]
    assert weak.required_coverage == "0/3"
    assert strong.verdict and strong.summary

    # LLM không bao giờ thấy thông tin cá nhân
    seen = "\n".join(fake_llm["cv_texts"])
    for leaked in ("binh.tran@example.com", "0912 345 678", "987 654 321", "12/03/1995", "Nghệ An", "Đã kết hôn"):
        assert leaked not in seen, leaked
    assert "Tối ưu PostgreSQL" in seen


def test_ties_keep_input_order(fake_llm):
    candidates = [CandidateInput(label=f"Ứng viên {i}", cv_text=CV_MEDIUM) for i in range(1, 5)]
    report = run(rank_candidates(JD_TEXT, candidates))
    assert [c.label for c in report.ranked] == ["Ứng viên 1", "Ứng viên 2", "Ứng viên 3", "Ứng viên 4"]


def test_partial_failure_does_not_fail_batch(fake_llm):
    candidates = [
        CandidateInput(label="broken", cv_text=CV_BROKEN),
        CandidateInput(label="empty", cv_text="   \n  "),
        CandidateInput(label="strong", cv_text=CV_STRONG),
    ]
    report = run(rank_candidates(JD_TEXT, candidates, prefailed=[FailedCandidate(label="scan.png", error="x")]))
    assert [c.label for c in report.ranked] == ["strong"]
    assert [f.label for f in report.failed] == ["scan.png", "broken", "empty"]
    assert "AI" in report.failed[1].error and "trống" in report.failed[2].error
    assert report.total == 4


def test_concurrency_limited_to_three(fake_llm):
    candidates = [CandidateInput(label=f"cv{i}", cv_text=CV_STRONG) for i in range(10)]
    report = run(rank_candidates(JD_TEXT, candidates))
    assert len(report.ranked) == 10
    assert 1 < fake_llm["max_active"] <= 3


def test_limits(fake_llm):
    with pytest.raises(RankingInputError):
        run(rank_candidates(JD_TEXT, []))
    with pytest.raises(RankingInputError):
        run(rank_candidates(JD_TEXT, [CandidateInput(label=str(i), cv_text=CV_WEAK) for i in range(31)]))
    assert fake_llm["schemas"] == []  # từ chối trước khi gọi LLM
    report = run(rank_candidates(JD_TEXT, [CandidateInput(label=str(i), cv_text=CV_WEAK) for i in range(30)]))
    assert len(report.ranked) == 30


def test_rejects_non_jd(monkeypatch):
    async def empty_jd(**kwargs):
        return StructuredJD(title="", level="unknown", domain="", min_years_experience=None, required_skills=[],
                            nice_to_have_skills=[], responsibilities=[], education_requirements=[], keywords=[])

    monkeypatch.setattr(llm, "complete_json", empty_jd)
    with pytest.raises(LLMError) as e:
        run(rank_candidates("hello", [CandidateInput(label="a", cv_text=CV_STRONG)]))
    assert e.value.status_code == 422 and "JD" in e.value.message


# ---------- markdown ----------

def test_markdown_report():
    report = RankingReport(
        job_title="Backend Developer",
        total=3,
        ranked=[
            RankedCandidate(rank=1, label="a|b.pdf", overall_score=82.5, verdict="Rất phù hợp", required_coverage="3/3",
                            strengths=["Python", "Docker"], summary="Ứng viên mạnh."),
            RankedCandidate(rank=2, label="c.pdf", overall_score=40, verdict="Chưa phù hợp", required_coverage="1/3",
                            missing_required=["Docker", "PostgreSQL (một phần)"]),
        ],
        failed=[FailedCandidate(label="scan.png", error="Không đọc được file.")],
    )
    md = render_ranking_markdown(report)
    assert md.startswith("# Báo cáo xếp hạng ứng viên — Backend Developer")
    assert "hỗ trợ ra quyết định" in md and "người tuyển dụng xem xét lại" in md
    assert "| Hạng | Ứng viên | Điểm | Mức độ | Kỹ năng bắt buộc |" in md
    assert "| 1 | a\\|b.pdf | 82.5 | Rất phù hợp | 3/3 |" in md
    assert "| 2 | c.pdf | 40 | Chưa phù hợp | 1/3 |" in md
    assert "### 1. a\\|b.pdf — 82.5 điểm (Rất phù hợp)" in md   # ký tự Markdown đặc biệt được thoát
    assert "Docker, PostgreSQL (một phần)" in md
    assert "## CV không xử lý được" in md and "- **scan.png**: Không đọc được file." in md
    assert md.index("Bảng xếp hạng") < md.index("Chi tiết") < md.index("không xử lý được")


# ---------- HTTP ----------

@pytest.fixture
def client():
    app = FastAPI()

    @app.exception_handler(LLMError)
    async def _llm(_: Request, exc: LLMError):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    @app.exception_handler(ExtractionError)
    async def _ext(_: Request, exc: ExtractionError):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    app.include_router(rank.router, prefix="/api/rank")
    return TestClient(app)


def make_docx(text: str) -> bytes:
    d = docx.Document()
    for line in text.split("\n"):
        d.add_paragraph(line)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    y = 60
    for line in text.split("\n"):
        page.insert_text((40, y), line, fontsize=10)  # font mặc định (ASCII)
        y += 16
    return doc.tobytes()


PDF_CV = """Backend Developer
- Built payment API services with Python for one million users
- Tuned PostgreSQL queries and reduced latency by 40 percent
- Packaged services with Docker
Contact: someone@example.com"""


def test_rank_endpoint_json(client, fake_llm):
    r = client.post("/api/rank", json={"jd_text": JD_TEXT, "candidates": [
        {"label": "Ứng viên 1", "cv_text": CV_WEAK},
        {"label": "Ứng viên 2", "cv_text": CV_STRONG},
    ]})
    assert r.status_code == 200, r.text
    data = r.json()
    assert [c["label"] for c in data["ranked"]] == ["Ứng viên 2", "Ứng viên 1"]
    assert data["ranked"][0]["required_coverage"] == "3/3"
    assert data["total"] == 2 and data["failed"] == []


def test_rank_endpoint_validates_limits(client, fake_llm):
    assert client.post("/api/rank", json={"jd_text": JD_TEXT, "candidates": []}).status_code == 422
    many = [{"label": str(i), "cv_text": CV_WEAK} for i in range(31)]
    assert client.post("/api/rank", json={"jd_text": JD_TEXT, "candidates": many}).status_code == 422
    assert fake_llm["schemas"] == []


def test_rank_endpoint_files(client, fake_llm):
    files = [
        ("files", ("weak.docx", make_docx(CV_WEAK), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
        ("files", ("bad.txt", b"not a cv at all", "text/plain")),
        ("files", ("strong.docx", make_docx(CV_STRONG), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
        ("files", ("english.pdf", make_pdf(PDF_CV), "application/pdf")),
    ]
    r = client.post("/api/rank/files", data={"jd_text": JD_TEXT}, files=files)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["total"] == 4
    assert [c["label"] for c in data["ranked"]] == ["strong.docx", "english.pdf", "weak.docx"]
    assert [f["label"] for f in data["failed"]] == ["bad.txt"]
    assert fake_llm["schemas"].count(StructuredJD) == 1
    seen = "\n".join(fake_llm["cv_texts"])
    assert "someone@example.com" not in seen and "binh.tran@example.com" not in seen


def test_rank_endpoint_files_all_unreadable(client, fake_llm):
    r = client.post("/api/rank/files", data={"jd_text": JD_TEXT},
                    files=[("files", ("a.txt", b"xx", "text/plain")), ("files", ("b.txt", b"", "text/plain"))])
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["ranked"] == [] and len(data["failed"]) == 2
    assert fake_llm["schemas"] == []


def test_rank_endpoint_files_limit(client, fake_llm):
    files = [("files", (f"{i}.docx", b"x", "application/octet-stream")) for i in range(31)]
    r = client.post("/api/rank/files", data={"jd_text": JD_TEXT}, files=files)
    assert r.status_code == 422
    assert "30" in r.json()["detail"]


def test_report_endpoint(client):
    report = RankingReport(job_title="QA", total=1, ranked=[RankedCandidate(
        rank=1, label="x.pdf", overall_score=70, verdict="Khá phù hợp", required_coverage="2/3")])
    r = client.post("/api/rank/report", json=report.model_dump())
    assert r.status_code == 200, r.text
    md = r.json()["markdown"]
    assert "| Hạng | Ứng viên | Điểm | Mức độ | Kỹ năng bắt buộc |" in md and "| 1 | x.pdf | 70 | Khá phù hợp | 2/3 |" in md


def test_markdown_report_cannot_inject_links_or_images():
    from app.services.ranking.report import render_ranking_markdown
    report = RankingReport(job_title="Dev", total=1, ranked=[RankedCandidate(
        rank=1, label="![x](https://evil.example/t.png)", overall_score=50, verdict="Ok", required_coverage="1/2",
        summary="Xem [mẫu CV](https://evil.example/?d=cv)\n# Tiêu đề giả", strengths=["<img src=x>"],
        missing_required=[])])
    md = render_ranking_markdown(report)
    assert r"\!\[x\]" in md and r"\[mẫu CV\]" in md and r"\<img" in md   # ký tự tạo link/ảnh/HTML bị thoát
    assert "](https://evil" not in md.replace(r"\]", "x")                  # không còn cú pháp link hợp lệ
    assert "\n# Tiêu đề giả" not in md                                     # xuống dòng bị gộp → không tạo tiêu đề giả
