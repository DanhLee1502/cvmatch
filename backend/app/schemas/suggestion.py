"""Schema cho mục 3 — gợi ý chỉnh sửa CV."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.analysis import AnalysisResult, Suggestion
from app.schemas.limits import clamp_model

SuggestionKind = Literal["rewrite_bullet", "clarify_partial", "add_keyword", "missing_requirement"]


# ---------- Output của LLM ----------

class SuggestionDraft(BaseModel):
    kind: SuggestionKind
    section: str = Field(description="Mục của CV cần sửa, tiếng Việt (vd: Kinh nghiệm, Kỹ năng, Tóm tắt)")
    issue: str = Field(description="Vấn đề + lời khuyên ngắn gọn bằng tiếng Việt, xưng 'bạn'")
    before: str | None = Field(description="Dòng trích NGUYÊN VĂN từ CV cần sửa; null nếu là nội dung thêm mới")
    after: str | None = Field(description="Câu đề xuất (cùng ngôn ngữ với CV); dùng placeholder [..] thay cho số liệu chưa biết")
    priority: Literal["high", "medium", "low"]
    needs_user_input: bool
    question_for_user: str | None = Field(description="Câu hỏi tiếng Việt xin thông tin thật từ người dùng; null nếu không cần")


class SuggestionOutput(BaseModel):
    suggestions: list[SuggestionDraft]


# ---------- API ----------

class SuggestRequest(BaseModel):
    cv_text: str = Field(..., min_length=1, max_length=50_000)
    analysis: AnalysisResult

    @field_validator("analysis")
    @classmethod
    def _limit_analysis(cls, v: AnalysisResult) -> AnalysisResult:
        return clamp_model(v)


class SuggestResponse(BaseModel):
    suggestions: list[Suggestion]
