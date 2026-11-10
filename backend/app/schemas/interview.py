"""Phỏng vấn thử bằng giọng nói: chấm cả phiên trong một lần gọi AI + chỉ số cách nói đo bằng code."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.career import MAX_TEXT, QuestionCategory

MAX_QUESTIONS = 12
AnswerMode = Literal["voice", "text"]


# ---------- Output của LLM ----------

class SessionAnswerGrade(BaseModel):
    index: int = Field(description="Số thứ tự câu hỏi trong đầu vào")
    score: int = Field(description="Điểm câu trả lời 0-10")
    verdict: str = Field(description="Nhận xét ngắn một câu")
    tip: str = Field(description="Một gợi ý cải thiện cụ thể nhất cho câu này")


class SessionGradeOutput(BaseModel):
    answers: list[SessionAnswerGrade]
    summary: str = Field(description="2-3 câu nhận xét chung cả buổi")
    strengths: list[str] = Field(default_factory=list, description="1-3 điểm làm tốt")
    improvements: list[str] = Field(default_factory=list, description="2-4 điểm cần cải thiện chung")


# ---------- API ----------

class SessionAnswerIn(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    category: QuestionCategory | None = None
    answer: str = Field("", max_length=8000)       # bản chép lời (đã cho người dùng sửa) hoặc câu trả lời gõ
    mode: AnswerMode = "voice"
    duration_s: float | None = Field(None, ge=0, le=900)  # thời gian nói (đo ở trình duyệt)


class SessionGradeRequest(BaseModel):
    answers: list[SessionAnswerIn] = Field(..., min_length=1, max_length=MAX_QUESTIONS)
    jd_text: str | None = Field(None, max_length=MAX_TEXT)
    cv_text: str | None = Field(None, max_length=MAX_TEXT)


class SpeakingMetrics(BaseModel):
    """Đo bằng code, không tốn lượt AI. Từ đệm chỉ đếm được khi bộ nhận giọng nói có ghi lại."""
    words: int = 0
    duration_s: float | None = None
    words_per_min: float | None = None
    pace: Literal["slow", "ok", "fast", "unknown"] = "unknown"
    length: Literal["empty", "short", "ok", "long"] = "ok"
    fillers: dict[str, int] = Field(default_factory=dict)
    filler_count: int = 0
    notes: list[str] = Field(default_factory=list)


class SessionAnswerResult(BaseModel):
    question: str
    category: QuestionCategory | None = None
    answer: str
    mode: AnswerMode
    score: int
    verdict: str
    tip: str
    metrics: SpeakingMetrics


class SessionGradeResponse(BaseModel):
    overall_score: int                 # 0-100 = trung bình điểm các câu × 10
    summary: str
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    delivery: list[str] = Field(default_factory=list)   # nhận xét cách nói chung (từ chỉ số đo bằng code)
    answers: list[SessionAnswerResult]
    remaining_sessions: int | None = None


class QuotaResponse(BaseModel):
    sessions_left: int
    sessions_per_day: int
    transcribe_left: int
    server_transcribe: bool          # máy chủ có chuyển giọng nói thành chữ được không (có key Groq)
    server_tts: bool = False         # máy chủ có đọc câu hỏi thành tiếng được không (edge-tts / Gemini TTS)


class TtsRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=600)
    language: Literal["vi", "en"] = "vi"


class TranscribeResponse(BaseModel):
    text: str
    duration_s: float | None = None
