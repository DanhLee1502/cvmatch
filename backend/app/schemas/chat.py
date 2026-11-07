"""Mục 4 — chatbot hỏi đáp về CV, JD, việc làm."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.analysis import AnalysisResult

MAX_MESSAGE = 2000
MAX_TURNS = 20


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., max_length=8000)


class ChatContext(BaseModel):
    """Ngữ cảnh gửi kèm khi hỏi về một lần phân tích chưa lưu (khách, hoặc trang kết quả)."""

    cv_text: str = Field("", max_length=50_000)
    jd_text: str = Field("", max_length=50_000)
    analysis: AnalysisResult | None = None


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=MAX_MESSAGE)
    history: list[ChatMessage] = Field(default_factory=list, max_length=MAX_TURNS * 2)
    analysis_id: int | None = None   # lần phân tích đã lưu trong lịch sử (cần đăng nhập, chỉ của chính mình)
    context: ChatContext | None = None
