"""Mục 7 — Nhà tuyển dụng: xếp hạng nhiều CV theo một JD."""

from pydantic import BaseModel, Field

MAX_CANDIDATES = 30
MAX_TEXT_CHARS = 50_000


class CandidateInput(BaseModel):
    label: str = Field(..., min_length=1, max_length=200, description="Tên file hoặc 'Ứng viên 1'")
    cv_text: str = Field(..., max_length=MAX_TEXT_CHARS)


class RankRequest(BaseModel):
    jd_text: str = Field(..., min_length=1, max_length=MAX_TEXT_CHARS)
    candidates: list[CandidateInput] = Field(..., min_length=1, max_length=MAX_CANDIDATES)


class RankedCandidate(BaseModel):
    rank: int
    label: str
    overall_score: float
    verdict: str
    required_coverage: str = Field(description="Số kỹ năng bắt buộc đáp ứng / tổng, vd '4/5'")
    missing_required: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list, description="Tối đa 5 yêu cầu đã đáp ứng")
    summary: str = ""


class FailedCandidate(BaseModel):
    label: str
    error: str


class RankingReport(BaseModel):
    job_title: str = ""
    total: int = 0
    ranked: list[RankedCandidate] = Field(default_factory=list)
    failed: list[FailedCandidate] = Field(default_factory=list)


class MarkdownReport(BaseModel):
    markdown: str
