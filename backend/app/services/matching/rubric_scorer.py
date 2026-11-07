"""Tính điểm theo rubric (docs/rubric.md). Hoàn toàn bằng code → ổn định, giải thích được."""

from app.schemas.analysis import (
    Category,
    ExperienceFit,
    KeywordCoverage,
    LevelFit,
    RequirementResult,
    ScoreBreakdown,
    ScoreItem,
)
from app.schemas.jd import Level

WEIGHTS = {
    "required_skills": 0.35,
    "experience": 0.30,
    "nice_to_have": 0.10,
    "education": 0.10,
    "keywords_ats": 0.10,
    "presentation": 0.05,
}
STATUS_VALUE = {"met": 1.0, "partial": 0.5, "missing": 0.0}
LEVEL_ORDER: list[Level] = ["intern", "fresher", "junior", "mid", "senior", "lead", "manager"]


def _coverage(reqs: list[RequirementResult], category: Category) -> tuple[float | None, list[str]]:
    items = [r for r in reqs if r.category == category]
    if not items:
        return None, ["JD không có yêu cầu mục này"]
    met = sum(r.status == "met" for r in items)
    partial = sum(r.status == "partial" for r in items)
    score = sum(STATUS_VALUE[r.status] for r in items) / len(items) * 100
    detail = f"Đáp ứng {met}/{len(items)}" + (f", một phần {partial}" if partial else "")
    return round(score, 1), [detail]


def level_fit(jd_level: Level, cv_level: Level) -> LevelFit:
    if jd_level not in LEVEL_ORDER or cv_level not in LEVEL_ORDER:
        return "unknown"
    diff = LEVEL_ORDER.index(cv_level) - LEVEL_ORDER.index(jd_level)
    return "match" if diff == 0 else "under" if diff < 0 else "over"


def _years(y: float) -> str:
    """Số năm kiểu Việt Nam: 0.25 → '0,25'; 3.0 → '3' (không dùng '~' vì dễ đọc nhầm thành dấu trừ)."""
    return f"{round(y, 2):g}".replace(".", ",")


def score_experience(reqs: list[RequirementResult], fit: ExperienceFit) -> ScoreItem:
    duty_score, details = _coverage(reqs, "experience")
    if duty_score is None:
        details = []
    parts: list[float] = [] if duty_score is None else [duty_score]

    if fit.required_years:
        if fit.relevant_years is None:
            details.append(f"JD yêu cầu {_years(fit.required_years)} năm — CV không ghi rõ thời gian làm việc")
            parts.append(50)
        else:
            parts.append(min(1.0, fit.relevant_years / fit.required_years) * 100)
            details.append(f"Kinh nghiệm liên quan khoảng {_years(fit.relevant_years)} năm "
                           f"(JD yêu cầu {_years(fit.required_years)} năm)")
    elif fit.relevant_years is not None:
        details.append(f"Kinh nghiệm liên quan khoảng {_years(fit.relevant_years)} năm")

    if fit.level_fit == "under":
        details.append("Cấp bậc hiện tại thấp hơn yêu cầu")
    elif fit.level_fit == "over":
        details.append("Cấp bậc hiện tại cao hơn yêu cầu")

    if not parts:
        return ScoreItem(score=None, details=details or ["JD không có yêu cầu mục này"])
    return ScoreItem(score=round(sum(parts) / len(parts), 1), details=details)


def score_keywords(cov: KeywordCoverage) -> ScoreItem:
    total = len(cov.found) + len(cov.missing)
    if not total:
        return ScoreItem(score=None, details=["Không trích được từ khoá từ JD"])
    return ScoreItem(
        score=round(len(cov.found) / total * 100, 1),
        details=[f"Có {len(cov.found)}/{total} từ khoá quan trọng của JD"],
    )


def build_breakdown(
    reqs: list[RequirementResult], fit: ExperienceFit, keywords: KeywordCoverage, presentation: ScoreItem
) -> ScoreBreakdown:
    req_score, req_details = _coverage(reqs, "required_skill")
    nice_score, nice_details = _coverage(reqs, "nice_to_have")
    edu_score, edu_details = _coverage(reqs, "education")
    breakdown = ScoreBreakdown(
        required_skills=ScoreItem(score=req_score, details=req_details),
        experience=score_experience(reqs, fit),
        nice_to_have=ScoreItem(score=nice_score, details=nice_details),
        education=ScoreItem(score=edu_score, details=edu_details),
        keywords_ats=score_keywords(keywords),
        presentation=presentation,
    )
    # Trọng số chia lại theo các mục áp dụng được
    active = {k: w for k, w in WEIGHTS.items() if getattr(breakdown, k).score is not None}
    total_w = sum(active.values()) or 1
    for key in WEIGHTS:
        getattr(breakdown, key).weight = round(active.get(key, 0) / total_w, 3)
    return breakdown


def overall(breakdown: ScoreBreakdown) -> float:
    total = sum((getattr(breakdown, k).score or 0) * getattr(breakdown, k).weight for k in WEIGHTS)
    return round(total, 1)


def verdict(score: float) -> str:
    if score >= 80:
        return "Rất phù hợp"
    if score >= 65:
        return "Khá phù hợp"
    if score >= 50:
        return "Phù hợp một phần"
    return "Chưa phù hợp"
