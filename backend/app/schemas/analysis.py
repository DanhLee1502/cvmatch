from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.jd import Level

Category = Literal["required_skill", "nice_to_have", "experience", "education"]
Status = Literal["met", "partial", "missing"]
LevelFit = Literal["under", "match", "over", "unknown"]


# ---------- Output của LLM (bước đánh giá) ----------

class RequirementJudgement(BaseModel):
    id: int = Field(description="id của yêu cầu trong danh sách đầu vào")
    status: Status
    evidence: list[str] = Field(description="Câu trích NGUYÊN VĂN từ CV chứng minh; rỗng nếu missing")
    note: str = Field(description="Giải thích ngắn bằng tiếng Việt (tối đa 1 câu)")


class AssessmentOutput(BaseModel):
    judgements: list[RequirementJudgement]
    relevant_years: float | None = Field(description="Số năm kinh nghiệm LIÊN QUAN tới vị trí; null nếu không xác định")
    cv_level: Level = Field(description="Cấp bậc hiện tại ước lượng từ CV")
    summary: str = Field(description="Nhận xét tổng quan 2-3 câu bằng tiếng Việt, khách quan")
    strengths: list[str] = Field(
        default_factory=list,
        description="2-3 điểm mạnh nổi bật nhất của CV cho vị trí này, tiếng Việt, mỗi ý một câu ngắn nêu kinh nghiệm cụ thể có trong CV",
    )


# ---------- Kết quả trả về cho frontend ----------

class RequirementResult(BaseModel):
    requirement: str
    category: Category
    status: Status
    evidence: list[str] = Field(default_factory=list)
    note: str = ""


class ScoreItem(BaseModel):
    score: float | None = None  # 0–100; None = không áp dụng (JD không yêu cầu)
    weight: float = 0
    details: list[str] = Field(default_factory=list)


class ScoreBreakdown(BaseModel):
    required_skills: ScoreItem = ScoreItem()
    experience: ScoreItem = ScoreItem()
    nice_to_have: ScoreItem = ScoreItem()
    education: ScoreItem = ScoreItem()
    keywords_ats: ScoreItem = ScoreItem()
    presentation: ScoreItem = ScoreItem()


class MissingSkills(BaseModel):
    required: list[str] = Field(default_factory=list)
    nice_to_have: list[str] = Field(default_factory=list)


class ExperienceFit(BaseModel):
    required_years: float | None = None
    relevant_years: float | None = None
    jd_level: Level = "unknown"
    cv_level: Level = "unknown"
    level_fit: LevelFit = "unknown"


class KeywordCoverage(BaseModel):
    found: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)


# ---------- Phân tích bổ sung (chỉ để tham khảo, KHÔNG tính vào điểm) ----------

KeywordImportance = Literal["critical", "important", "normal"]


class KeywordDetail(BaseModel):
    keyword: str
    importance: KeywordImportance = "normal"  # critical: kỹ năng bắt buộc hoặc JD nhắc ≥3 lần
    jd_count: int = 0                          # số lần JD nhắc tới
    cv_count: int = 0                          # số lần CV nhắc tới
    sections: list[str] = Field(default_factory=list)  # các mục của CV có từ khoá (Kỹ năng, Kinh nghiệm…)
    tip: str = ""                              # lời khuyên ngắn (vd: chỉ có trong mục Kỹ năng)


class Gap(BaseModel):
    requirement: str
    severity: Literal["critical", "major", "minor"]
    reason: str


class Recommendation(BaseModel):
    level: Literal["apply_now", "apply_with_letter", "stretch", "not_yet", "overqualified"]
    title: str
    message: str


class JdRedFlag(BaseModel):
    category: Literal["salary", "workload", "culture", "scam", "vague"]
    phrase: str   # đoạn trong JD khớp (rỗng nếu là nhận xét chung)
    note: str


class Suggestion(BaseModel):
    section: str
    issue: str
    before: str | None = None
    after: str | None = None
    priority: Literal["high", "medium", "low"] = "medium"
    needs_user_input: bool = False
    question_for_user: str | None = None  # hỏi người dùng khi cần thông tin thật (số liệu, kết quả...)


class AnalysisResult(BaseModel):
    job_title: str = ""
    overall_score: float = 0
    verdict: str = ""
    summary: str = ""
    breakdown: ScoreBreakdown = ScoreBreakdown()
    requirements: list[RequirementResult] = Field(default_factory=list)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: MissingSkills = MissingSkills()
    experience_fit: ExperienceFit = ExperienceFit()
    keywords: KeywordCoverage = KeywordCoverage()
    suggestions: list[Suggestion] = Field(default_factory=list)  # mục 3
    ats_warnings: list[str] = Field(default_factory=list)  # mục 2.7
    soft_skills: list[str] = Field(default_factory=list)  # kỹ năng mềm JD nhắc tới — không chấm điểm
    # Phân tích bổ sung (không tính điểm; kết quả cũ trong lịch sử không có các trường này)
    strengths: list[str] = Field(default_factory=list)
    keyword_details: list[KeywordDetail] = Field(default_factory=list)
    gaps: list[Gap] = Field(default_factory=list)
    recommendation: Recommendation | None = None
    jd_red_flags: list[JdRedFlag] = Field(default_factory=list)
    history_id: int | None = None  # id trong lịch sử khi người dùng đã đăng nhập (mục 6)
