"""Kỹ năng mềm trong JD không bị chấm như kỹ năng bắt buộc."""

import asyncio

import pytest

from app.schemas.jd import StructuredJD
from app.services.llm import client as llm
from app.services.structuring.jd_structurer import is_soft_skill, structure_jd


@pytest.mark.parametrize("item", [
    "Tư duy logic", "Cẩn thận", "Cẩn thận, tỉ mỉ", "Kỹ năng trình bày tốt", "Làm việc nhóm", "Chịu được áp lực",
    "Communication skills", "Problem-solving", "Có tinh thần trách nhiệm", "tu duy logic", "Detail-oriented",
])
def test_soft(item):
    assert is_soft_skill(item)


@pytest.mark.parametrize("item", [
    "Python", "SQL", "Power BI hoặc Tableau", "Tiếng Anh giao tiếp tốt", "English communication (IELTS 6.5)",
    "Sáng tạo nội dung (content marketing)", "Thiết kế giao diện", "Quản lý dự án Agile",
    "Kinh nghiệm thuyết trình với khách hàng doanh nghiệp quốc tế bằng tiếng Anh trôi chảy",
])
def test_not_soft(item):
    assert not is_soft_skill(item)


def test_merge_alternatives():
    from app.services.structuring.jd_structurer import merge_alternatives

    split = [f"Tốt nghiệp hoặc sắp tốt nghiệp Đại học các ngành {m}" for m in ("Kinh tế", "Thống kê", "Toán tin",
                                                                              "CNTT")]
    assert merge_alternatives(split) == [
        "Tốt nghiệp hoặc sắp tốt nghiệp Đại học các ngành Kinh tế, Thống kê, Toán tin hoặc CNTT"]
    # Yêu cầu khác nhau thật sự → giữ nguyên
    distinct = ["Tốt nghiệp Đại học chuyên ngành CNTT", "TOEIC 600 trở lên", "Có chứng chỉ AWS"]
    assert merge_alternatives(distinct) == distinct
    assert merge_alternatives(["Đại học", "Đại học"]) == ["Đại học", "Đại học"]  # quá ngắn → không gộp
    mixed = ["Bằng Đại học ngành Kinh tế hoặc Tài chính", "Bằng Đại học ngành Kinh tế hoặc Ngân hàng", "IELTS 6.5"]
    assert merge_alternatives(mixed) == ["Bằng Đại học ngành Kinh tế hoặc Tài chính hoặc Ngân hàng", "IELTS 6.5"]


def test_structure_jd_moves_soft_skills_out_of_scored_lists(monkeypatch):
    async def fake(*, schema, **kw):
        return StructuredJD(
            title="Junior Data Analyst", level="junior", domain="Bán lẻ", min_years_experience=None,
            required_skills=["SQL", "Tư duy logic", "Cẩn thận", "Tiếng Anh giao tiếp"],
            nice_to_have_skills=["Python (pandas)", "Làm việc nhóm"],
            responsibilities=["Phân tích dữ liệu bán hàng"], education_requirements=[], keywords=["SQL"],
            soft_skills=["Cẩn thận"],
        )

    monkeypatch.setattr(llm, "complete_json", fake)
    jd = asyncio.run(structure_jd("JD"))
    assert jd.required_skills == ["SQL", "Tiếng Anh giao tiếp"]
    assert jd.nice_to_have_skills == ["Python (pandas)"]
    assert jd.soft_skills == ["Cẩn thận", "Tư duy logic", "Làm việc nhóm"]  # không trùng lặp
