"""Điều phối pipeline phân tích CV ↔ JD (xem docs/PIPELINE.md).

Bước ① (trích xuất text) đã chạy riêng qua /api/extract để người dùng xem trước và sửa,
nên pipeline nhận text đã được xác nhận.
"""

from app.schemas.analysis import AnalysisResult
from app.services.matching.matcher import match
from app.services.parsing.text_utils import normalize_text
from app.services.structuring.jd_structurer import structure_jd
from app.services.llm.client import LLMError


async def run_analysis(cv_text: str, jd_text: str) -> AnalysisResult:
    cv_text, jd_text = normalize_text(cv_text), normalize_text(jd_text)

    # ③ Cấu trúc hoá JD
    jd = await structure_jd(jd_text)
    if not (jd.required_skills or jd.nice_to_have_skills or jd.responsibilities):
        raise LLMError("Không tìm thấy yêu cầu công việc trong JD. Hãy kiểm tra lại nội dung JD.", 422)

    # ④ Đánh giá + tính điểm
    # TODO mục 3: cấu trúc hoá CV (structure_cv) và sinh gợi ý (suggest)
    return await match(jd, cv_text, jd_text)
