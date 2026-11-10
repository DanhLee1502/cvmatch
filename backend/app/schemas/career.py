"""Schema cho mục 5 — công cụ bổ trợ (thư xin việc, câu hỏi phỏng vấn, so sánh JD, dịch CV)."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field

Language = Literal["vi", "en"]
Tone = Literal["professional", "friendly", "concise"]
QuestionCategory = Literal["technical", "behavioral", "situational", "gap"]

MAX_TEXT = 50_000


# ---------- Output của LLM ----------

class CoverLetterOutput(BaseModel):
    letter: str = Field(description="Toàn bộ nội dung thư, dạng văn bản thuần, các đoạn cách nhau bởi dòng trống")


class InterviewQuestion(BaseModel):
    question: str
    category: QuestionCategory
    why_asked: str = Field(description="Vì sao nhà tuyển dụng hỏi câu này (1-2 câu)")
    answer_tips: str = Field(description="Gợi ý cách trả lời, dựa trên kinh nghiệm thật trong CV nếu có")


class InterviewQuestionsOutput(BaseModel):
    questions: list[InterviewQuestion]


class InterviewAnswerOutput(BaseModel):
    score: int = Field(description="Điểm câu trả lời trên thang 0-10")
    verdict: str = Field(description="Nhận xét tổng quát ngắn (một câu)")
    strengths: list[str] = Field(description="Điểm làm tốt, mỗi ý một câu")
    improvements: list[str] = Field(description="Điều cần cải thiện, mỗi ý một câu, cụ thể và làm được")
    improved_answer: str = Field(description="Câu trả lời mẫu viết lại từ chính thông tin của ứng viên; thiếu "
                                             "thông tin thì để chỗ trống trong ngoặc vuông")


class TranslationOutput(BaseModel):
    text: str = Field(description="Bản dịch đầy đủ của CV")


# ---------- Kết quả trả về cho frontend ----------

class CoverLetter(BaseModel):
    letter: str
    word_count: int
    warnings: list[str] = Field(default_factory=list)


class JobComparison(BaseModel):
    index: int  # vị trí ban đầu trong danh sách JD gửi lên
    job_title: str = ""
    overall_score: float | None = None
    verdict: str = ""
    missing_required: list[str] = Field(default_factory=list)
    error: str | None = None


class InterviewAnswerFeedback(BaseModel):
    score: int  # 0-10
    verdict: str
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    improved_answer: str = ""
    warnings: list[str] = Field(default_factory=list)


class TranslatedCV(BaseModel):
    text: str
    warnings: list[str] = Field(default_factory=list)


# ---------- Request ----------

class CoverLetterRequest(BaseModel):
    cv_text: str = Field(..., min_length=1, max_length=MAX_TEXT)
    jd_text: str = Field(..., min_length=1, max_length=MAX_TEXT)
    language: Language = "vi"
    tone: Tone = "professional"
    company_name: str | None = Field(None, max_length=200)


class InterviewQuestionsRequest(BaseModel):
    jd_text: str = Field(..., min_length=1, max_length=MAX_TEXT)
    cv_text: str | None = Field(None, max_length=MAX_TEXT)
    count: int = Field(10, ge=3, le=20)


class InterviewQuestionsResponse(BaseModel):
    questions: list[InterviewQuestion]


class InterviewAnswerRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    answer: str = Field(..., min_length=1, max_length=6000)
    category: QuestionCategory | None = None
    jd_text: str | None = Field(None, max_length=MAX_TEXT)
    cv_text: str | None = Field(None, max_length=MAX_TEXT)


class CompareJobsRequest(BaseModel):
    cv_text: str = Field(..., min_length=1, max_length=MAX_TEXT)
    jd_texts: list[Annotated[str, Field(min_length=1, max_length=MAX_TEXT)]] = Field(..., min_length=2, max_length=5)


class CompareJobsResponse(BaseModel):
    jobs: list[JobComparison]


class TranslateCVRequest(BaseModel):
    cv_text: str = Field(..., min_length=1, max_length=MAX_TEXT)
    target_language: Language
