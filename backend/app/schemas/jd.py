from typing import Literal

from pydantic import BaseModel, Field

Level = Literal["intern", "fresher", "junior", "mid", "senior", "lead", "manager", "unknown"]


class StructuredJD(BaseModel):
    title: str = Field(description="Tên vị trí")
    level: Level = Field(description="Cấp bậc yêu cầu; 'unknown' nếu JD không nói rõ")
    domain: str = Field(description="Lĩnh vực/ngành, vd 'Fintech', 'E-commerce'; rỗng nếu không rõ")
    min_years_experience: float | None = Field(description="Số năm kinh nghiệm tối thiểu; null nếu không yêu cầu")
    required_skills: list[str] = Field(description="Kỹ năng/công nghệ BẮT BUỘC, mỗi mục ngắn gọn")
    nice_to_have_skills: list[str] = Field(description="Kỹ năng ưu tiên / điểm cộng")
    responsibilities: list[str] = Field(description="Trách nhiệm/công việc chính, mỗi mục một câu ngắn")
    education_requirements: list[str] = Field(description="Yêu cầu bằng cấp, chuyên ngành, chứng chỉ, ngoại ngữ")
    soft_skills: list[str] = Field(
        default_factory=list,
        description="Kỹ năng mềm / tố chất (giao tiếp, làm việc nhóm, cẩn thận, tư duy logic...) — KHÔNG chấm điểm",
    )
    keywords: list[str] = Field(description="10-25 từ khoá quan trọng, viết đúng như trong JD, để kiểm tra ATS")
