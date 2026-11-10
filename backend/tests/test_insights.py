"""Phân tích bổ sung theo quy tắc (không tính điểm): từ khoá chi tiết, phân mức chỗ thiếu, lời khuyên nộp hồ sơ,
dấu hiệu cần cân nhắc trong JD, ngày tháng / tên mục / tên file."""

import asyncio

import pytest

from app.schemas.analysis import AssessmentOutput, ExperienceFit, RequirementJudgement, RequirementResult
from app.schemas.jd import StructuredJD
from app.services.llm import client as llm
from app.services.matching import insights
from app.services.matching.matcher import match
from app.services.parsing.ats_layout import file_name_issue

CV = """NGUYỄN VĂN AN
an@example.com | 0903 112 233
MỤC TIÊU NGHỀ NGHIỆP
Backend Developer dùng Python và FastAPI.
KINH NGHIỆM LÀM VIỆC
Công ty ABC — Backend Developer (03/2022 – nay)
- Xây dựng API bằng Python và FastAPI cho hệ thống thanh toán
- Tối ưu truy vấn PostgreSQL
HỌC VẤN
Đại học Bách khoa (2016 – 2020)
KỸ NĂNG
Python, FastAPI, PostgreSQL, Docker
"""

JD_TEXT = ("Tuyển Backend Developer. Yêu cầu Python, FastAPI, Docker, Kubernetes. Kinh nghiệm Python với hệ thống lớn, "
           "viết Python sạch. Ưu tiên Redis.")


def _jd(**kw) -> StructuredJD:
    base = dict(title="Backend Developer", level="mid", domain="", min_years_experience=2,
                required_skills=["Python", "FastAPI", "Docker", "Kubernetes"], nice_to_have_skills=["Redis"],
                responsibilities=["Thiết kế API"], education_requirements=[],
                keywords=["Python", "FastAPI", "Docker", "Kubernetes", "Redis", "API"])
    base.update(kw)
    return StructuredJD(**base)


# ---------- Các mục của CV ----------

def test_split_sections_maps_vietnamese_and_english_headings():
    sections, unusual = insights.split_sections(CV)
    by_line = {line: name for name, line in sections}
    assert by_line["an@example.com | 0903 112 233"] == insights.HEAD
    assert by_line["Backend Developer dùng Python và FastAPI."] == "Tóm tắt"
    assert by_line["- Tối ưu truy vấn PostgreSQL"] == "Kinh nghiệm"
    assert by_line["Python, FastAPI, PostgreSQL, Docker"] == "Kỹ năng"
    assert unusual == []
    english, _ = insights.split_sections("John\nWORK EXPERIENCE\n- Built APIs\nTechnical Skills:\nGo, Rust")
    assert [n for n, _ in english] == [insights.HEAD, "Kinh nghiệm", "Kỹ năng"]


def test_unusual_headings_but_not_company_names():
    cv = CV + "HÀNH TRÌNH CỦA TÔI\nFPT SOFTWARE\n- Viết API\nNHỮNG ĐIỀU THÚ VỊ KHÁC\nĐọc sách\n"
    _, unusual = insights.split_sections(cv)
    assert "HÀNH TRÌNH CỦA TÔI" in unusual
    assert "NHỮNG ĐIỀU THÚ VỊ KHÁC" in unusual   # VIẾT HOA, không phải tên mục quen thuộc
    assert "FPT SOFTWARE" not in unusual          # ngay trước gạch đầu dòng → tên công ty


# ---------- 1. Từ khoá chi tiết ----------

def test_keyword_details_counts_sections_and_tips():
    details, stuffing = insights.keyword_details(_jd(), JD_TEXT, CV)
    by = {d.keyword: d for d in details}
    assert by["Python"].importance == "critical" and by["Python"].jd_count == 3
    assert by["Python"].cv_count == 3 and set(by["Python"].sections) == {"Tóm tắt", "Kinh nghiệm", "Kỹ năng"}
    # Docker chỉ nằm trong mục Kỹ năng
    assert by["Docker"].sections == ["Kỹ năng"] and "Mới chỉ liệt kê" in by["Docker"].tip
    assert by["Kubernetes"].cv_count == 0 and "Từ khoá quan trọng" in by["Kubernetes"].tip
    assert by["Redis"].importance == "important" and by["Redis"].cv_count == 0
    assert by["API"].importance == "normal"
    assert [d.importance for d in details] == sorted((d.importance for d in details),
                                                     key=["critical", "important", "normal"].index)
    assert stuffing == []


def test_keyword_stuffing_detected():
    cv = CV + "- Python, Python programming, Python developer, Python expert\n"
    details, stuffing = insights.keyword_details(_jd(), JD_TEXT, cv)
    assert stuffing and "Python" in stuffing[0]
    assert "nhồi" in next(d for d in details if d.keyword == "Python").tip


def test_keyword_details_without_jd_text_uses_structured_jd():
    details, _ = insights.keyword_details(_jd(), "", CV)
    assert all(d.jd_count >= 1 for d in details)


# ---------- 2. Phân mức chỗ thiếu + lời khuyên ----------

def _req(text, cat, status, note=""):
    return RequirementResult(requirement=text, category=cat, status=status, note=note)


def test_gap_severity():
    reqs = [
        _req("Python", "required_skill", "met"),
        _req("Kubernetes", "required_skill", "missing", "CV chưa nhắc Kubernetes."),
        _req("Docker", "required_skill", "partial"),
        _req("Chứng chỉ hành nghề kế toán", "education", "missing"),
        _req("Tốt nghiệp CNTT", "education", "missing"),
        _req("Redis", "nice_to_have", "missing"),
        _req("Redis nâng cao", "nice_to_have", "partial"),
    ]
    gaps = insights.build_gaps(reqs, ExperienceFit(required_years=4, relevant_years=1.5))
    sev = {g.requirement: g.severity for g in gaps}
    assert sev["Chứng chỉ hành nghề kế toán"] == "critical"
    assert sev["4+ năm kinh nghiệm"] == "critical"   # 1,5 năm < một nửa yêu cầu
    assert sev["Kubernetes"] == "major" and sev["Tốt nghiệp CNTT"] == "major"
    assert sev["Docker"] == "minor" and sev["Redis"] == "minor"
    assert "Python" not in sev and "Redis nâng cao" not in sev
    assert [g.severity for g in gaps] == sorted((g.severity for g in gaps), key=["critical", "major", "minor"].index)


def test_gap_years_slightly_below_and_level():
    gaps = insights.build_gaps([], ExperienceFit(required_years=3, relevant_years=2.5, jd_level="senior", cv_level="junior"))
    assert [(g.requirement, g.severity) for g in gaps] == [("Cấp bậc", "major"), ("3+ năm kinh nghiệm", "minor")]


@pytest.mark.parametrize("score,level", [(82, "apply_now"), (68, "apply_with_letter"), (55, "stretch"), (40, "not_yet")])
def test_recommendation_by_score(score, level):
    assert insights.recommend(score, [], ExperienceFit()).level == level


def test_recommendation_critical_gap_and_overqualified():
    fit = ExperienceFit(jd_level="junior", cv_level="lead")
    critical = insights.build_gaps([_req("Giấy phép lái xe hạng C", "education", "missing")], ExperienceFit())
    assert insights.recommend(90, critical, ExperienceFit()).level == "not_yet"
    assert insights.recommend(85, [], fit).level == "overqualified"


# ---------- 3. Dấu hiệu cần cân nhắc trong JD ----------

def test_jd_red_flags():
    jd_text = ("Mức lương: thoả thuận. Chịu được áp lực công việc cao, sẵn sàng tăng ca cuối tuần. Môi trường như "
               "gia đình. Ứng viên cần nộp phí hồ sơ 300.000đ. " + "Mô tả công việc chi tiết. " * 30)
    flags = insights.jd_red_flags(jd_text, _jd())
    cats = [f.category for f in flags]
    assert cats.count("workload") == 2 and "salary" in cats and "culture" in cats and "scam" in cats
    assert "vague" not in cats
    assert next(f for f in flags if f.category == "salary").phrase == "Mức lương: thoả thuận"


def test_jd_red_flags_benign_and_vague():
    long_jd = "Công ty chi trả phí đào tạo chứng chỉ AWS. Lương 20–30 triệu. " + "Yêu cầu Python, FastAPI. " * 40
    assert insights.jd_red_flags(long_jd, _jd()) == []
    vague = insights.jd_red_flags("Tuyển lập trình viên, lương cao.", _jd())
    assert [f.category for f in vague] == ["vague"]
    assert insights.jd_red_flags("", _jd()) == []  # không có JD gốc (vd xếp hạng nhiều CV) → không đoán


# ---------- 4. Ngày tháng, tên file ----------

def test_date_styles_and_format_warnings():
    assert set(insights.date_styles(CV)) == {"MM/YYYY"}
    assert insights.format_warnings(CV) == []
    mixed = CV + "Công ty B (Tháng 5/2019 – T2 2021)\nDự án C (Mar 2021 – 2022-05)\n"
    styles = insights.date_styles(mixed)
    assert set(styles) == {"MM/YYYY", "Tháng M/YYYY", "tên tháng tiếng Anh", "YYYY-MM"}
    assert styles["Tháng M/YYYY"] == "Tháng 5/2019"
    assert any("4 kiểu" in w for w in insights.format_warnings(mixed))
    # Khoảng năm (2016 – 2020) và điểm GPA không bị coi là ngày tháng
    assert insights.date_styles("Đại học (2016 – 2020), GPA 3.2/4") == {}


@pytest.mark.parametrize("name,bad", [
    ("cv.pdf", True), ("CV (1).pdf", True), ("Nguyen_Van_An_CV_final.pdf", True), ("resume_v2.docx", True),
    ("Untitled document.pdf", True), ("Bản sao CV.docx", True), ("CV_moi_nhat.pdf", True),
    ("Nguyen_Van_An_CV_Backend.pdf", False), ("CV_Le_Thanh_Danh.pdf", False), ("CV Newton.pdf", False), (None, False),
])
def test_file_name_issue(name, bad):
    assert (file_name_issue(name) is not None) == bad


# ---------- Ghép vào kết quả phân tích ----------

def test_match_fills_insights_without_changing_score(monkeypatch):
    jd = _jd(education_requirements=[])

    async def fake(**kw):
        return AssessmentOutput(
            judgements=[RequirementJudgement(id=i, status="met" if i < 3 else "missing",
                                             evidence=["Xây dựng API bằng Python và FastAPI"] if i < 3 else [],
                                             note="" if i < 3 else "CV chưa nhắc.")
                        for i in range(6)],
            relevant_years=4, cv_level="mid", summary="Khá phù hợp.",
            strengths=["Xây API thanh toán bằng FastAPI", "  ", "Tối ưu PostgreSQL", "Ý thứ tư", "Ý thứ năm"],
        )

    monkeypatch.setattr(llm, "complete_json", fake)
    with_text = asyncio.run(match(jd, CV, JD_TEXT + " Lương thoả thuận."))
    without = asyncio.run(match(jd, CV))
    assert with_text.overall_score == without.overall_score  # phần bổ sung không đổi điểm
    assert with_text.strengths == ["Xây API thanh toán bằng FastAPI", "Tối ưu PostgreSQL", "Ý thứ tư"]
    assert with_text.recommendation is not None and with_text.gaps
    assert {d.keyword for d in with_text.keyword_details} == set(jd.keywords)
    assert any(f.category == "salary" for f in with_text.jd_red_flags)
    assert without.jd_red_flags == []


def test_old_history_results_still_load():
    from app.schemas.analysis import AnalysisResult
    old = AnalysisResult.model_validate({"job_title": "x", "overall_score": 50})
    assert old.keyword_details == [] and old.recommendation is None and old.strengths == []
