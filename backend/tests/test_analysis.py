"""Test mục 2 với LLM giả — kiểm tra xác minh bằng chứng, tính điểm và API."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.analysis import AssessmentOutput, RequirementJudgement, RequirementResult
from app.schemas.jd import StructuredJD
from app.services.llm import client as llm
from app.services.matching import rubric_scorer
from app.services.matching.evidence import normalize_for_match, verify_quotes
from app.services.matching.keywords import keyword_coverage
from app.services.matching.presentation import score_presentation

client = TestClient(app)

CV = """NGUYỄN VĂN AN — Backend Developer
KINH NGHIỆM
Công ty ABC (2022 – nay): Backend Developer
- Xây dựng API thanh toán bằng Python/FastAPI phục vụ 1 triệu người dùng
- Tối ưu truy vấn PostgreSQL, giảm 40% thời gian phản hồi
- Đóng gói dịch vụ bằng Docker
KỸ NĂNG
Python, FastAPI, PostgreSQL, Docker, Redis, Git, ReactJS
HỌC VẤN
Đại học Bách khoa Hà Nội — Kỹ thuật phần mềm"""

JD = StructuredJD(
    title="Backend Developer (Python)",
    level="mid",
    domain="Fintech",
    min_years_experience=2,
    required_skills=["Python", "PostgreSQL", "Docker"],
    nice_to_have_skills=["Kubernetes", "AWS"],
    responsibilities=["Thiết kế và phát triển API"],
    education_requirements=["Tốt nghiệp Đại học CNTT"],
    keywords=["Python", "FastAPI", "PostgreSQL", "Kubernetes", "React"],
)

ASSESSMENT = AssessmentOutput(
    judgements=[
        RequirementJudgement(id=0, status="met", evidence=["Xây dựng API thanh toán bằng Python/FastAPI"], note="Có"),
        RequirementJudgement(id=1, status="met", evidence=["Tối ưu truy vấn PostgreSQL, giảm 40% thời gian phản hồi"], note="Có"),
        # Bằng chứng bịa — phải bị hạ từ met xuống partial
        RequirementJudgement(id=2, status="met", evidence=["Quản lý 50 Docker container trên production"], note="Có"),
        RequirementJudgement(id=3, status="missing", evidence=[], note="Chưa có Kubernetes"),
        # id=4 (AWS) bị LLM bỏ sót → missing
        RequirementJudgement(id=5, status="met", evidence=["- Xây dựng API thanh toán"], note="Có"),
        RequirementJudgement(id=6, status="met", evidence=["Đại học Bách khoa Hà Nội — Kỹ thuật phần mềm"], note="Có"),
    ],
    relevant_years=3,
    cv_level="mid",
    summary="Bạn khá phù hợp với vị trí.",
)


@pytest.fixture
def fake_llm(monkeypatch):
    calls = []

    async def fake_complete_json(*, system, user, schema, **kwargs):
        calls.append(schema)
        assert "<cv>" in user or "<jd>" in user  # dữ liệu luôn được bọc thẻ
        return {StructuredJD: JD, AssessmentOutput: ASSESSMENT}[schema].model_copy(deep=True)

    monkeypatch.setattr(llm, "complete_json", fake_complete_json)
    return calls


def test_verify_quotes_exact_fuzzy_and_fake():
    cv_norm = normalize_for_match(CV)
    assert verify_quotes(["Tối ưu truy vấn PostgreSQL"], cv_norm) == ["Tối ưu truy vấn PostgreSQL"]
    assert verify_quotes(["Tối ưu truy vấn PostgreSQL giảm 40% thời gian phản hồi"], cv_norm)  # thiếu dấu phẩy
    assert verify_quotes(["Quản lý đội 10 người"], cv_norm) == []


def test_keyword_coverage_uses_aliases_and_word_boundaries():
    cov = keyword_coverage(["Python", "React", "Java", "Kubernetes"], CV)
    assert cov.found == ["Python", "React"]  # ReactJS trong CV khớp React
    assert cov.missing == ["Java", "Kubernetes"]  # "Java" không khớp nhầm


def test_presentation_counts_quantified_bullets():
    item = score_presentation(CV)
    assert "2/3 gạch đầu dòng có số liệu cụ thể" in item.details


def test_weights_renormalized_when_category_missing():
    reqs = [RequirementResult(requirement="Python", category="required_skill", status="met")]
    from app.schemas.analysis import ExperienceFit, KeywordCoverage, ScoreItem
    b = rubric_scorer.build_breakdown(reqs, ExperienceFit(), KeywordCoverage(), ScoreItem(score=100))
    assert b.nice_to_have.score is None and b.nice_to_have.weight == 0
    assert abs(b.required_skills.weight + b.presentation.weight - 1) < 0.01
    assert rubric_scorer.overall(b) == 100


def test_level_fit():
    assert rubric_scorer.level_fit("senior", "junior") == "under"
    assert rubric_scorer.level_fit("mid", "mid") == "match"
    assert rubric_scorer.level_fit("unknown", "mid") == "unknown"


def test_analyze_endpoint(fake_llm):
    r = client.post("/api/analyze", json={"cv_text": CV, "jd_text": "Tuyển Backend Python..."})
    assert r.status_code == 200, r.text
    data = r.json()
    status = {req["requirement"]: req["status"] for req in data["requirements"]}

    assert status["Python"] == "met"
    assert status["Docker"] == "partial"  # bằng chứng bịa bị hạ bậc
    assert status["AWS"] == "missing"  # LLM bỏ sót
    assert data["missing_skills"]["nice_to_have"] == ["Kubernetes", "AWS"]
    assert data["experience_fit"]["level_fit"] == "match"
    assert data["keywords"]["missing"] == ["Kubernetes"]
    assert 0 < data["overall_score"] <= 100
    assert data["verdict"]
    weights = sum(v["weight"] for v in data["breakdown"].values())
    assert abs(weights - 1) < 0.01
    assert fake_llm == [StructuredJD, AssessmentOutput]


def test_analyze_rejects_non_jd(monkeypatch):
    async def empty_jd(**kwargs):
        return StructuredJD(title="", level="unknown", domain="", min_years_experience=None, required_skills=[],
                            nice_to_have_skills=[], responsibilities=[], education_requirements=[], keywords=[])

    monkeypatch.setattr(llm, "complete_json", empty_jd)
    r = client.post("/api/analyze", json={"cv_text": CV, "jd_text": "hello"})
    assert r.status_code == 422
    assert "JD" in r.json()["detail"]


@pytest.fixture
def no_credentials(monkeypatch):
    """Dùng SDK thật nhưng không có credential nào — SDK báo lỗi trước khi gửi request."""
    from app.core.config import settings

    for var in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(settings, "anthropic_api_key", "")
    monkeypatch.setattr(llm, "_client", None)
    yield
    llm._client = None


def test_analyze_without_api_key_gives_clear_error(no_credentials):
    r = client.post("/api/analyze", json={"cv_text": CV, "jd_text": "JD"})
    assert r.status_code == 503, r.text
    assert "ANTHROPIC_API_KEY" in r.json()["detail"]


def test_ocr_without_api_key_gives_clear_error(no_credentials):
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 100
    r = client.post("/api/extract/cv/file", files={"file": ("cv.png", png, "image/png")})
    assert r.status_code == 503, r.text
    assert "ANTHROPIC_API_KEY" in r.json()["detail"]
